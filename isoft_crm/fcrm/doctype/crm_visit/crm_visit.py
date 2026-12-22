# Copyright (c) 2026, ISOFT and contributors
# For license information, please see license.txt

"""A customer visit or meeting: what was planned, who went, who was met and
what came out of it. Linked to the lead or deal it belongs to and to the
organization, so it shows on all three."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import get_datetime, now_datetime, strip_html

REFERENCE_DOCTYPES = ("CRM Lead", "CRM Deal")


class CRMVisit(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		attendees: DF.SmallText | None
		duration: DF.Duration | None
		location: DF.Data | None
		next_step: DF.Data | None
		organization: DF.Link | None
		outcome: DF.TextEditor | None
		reference_docname: DF.DynamicLink | None
		reference_doctype: DF.Link | None
		salesperson: DF.Link
		start: DF.Datetime
		status: DF.Literal["Planned", "Done", "Cancelled"]
		subject: DF.Data
		visit_type: DF.Literal["Visit", "Meeting", "Video Meeting"]
	# end: auto-generated types

	def before_validate(self):
		if not self.start:
			self.start = now_datetime()
		if not self.salesperson:
			self.salesperson = frappe.session.user
		self.set_organization()

	def validate(self):
		from isoft_crm.followups import reset_visit_reminders

		reset_visit_reminders(self)
		if self.reference_doctype and self.reference_doctype not in REFERENCE_DOCTYPES:
			frappe.throw(_("A visit can only be linked to a lead or a deal."))
		if self.status == "Done":
			if get_datetime(self.start) > now_datetime():
				frappe.throw(_("A visit in the future cannot be marked Done. Change the date or the status."))
			if not strip_html(self.outcome or "").strip():
				frappe.throw(_("Write the outcome of the visit before marking it Done."))

	def set_organization(self):
		"""Take the organization from the lead or deal when none was chosen."""
		if self.organization or not (self.reference_doctype and self.reference_docname):
			return
		organization = frappe.db.get_value(self.reference_doctype, self.reference_docname, "organization")
		# a lead's organization is typed text, so it may not be a record
		if organization and frappe.db.exists("CRM Organization", organization):
			self.organization = organization

	@staticmethod
	def default_list_data():
		columns = [
			{"label": "Subject", "type": "Data", "key": "subject", "width": "16rem"},
			{"label": "Type", "type": "Select", "key": "visit_type", "width": "8rem"},
			{"label": "Status", "type": "Select", "key": "status", "width": "7rem"},
			{"label": "Date & Time", "type": "Datetime", "key": "start", "width": "10rem"},
			{
				"label": "Organization",
				"type": "Link",
				"key": "organization",
				"options": "CRM Organization",
				"width": "14rem",
			},
			{"label": "Salesperson", "type": "Link", "key": "salesperson", "options": "User", "width": "10rem"},
		]
		rows = [
			"name",
			"subject",
			"visit_type",
			"status",
			"start",
			"organization",
			"salesperson",
			"location",
			"reference_doctype",
			"reference_docname",
			"modified",
		]
		return {"columns": columns, "rows": rows}


VISIT_FIELDS = [
	"name",
	"subject",
	"visit_type",
	"status",
	"start",
	"duration",
	"location",
	"salesperson",
	"organization",
	"attendees",
	"outcome",
	"next_step",
	"reference_doctype",
	"reference_docname",
	"owner",
	"creation",
	"modified",
]


def get_linked_visits(name: str) -> list:
	"""Visits recorded on one lead or deal, shaped for the activity timeline."""
	visits = frappe.get_all(
		"CRM Visit",
		filters={"reference_docname": name},
		fields=VISIT_FIELDS,
		order_by="start desc",
	)
	for visit in visits:
		visit["activity_type"] = "visit"
	return visits
