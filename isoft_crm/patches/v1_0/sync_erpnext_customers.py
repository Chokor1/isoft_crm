"""Every ERPNext Customer becomes a CRM Organization, with an account owner.

Adds the customer fields to the Organization's side panel and quick filters, a
shared "My Customers" view, and brings the existing customers in.
"""
from __future__ import annotations

import json

import frappe

from isoft_crm.integrations.erpnext import customer_sync

SIDE_PANEL = "CRM Organization-Side Panel"
# (field, the field it goes after)
SIDE_PANEL_FIELDS = [
	("tax_id", "organization_name"),
	("account_owner", "tax_id"),
	("customer", "account_owner"),
	("customer_group", "customer"),
	("disabled", None),
]
OLD_QUICK_FILTERS = ["organization_name", "no_of_employees", "territory", "industry"]
NEW_QUICK_FILTERS = ["organization_name", "tax_id", "account_owner", "territory", "industry"]


def execute():
	frappe.reload_doc("fcrm", "doctype", "crm_organization")
	has_erpnext = customer_sync.ensure_custom_fields()

	add_side_panel_fields(has_erpnext)
	update_quick_filters()
	add_my_customers_view()

	if has_erpnext:
		customer_sync.sync_all_customers()


def add_side_panel_fields(has_erpnext: bool):
	layout = frappe.db.get_value("CRM Fields Layout", SIDE_PANEL, "layout")
	if not layout:
		return
	sections = json.loads(layout)
	if not sections or not sections[0].get("columns"):
		return
	present = {
		field for section in sections for column in section.get("columns", []) for field in column.get("fields", [])
	}
	fields = sections[0]["columns"][0].setdefault("fields", [])
	for fieldname, after in SIDE_PANEL_FIELDS:
		if fieldname in present:
			continue
		if fieldname in ("customer", "customer_group") and not has_erpnext:
			continue
		if after in fields:
			fields.insert(fields.index(after) + 1, fieldname)
		else:
			fields.append(fieldname)
	frappe.db.set_value("CRM Fields Layout", SIDE_PANEL, "layout", json.dumps(sections))


def update_quick_filters():
	name = frappe.db.get_value("CRM Global Settings", {"dt": "CRM Organization", "type": "Quick Filters"}, "name")
	if not name:
		return
	current = json.loads(frappe.db.get_value("CRM Global Settings", name, "json") or "[]")
	# leave a list a manager has already customised
	if current == OLD_QUICK_FILTERS:
		frappe.db.set_value("CRM Global Settings", name, "json", json.dumps(NEW_QUICK_FILTERS))


def add_my_customers_view():
	if frappe.db.exists("CRM View Settings", {"dt": "CRM Organization", "label": "My Customers"}):
		return
	from isoft_crm.fcrm.doctype.crm_organization.crm_organization import CRMOrganization

	defaults = CRMOrganization.default_list_data()
	frappe.get_doc(
		{
			"doctype": "CRM View Settings",
			"label": "My Customers",
			"icon": "",
			"type": "list",
			"dt": "CRM Organization",
			"route_name": "Organizations",
			"user": "",
			"public": 1,
			"filters": json.dumps({"account_owner": "@me"}),
			"order_by": "organization_name asc",
			"columns": json.dumps(defaults["columns"]),
			"rows": json.dumps(defaults["rows"]),
		}
	).insert(ignore_permissions=True)
