"""Management support on deals: the fields, a side-panel section, the
recipients setting and a shared "Needs Support" deals view."""
from __future__ import annotations

import json

import frappe

SIDE_PANEL = "CRM Deal-Side Panel"
SECTION = {
	"label": "Management Support",
	"name": "management_support_section",
	"opened": True,
	"columns": [
		{
			"name": "column_mS01",
			"fields": [
				"support_needed",
				"support_request",
				"support_status",
				"support_response",
				"support_requested_by",
				"support_requested_on",
			],
		}
	],
}


def execute():
	frappe.reload_doc("fcrm", "doctype", "crm_deal")
	frappe.reload_doc("fcrm", "doctype", "fcrm_settings")

	layout = frappe.db.get_value("CRM Fields Layout", SIDE_PANEL, "layout")
	if layout:
		sections = json.loads(layout)
		if not any(s.get("name") == SECTION["name"] for s in sections):
			sections.append(SECTION)
			frappe.db.set_value("CRM Fields Layout", SIDE_PANEL, "layout", json.dumps(sections))

	if not frappe.db.exists("CRM View Settings", {"dt": "CRM Deal", "label": "Needs Support"}):
		from isoft_crm.fcrm.doctype.crm_deal.crm_deal import CRMDeal

		defaults = CRMDeal.default_list_data()
		frappe.get_doc(
			{
				"doctype": "CRM View Settings",
				"label": "Needs Support",
				"type": "list",
				"dt": "CRM Deal",
				"route_name": "Deals",
				"user": "",
				"public": 1,
				"filters": json.dumps({"support_needed": 1, "support_status": ["!=", "Resolved"]}),
				"order_by": "modified desc",
				"columns": json.dumps(defaults["columns"]),
				"rows": json.dumps(defaults["rows"] + ["support_request", "support_status"]),
			}
		).insert(ignore_permissions=True)
