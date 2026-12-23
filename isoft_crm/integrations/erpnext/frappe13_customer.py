"""Frappe 13 port: ERPNext 15 ships ``erpnext.crm.frappe_crm_api`` for the CRM to
create Customers. ERPNext 13 does not, so the same job is done here.

The CRM and ERPNext share one site, so the deal's Contacts and Address already
exist: they are linked to the new Customer instead of being duplicated.
"""
from __future__ import annotations

import json

import frappe


def create_customer(customer_data: dict) -> str | None:
	customer_data = dict(customer_data or {})
	contacts = _load(customer_data.pop("contacts", None)) or []
	address = _load(customer_data.pop("address", None))

	existing = customer_data.pop("existing_customer", None)
	customer_name = (existing if existing and frappe.db.exists("Customer", existing) else None) or frappe.db.exists(
		"Customer", {"customer_name": customer_data.get("customer_name")}
	)
	if not customer_name:
		customer_name = _customer_for_tax_id(customer_data)
	if not customer_name:
		meta = frappe.get_meta("Customer")
		values = {
			key: value
			for key, value in customer_data.items()
			if value not in (None, "") and meta.has_field(key)
		}
		if values.get("default_currency") and not frappe.db.exists("Currency", values["default_currency"]):
			values.pop("default_currency")
		customer = frappe.get_doc({"doctype": "Customer", **values})
		customer.flags.ignore_permissions = True
		customer.insert()
		customer_name = customer.name
	elif customer_data.get("crm_deal") and frappe.get_meta("Customer").has_field("crm_deal"):
		if not frappe.db.get_value("Customer", customer_name, "crm_deal"):
			frappe.db.set_value("Customer", customer_name, "crm_deal", customer_data["crm_deal"])

	for contact in contacts:
		_link("Contact", _find_contact(contact), customer_name)
	if address and address.get("name"):
		_link("Address", address.get("name"), customer_name)

	return customer_name


def _customer_for_tax_id(customer_data: dict) -> str | None:
	"""Apply the site's "one Customer per Tax ID" rule before inserting.

	With Accounts Settings > Unique Tax ID on, ERPNext refuses a second Customer
	with the same Tax ID. So a deal whose organization carries the Tax ID of an
	existing Customer belongs to that Customer, and an organization without a Tax
	ID is asked for one instead of failing on the form's default value.
	"""
	from frappe import _

	if not frappe.db.get_single_value("Accounts Settings", "unique_tax_id"):
		return None
	field = frappe.get_meta("Customer").get_field("tax_id")
	if not field:
		return None

	exempt = frappe.db.get_single_value("Accounts Settings", "skip_default_tax_id")
	tax_id = (customer_data.get("tax_id") or "").strip()
	if tax_id:
		if tax_id == exempt:
			return None
		return frappe.db.get_value("Customer", {"tax_id": tax_id}, "name")

	default = (field.default or "").strip()
	blocked = (default and default != exempt and frappe.db.exists("Customer", {"tax_id": default})) or (
		not default and field.reqd
	)
	if blocked:
		frappe.throw(
			_(
				"Add the Tax ID (NIF) of {0} before creating a quotation. "
				"ERPNext needs a Tax ID that no other customer uses to create the customer."
			).format(frappe.bold(customer_data.get("customer_name") or _("this organization"))),
			title=_("Tax ID needed"),
		)
	return None


def _load(value):
	if isinstance(value, str):
		try:
			return json.loads(value)
		except ValueError:
			return None
	return value


def _find_contact(contact: dict) -> str | None:
	name = contact.get("contact")
	if name and frappe.db.exists("Contact", name):
		return name
	if contact.get("email"):
		return frappe.db.get_value("Contact Email", {"email_id": contact["email"]}, "parent")
	return None


def _link(doctype: str, name: str | None, customer: str):
	"""Add the Customer to the Contact's / Address's links, once."""
	if not name or not frappe.db.exists(doctype, name):
		return
	if frappe.db.exists(
		"Dynamic Link",
		{"parenttype": doctype, "parent": name, "link_doctype": "Customer", "link_name": customer},
	):
		return
	doc = frappe.get_doc(doctype, name)
	doc.append("links", {"link_doctype": "Customer", "link_name": customer})
	doc.flags.ignore_permissions = True
	doc.save()
