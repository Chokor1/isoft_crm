# Copyright (c) 2026, ISOFT and contributors
# For license information, please see license.txt

from __future__ import annotations

from frappe.model.document import Document


class CRMCompetitor(Document):
	@staticmethod
	def default_list_data():
		columns = [
			{"label": "Competitor", "type": "Data", "key": "competitor_name", "width": "16rem"},
			{"label": "Website", "type": "Data", "key": "website", "width": "16rem"},
			{"label": "Last Modified", "type": "Datetime", "key": "modified", "width": "8rem"},
		]
		return {"columns": columns, "rows": ["name", "competitor_name", "website", "notes", "modified"]}
