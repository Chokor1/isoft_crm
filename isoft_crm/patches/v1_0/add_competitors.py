"""Competitors: the Competitor list, competitor offers on deals and the
competitor a deal was lost to. Adds the quick-entry form for a competitor and
a "Competitor Offers" section to the deal's Data tab."""
from __future__ import annotations

import json

import frappe

DATA_FIELDS = "CRM Deal-Data Fields"
SECTION = {
	"label": "Competitor Offers",
	"name": "competitor_offers_section",
	"opened": True,
	"columns": [{"name": "column_cOf1", "fields": ["competitors"]}],
}


def execute():
	for doctype in ("crm_competitor", "crm_deal_competitor", "crm_deal"):
		frappe.reload_doc("fcrm", "doctype", doctype)

	from isoft_crm.install import add_default_fields_layout

	add_default_fields_layout()  # only adds missing layouts

	layout = frappe.db.get_value("CRM Fields Layout", DATA_FIELDS, "layout")
	if layout:
		tabs = json.loads(layout)
		sections = tabs[0].get("sections") if tabs and "sections" in tabs[0] else tabs
		if not any(s.get("name") == SECTION["name"] for s in sections):
			sections.append(SECTION)
			frappe.db.set_value("CRM Fields Layout", DATA_FIELDS, "layout", json.dumps(tabs))

	# the lost section shown on deals that are already lost gets the new fields
	side = frappe.db.get_value("CRM Fields Layout", "CRM Deal-Side Panel", "layout")
	if side:
		sections = json.loads(side)
		for s in sections:
			if s.get("name") == "lost_reason_section":
				fields = s["columns"][0]["fields"]
				for f in ("lost_to_competitor", "competitor_price"):
					if f not in fields:
						fields.append(f)
		frappe.db.set_value("CRM Fields Layout", "CRM Deal-Side Panel", "layout", json.dumps(sections))
