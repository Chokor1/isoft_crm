"""Visits and meetings: the Visit doctype and its quick-entry form layout."""
from __future__ import annotations

import frappe

LAYOUT = "CRM Visit-Quick Entry"


def execute():
	frappe.reload_doc("fcrm", "doctype", "crm_visit")
	if frappe.db.exists("CRM Fields Layout", LAYOUT):
		return

	from isoft_crm.install import add_default_fields_layout

	# only creates the layouts that are missing, so nothing a manager edited changes
	add_default_fields_layout()
