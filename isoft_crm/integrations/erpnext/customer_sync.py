"""Every ERPNext Customer is a CRM Organization.

ERPNext is the master for customers: name, NIF, customer group and the disabled
flag flow from the Customer to its Organization, never the other way. An
Organization created in the CRM (a prospect) has no Customer until its deal is
won; the Customer created then adopts that Organization.

The link is the ``customer`` custom field on CRM Organization. Nothing here may
block a Customer from being saved in the ERP: the document hooks log and move on.
"""
from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import cint

ORGANIZATION = "CRM Organization"

# Set while this module writes to an Organization, so the Organization's own
# guards (rename, delete, read-only customer fields) let the change through.
SYNC_FLAG = "crm_customer_sync"

CUSTOMER_FIELDS = ["name", "customer_name", "tax_id", "customer_group", "disabled", "website"]


def is_available() -> bool:
	"""True on a site that has ERPNext's Customer and the link field."""
	return bool(frappe.db.exists("DocType", "Customer")) and frappe.get_meta(ORGANIZATION).has_field(
		"customer"
	)


def ensure_custom_fields():
	"""The fields that point at ERPNext doctypes are custom, so the CRM still
	installs on a site without ERPNext."""
	if not frappe.db.exists("DocType", "Customer"):
		return False

	from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

	create_custom_fields(
		{
			ORGANIZATION: [
				{
					"fieldname": "customer",
					"fieldtype": "Link",
					"options": "Customer",
					"label": "Customer in ERPNext",
					"insert_after": "tax_id",
					"read_only": 1,
					"no_copy": 1,
					"search_index": 1,
					"in_standard_filter": 1,
				},
				{
					"fieldname": "customer_group",
					"fieldtype": "Link",
					"options": "Customer Group",
					"label": "Customer Group",
					"insert_after": "customer",
					"read_only": 1,
					"in_standard_filter": 1,
				},
			]
		},
		ignore_validate=True,
	)
	frappe.clear_cache(doctype=ORGANIZATION)
	return True


# ---------------------------------------------------------------------------
# Customer -> Organization
# ---------------------------------------------------------------------------


def sync_customer(customer: str) -> str | None:
	"""Create or update the Organization of one Customer. Returns its name."""
	row = frappe.db.get_value("Customer", customer, CUSTOMER_FIELDS, as_dict=True)
	if not row:
		return None

	organization = frappe.db.get_value(ORGANIZATION, {"customer": row.name}, "name")
	wanted = _organization_name(row)

	if not organization:
		adopted = frappe.db.get_value(ORGANIZATION, wanted, ["name", "customer"], as_dict=True)
		if adopted and not adopted.customer:
			# a prospect that has just become a customer
			organization = adopted.name
		else:
			return _create_organization(row, wanted)
	elif organization != wanted:
		organization = _rename(organization, wanted)

	_update_organization(organization, row)
	return organization


def _organization_name(row) -> str:
	"""The Organization is named after the customer. Two customers with the same
	name are told apart by their NIF."""
	base = (row.customer_name or row.name).strip()
	for candidate in (base, f"{base} ({row.tax_id})" if row.tax_id else None, f"{base} ({row.name})"):
		if not candidate:
			continue
		holder = frappe.db.get_value(ORGANIZATION, candidate, ["name", "customer"], as_dict=True)
		if not holder:
			return candidate
		if not holder.customer or holder.customer == row.name:
			# the stored spelling wins: the name lookup ignores case and accents,
			# and a rename between two such spellings would be refused
			return holder.name
	return f"{base} ({row.name})"


def _customer_values(row) -> dict:
	return {
		"customer": row.name,
		"tax_id": row.tax_id,
		"customer_group": row.customer_group,
		"disabled": cint(row.disabled),
	}


def _fill_if_empty(row) -> dict:
	"""Details the CRM may refine on its own, so they are only set when blank."""
	values = {"website": row.website}
	address = frappe.db.get_value("Customer", row.name, "customer_primary_address")
	if address and frappe.db.exists("Address", address):
		values["address"] = address
	return {key: value for key, value in values.items() if value}


def _create_organization(row, name: str) -> str:
	doc = frappe.get_doc(
		{"doctype": ORGANIZATION, "organization_name": name, **_customer_values(row), **_fill_if_empty(row)}
	)
	doc.flags.ignore_permissions = True
	with _syncing():
		doc.insert()
	return doc.name


def _update_organization(organization: str, row):
	current = frappe.db.get_value(
		ORGANIZATION,
		organization,
		["customer", "tax_id", "customer_group", "disabled", "website", "address"],
		as_dict=True,
	)
	changes = {
		key: value for key, value in _customer_values(row).items() if (current.get(key) or None) != (value or None)
	}
	changes.update({key: value for key, value in _fill_if_empty(row).items() if not current.get(key)})
	if changes:
		frappe.db.set_value(ORGANIZATION, organization, changes, update_modified=False)


def _rename(old: str, new: str, merge: bool = False) -> str:
	with _syncing():
		return frappe.rename_doc(
			ORGANIZATION, old, new, force=True, merge=merge, ignore_permissions=True, show_alert=False
		)


class _syncing:
	def __enter__(self):
		self.previous = frappe.flags.get(SYNC_FLAG)
		frappe.flags[SYNC_FLAG] = True

	def __exit__(self, *args):
		frappe.flags[SYNC_FLAG] = self.previous


# ---------------------------------------------------------------------------
# Customer document events (isoft_crm/hooks.py). These must never stop the ERP.
# ---------------------------------------------------------------------------


def on_customer_update(doc, method=None):
	_guarded(sync_customer, doc.name)


def after_customer_rename(doc, method=None, old=None, new=None, merge=False):
	_guarded(_after_customer_rename, new or doc.name)


def on_customer_trash(doc, method=None):
	_guarded(_on_customer_trash, doc.name)


def _guarded(fn, *args):
	if not is_available():
		return
	try:
		fn(*args)
	except Exception:
		frappe.log_error(frappe.get_traceback(), "CRM: customer sync failed")


def _after_customer_rename(customer: str):
	# Frappe has already repointed the link. A merge of two customers leaves two
	# Organizations on the surviving one: fold them together, deals included.
	organizations = frappe.get_all(ORGANIZATION, filters={"customer": customer}, pluck="name", order_by="creation")
	if len(organizations) > 1:
		keep = organizations[0]
		for other in organizations[1:]:
			_rename(other, keep, merge=True)
	sync_customer(customer)


def _on_customer_trash(customer: str):
	organization = frappe.db.get_value(ORGANIZATION, {"customer": customer}, "name")
	if not organization:
		return
	in_use = (
		frappe.db.exists("CRM Deal", {"organization": organization})
		or frappe.db.exists("CRM Lead", {"organization": organization})
		or frappe.db.exists("CRM Visit", {"organization": organization})
	)
	if in_use:
		# keep the sales history; the organization goes back to being a prospect
		frappe.db.set_value(
			ORGANIZATION, organization, {"customer": None, "customer_group": None}, update_modified=False
		)
	else:
		with _syncing():
			frappe.delete_doc(ORGANIZATION, organization, ignore_permissions=True, force=True)


# ---------------------------------------------------------------------------
# Contacts
# ---------------------------------------------------------------------------


def set_contact_organization(doc):
	"""The CRM lists an Organization's contacts by ``Contact.company_name``.
	A contact linked to a Customer therefore gets that customer's Organization,
	unless someone already wrote a company on it."""
	if doc.get("company_name") or not is_available():
		return
	for link in doc.get("links") or []:
		if link.link_doctype == "Customer" and link.link_name:
			organization = frappe.db.get_value(ORGANIZATION, {"customer": link.link_name}, "name")
			if organization:
				doc.company_name = organization
				return


def link_customer_contacts():
	"""Same as above, for every existing contact in one statement."""
	frappe.db.sql(
		"""
		update `tabContact` c
		join `tabDynamic Link` d
			on d.parent = c.name and d.parenttype = 'Contact' and d.link_doctype = 'Customer'
		join `tabCRM Organization` o on o.customer = d.link_name
		set c.company_name = o.name
		where ifnull(c.company_name, '') = ''
		"""
	)


# ---------------------------------------------------------------------------
# Full sync
# ---------------------------------------------------------------------------


def sync_all_customers(commit_every: int = 200) -> dict:
	"""Bring every Customer into the CRM. Safe to run again: it only creates what
	is missing and corrects what differs."""
	if not ensure_custom_fields():
		return {"customers": 0, "failed": 0}

	customers = frappe.get_all("Customer", pluck="name", order_by="creation asc")
	failed = 0
	for index, customer in enumerate(customers, start=1):
		try:
			sync_customer(customer)
		except Exception:
			failed += 1
			frappe.db.rollback()
			frappe.log_error(frappe.get_traceback(), f"CRM: could not sync customer {customer}")
		if index % commit_every == 0:
			frappe.db.commit()

	link_customer_contacts()
	frappe.db.commit()
	return {"customers": len(customers), "failed": failed}


# ---------------------------------------------------------------------------
# CRM UI
# ---------------------------------------------------------------------------


@frappe.whitelist()
def get_account_owner(organization: str | None = None) -> str | None:
	"""The salesperson a new lead or deal for this organization defaults to."""
	if not organization:
		return None
	frappe.has_permission(ORGANIZATION, "read", throw=True)
	owner = frappe.db.get_value(ORGANIZATION, organization, "account_owner")
	if owner and frappe.db.get_value("User", owner, "enabled"):
		return owner
	return None


def guard_customer_fields(doc):
	"""Called from CRM Organization.validate: what the Customer owns is not
	edited in the CRM."""
	if frappe.flags.get(SYNC_FLAG) or not doc.meta.has_field("customer"):
		return
	if doc.is_new():
		# a prospect: never born linked, never inactive
		doc.customer = None
		doc.customer_group = None
		doc.disabled = 0
		return
	before = frappe.db.get_value(
		ORGANIZATION, doc.name, ["customer", "customer_group", "disabled", "tax_id"], as_dict=True
	)
	if not before:
		return
	doc.customer = before.customer
	doc.customer_group = before.customer_group
	doc.disabled = before.disabled
	if before.customer and (doc.tax_id or None) != (before.tax_id or None):
		frappe.throw(_("The NIF of a customer is changed on the Customer in ERPNext."))
