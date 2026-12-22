"""Follow-up reminders.

Every 15 minutes each salesperson gets an in-app CRM notification for:
* a task falling due within the next 30 minutes,
* a task that has gone overdue (once),
* a planned visit starting within the next hour,
* a planned visit that has taken place but has no outcome recorded (once),
* a deal whose quotation is due by tomorrow and has none yet (once).

A flag on the task or visit records each reminder, and changing the due date or
the visit date clears it, so a rescheduled item is reminded again.

When "Email follow-up reminders" is ticked in FCRM Settings, a morning digest
also goes by email. It is off by default.
"""
from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import add_to_date, cint, escape_html, format_datetime, get_datetime, now_datetime

OPEN_TASK = ("not in", ["Done", "Canceled"])


def _window(doctype: str, field: str, start, end, **filters) -> list:
	"""Filters for `start <= field < end`. Frappe 13's "between" adds a whole day
	to the end of a Datetime range, so it cannot express a 30-minute window."""
	out = [[doctype, field, ">=", start], [doctype, field, "<", end]]
	out += [[doctype, k, *(v if isinstance(v, (list, tuple)) else ("=", v))] for k, v in filters.items()]
	return out
TASK_DUE_SOON_MINUTES = 30
VISIT_SOON_MINUTES = 60
# a visit with no duration is taken to last an hour before its outcome is asked for
VISIT_DEFAULT_SECONDS = 3600
OUTCOME_GRACE_MINUTES = 60


# ---------------------------------------------------------------------------
# notifications
# ---------------------------------------------------------------------------


def notify(
	to_user: str,
	text: str,
	doctype: str,
	docname: str,
	reference_doctype: str | None = None,
	reference_name: str | None = None,
	notification_type: str = "Reminder",
	from_user: str = "Administrator",
):
	"""One in-app CRM notification. `text` is HTML, already escaped."""
	if not to_user or not frappe.db.get_value("User", to_user, "enabled"):
		return
	frappe.get_doc(
		{
			"doctype": "CRM Notification",
			"from_user": from_user,
			"to_user": to_user,
			"type": notification_type,
			"notification_text": text,
			"notification_type_doctype": doctype,
			"notification_type_doc": docname,
			"reference_doctype": reference_doctype,
			"reference_name": reference_name,
		}
	).insert(ignore_permissions=True)


def _line(label: str, title: str, detail: str = "") -> str:
	html = (
		f'<div class="mb-2 leading-5 text-ink-gray-5"><span class="font-medium text-ink-gray-9">'
		f"{escape_html(label)}</span> {escape_html(title or '')}"
	)
	if detail:
		html += f" · {escape_html(detail)}"
	return html + "</div>"


def _when(value) -> str:
	return format_datetime(value, "dd-MM-yyyy HH:mm")


def _task_reference(task) -> tuple:
	if task.reference_doctype in ("CRM Lead", "CRM Deal") and task.reference_docname:
		return task.reference_doctype, task.reference_docname
	return None, None


def _visit_reference(visit) -> tuple:
	if visit.reference_doctype in ("CRM Lead", "CRM Deal") and visit.reference_docname:
		return visit.reference_doctype, visit.reference_docname
	if visit.organization:
		return "CRM Organization", visit.organization
	return None, None


# ---------------------------------------------------------------------------
# the 15-minute sweep
# ---------------------------------------------------------------------------


def send_reminders():
	now = now_datetime()
	_tasks_due_soon(now)
	_tasks_overdue(now)
	_visits_soon(now)
	_visits_without_outcome(now)
	_quotes_due(now)
	frappe.db.commit()


def _tasks_due_soon(now):
	tasks = frappe.get_all(
		"CRM Task",
		filters=_window(
			"CRM Task",
			"due_date",
			now,
			add_to_date(now, minutes=TASK_DUE_SOON_MINUTES),
			status=OPEN_TASK,
			reminder_sent=0,
		),
		fields=["name", "title", "due_date", "assigned_to", "owner", "reference_doctype", "reference_docname"],
	)
	for task in tasks:
		notify(
			task.assigned_to or task.owner,
			_line(_("Task due soon:"), task.title, _("due {0}").format(_when(task.due_date))),
			"CRM Task",
			task.name,
			*_task_reference(task),
		)
		frappe.db.set_value("CRM Task", task.name, "reminder_sent", 1, update_modified=False)


def _tasks_overdue(now):
	tasks = frappe.get_all(
		"CRM Task",
		filters={"status": OPEN_TASK, "overdue_reminder_sent": 0, "due_date": ["<", now]},
		fields=["name", "title", "due_date", "assigned_to", "owner", "reference_doctype", "reference_docname"],
	)
	for task in tasks:
		notify(
			task.assigned_to or task.owner,
			_line(_("Task overdue:"), task.title, _("was due {0}").format(_when(task.due_date))),
			"CRM Task",
			task.name,
			*_task_reference(task),
		)
		# an overdue task needs no "due soon" any more either
		frappe.db.set_value(
			"CRM Task",
			task.name,
			{"overdue_reminder_sent": 1, "reminder_sent": 1},
			update_modified=False,
		)


VISIT_FIELDS = [
	"name",
	"subject",
	"start",
	"duration",
	"salesperson",
	"location",
	"organization",
	"reference_doctype",
	"reference_docname",
]


def _visits_soon(now):
	visits = frappe.get_all(
		"CRM Visit",
		filters=_window(
			"CRM Visit",
			"start",
			now,
			add_to_date(now, minutes=VISIT_SOON_MINUTES),
			status="Planned",
			reminder_sent=0,
		),
		fields=VISIT_FIELDS,
	)
	for visit in visits:
		detail = _when(visit.start) + (f" · {visit.location}" if visit.location else "")
		notify(
			visit.salesperson,
			_line(_("Visit coming up:"), visit.subject, detail),
			"CRM Visit",
			visit.name,
			*_visit_reference(visit),
		)
		frappe.db.set_value("CRM Visit", visit.name, "reminder_sent", 1, update_modified=False)


def _visits_without_outcome(now):
	visits = frappe.get_all(
		"CRM Visit",
		filters={"status": "Planned", "outcome_reminder_sent": 0, "start": ["<", now]},
		fields=VISIT_FIELDS,
	)
	for visit in visits:
		ended = add_to_date(get_datetime(visit.start), seconds=cint(visit.duration) or VISIT_DEFAULT_SECONDS)
		if add_to_date(ended, minutes=OUTCOME_GRACE_MINUTES) > now:
			continue
		notify(
			visit.salesperson,
			_line(
				_("Record the outcome of your visit:"),
				visit.subject,
				_("on {0}").format(_when(visit.start)),
			),
			"CRM Visit",
			visit.name,
			*_visit_reference(visit),
		)
		frappe.db.set_value(
			"CRM Visit",
			visit.name,
			{"outcome_reminder_sent": 1, "reminder_sent": 1},
			update_modified=False,
		)


def _quotes_due(now):
	"""An RFQ whose quote is due by tomorrow and has no quotation yet."""
	if not frappe.get_meta("CRM Deal").has_field("quote_due_date"):
		return
	open_statuses = frappe.get_all("CRM Deal Status", filters={"type": ["not in", ["Won", "Lost"]]}, pluck="name")
	deals = frappe.get_all(
		"CRM Deal",
		filters={
			"quote_due_date": ["<=", add_to_date(now, days=1).date()],
			"quotation_count": 0,
			"quote_due_reminder_sent": 0,
			"status": ["in", open_statuses],
		},
		fields=["name", "organization", "lead_name", "rfq_number", "quote_due_date", "deal_owner", "owner"],
	)
	for deal in deals:
		title = deal.organization or deal.lead_name or deal.name
		detail = _("due {0}").format(format_datetime(deal.quote_due_date, "dd-MM-yyyy"))
		if deal.rfq_number:
			detail = _("RFQ {0}").format(deal.rfq_number) + " · " + detail
		notify(deal.deal_owner or deal.owner, _line(_("Quotation due:"), title, detail), "CRM Deal", deal.name, "CRM Deal", deal.name)
		frappe.db.set_value("CRM Deal", deal.name, "quote_due_reminder_sent", 1, update_modified=False)


# ---------------------------------------------------------------------------
# reset when rescheduled (called from the doctype controllers)
# ---------------------------------------------------------------------------


def reset_task_reminders(doc):
	if doc.is_new():
		return
	before = doc.get_doc_before_save()
	if before and (str(before.due_date or "") != str(doc.due_date or "") or before.status != doc.status):
		doc.reminder_sent = 0
		doc.overdue_reminder_sent = 0


def reset_visit_reminders(doc):
	if doc.is_new():
		return
	before = doc.get_doc_before_save()
	if before and (str(before.start or "") != str(doc.start or "") or before.status != doc.status):
		doc.reminder_sent = 0
		doc.outcome_reminder_sent = 0


# ---------------------------------------------------------------------------
# the morning email digest (off unless switched on)
# ---------------------------------------------------------------------------


def send_daily_digest():
	if not cint(frappe.db.get_single_value("FCRM Settings", "email_follow_up_reminders")):
		return
	now = now_datetime()
	end_of_day = get_datetime(now.strftime("%Y-%m-%d 23:59:59"))

	per_user: dict[str, dict[str, list]] = {}

	def add(user, key, row):
		if user:
			per_user.setdefault(user, {"overdue": [], "today": [], "visits": [], "outcome": []})[key].append(row)

	for t in frappe.get_all(
		"CRM Task",
		filters={"status": OPEN_TASK, "due_date": ["<", now]},
		fields=["title", "due_date", "assigned_to", "owner"],
		order_by="due_date asc",
	):
		add(t.assigned_to or t.owner, "overdue", (t.title, t.due_date))
	for t in frappe.get_all(
		"CRM Task",
		filters=_window("CRM Task", "due_date", now, end_of_day, status=OPEN_TASK),
		fields=["title", "due_date", "assigned_to", "owner"],
		order_by="due_date asc",
	):
		add(t.assigned_to or t.owner, "today", (t.title, t.due_date))
	for v in frappe.get_all(
		"CRM Visit",
		filters=_window("CRM Visit", "start", now, end_of_day, status="Planned"),
		fields=["subject", "start", "salesperson"],
		order_by="start asc",
	):
		add(v.salesperson, "visits", (v.subject, v.start))
	for v in frappe.get_all(
		"CRM Visit",
		filters={"status": "Planned", "start": ["<", now]},
		fields=["subject", "start", "salesperson"],
		order_by="start asc",
	):
		add(v.salesperson, "outcome", (v.subject, v.start))

	sections = [
		("overdue", _("Overdue tasks")),
		("today", _("Tasks due today")),
		("visits", _("Visits today")),
		("outcome", _("Visits without an outcome")),
	]
	url = frappe.utils.get_url("/crm/tasks")
	for user, groups in per_user.items():
		if not frappe.db.get_value("User", user, "enabled"):
			continue
		html = ""
		for key, title in sections:
			if groups[key]:
				items = "".join(f"<li>{escape_html(name or '')} — {_when(when)}</li>" for name, when in groups[key])
				html += f"<h4>{escape_html(title)} ({len(groups[key])})</h4><ul>{items}</ul>"
		if not html:
			continue
		html += f'<p><a href="{url}">{escape_html(_("Open the CRM"))}</a></p>'
		frappe.sendmail(recipients=[user], subject=_("Your CRM follow-ups for today"), message=html, delayed=True)
