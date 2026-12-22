"""RFQ and quotation tracking on deals: the new deal fields, an "RFQ Received"
stage before "Proposal/Quotation", an "RFQ & Quotation" side-panel section, and
the quotation summary for deals that already have quotations."""
from __future__ import annotations

import json

import frappe

SIDE_PANEL = "CRM Deal-Side Panel"
SECTION = {
	"label": "RFQ & Quotation",
	"name": "rfq_quotation_section",
	"opened": True,
	"columns": [
		{
			"name": "column_rfqQ",
			"fields": [
				"rfq_number",
				"rfq_date",
				"quote_due_date",
				"latest_quotation",
				"quotation_status",
				"quoted_amount",
				"quotation_count",
			],
		}
	],
}


def execute():
	frappe.reload_doc("fcrm", "doctype", "crm_deal")
	add_rfq_stage()
	add_side_panel_section()
	if frappe.db.exists("DocType", "Quotation") and frappe.get_meta("Quotation").has_field("crm_deal"):
		from isoft_crm.pipeline import refresh_deal_quotations

		for deal in frappe.get_all("Quotation", filters={"crm_deal": ["is", "set"]}, pluck="crm_deal", distinct=True):
			refresh_deal_quotations(deal)


def add_rfq_stage():
	if frappe.db.exists("CRM Deal Status", "RFQ Received"):
		return
	quotation = frappe.db.get_value(
		"CRM Deal Status", "Proposal/Quotation", ["position", "color", "probability"], as_dict=True
	)
	if quotation:
		position = quotation.position
		frappe.db.sql(
			"update `tabCRM Deal Status` set position = position + 1 where position >= %s", position
		)
	else:
		position = (frappe.db.sql("select max(position) from `tabCRM Deal Status` where type in ('Open','Ongoing')")[0][0] or 0) + 1
	doc = frappe.new_doc("CRM Deal Status")
	doc.deal_status = "RFQ Received"
	doc.type = "Ongoing"
	doc.position = position
	doc.probability = 40
	doc.color = (quotation and quotation.color) or "blue"
	doc.insert(ignore_permissions=True)


def add_side_panel_section():
	layout = frappe.db.get_value("CRM Fields Layout", SIDE_PANEL, "layout")
	if not layout:
		return
	sections = json.loads(layout)
	if any(s.get("name") == SECTION["name"] for s in sections):
		return
	sections.append(SECTION)
	frappe.db.set_value("CRM Fields Layout", SIDE_PANEL, "layout", json.dumps(sections))
