"""Follow-up reminders: reminder flags on tasks and visits, the Reminder and
Support notification types and the email switch.

Items that went overdue more than a week ago are marked as already reminded, so
the first sweep does not bury everyone in old notifications."""
from __future__ import annotations

import frappe
from frappe.utils import add_days, now_datetime


def execute():
	for doctype in ("crm_task", "crm_visit", "crm_notification", "fcrm_settings"):
		frappe.reload_doc("fcrm", "doctype", doctype)

	cutoff = add_days(now_datetime(), -7)
	frappe.db.sql(
		"""update `tabCRM Task` set reminder_sent = 1, overdue_reminder_sent = 1
		where due_date < %s and status not in ('Done', 'Canceled')""",
		cutoff,
	)
	frappe.db.sql(
		"""update `tabCRM Visit` set reminder_sent = 1, outcome_reminder_sent = 1
		where start < %s and status = 'Planned'""",
		cutoff,
	)
