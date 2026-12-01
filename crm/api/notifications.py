from __future__ import annotations

import frappe
from frappe.query_builder import Order


@frappe.whitelist()
def get_notifications():
	Notification = frappe.qb.DocType("CRM Notification")
	query = (
		frappe.qb.from_(Notification)
		.select("*")
		.where(Notification.to_user == frappe.session.user)
		.orderby("creation", order=Order.desc)
	)
	notifications = query.run(as_dict=True)

	_notifications = []
	for notification in notifications:
		_notifications.append(
			{
				"name": notification.name,
				"creation": notification.creation,
				"from_user": {
					"name": notification.from_user,
					"full_name": frappe.get_value("User", notification.from_user, "full_name"),
				},
				"type": notification.type,
				"to_user": notification.to_user,
				"read": notification.read,
				"hash": get_hash(notification),
				"notification_text": notification.notification_text,
				"notification_type_doctype": notification.notification_type_doctype,
				"notification_type_doc": notification.notification_type_doc,
				"reference_doctype": ("deal" if notification.reference_doctype == "CRM Deal" else "lead"),
				"reference_name": notification.reference_name,
				"route_name": get_route_name(notification),
			}
		)

	return _notifications


@frappe.whitelist()
def mark_as_read(doc: str | None = None):
	user = frappe.session.user
	filters = {"to_user": user, "read": False}
	or_filters = []
	if doc:
		or_filters = [
			{"comment": doc},
			{"notification_type_doc": doc},
		]
	for n in frappe.get_all("CRM Notification", filters=filters, or_filters=or_filters):
		d = frappe.get_doc("CRM Notification", n.name)
		d.read = True
		d.save()


ROUTES = {"CRM Deal": "Deal", "CRM Lead": "Lead", "CRM Organization": "Organization"}
# a reminder about a task or visit that belongs to no record opens its list
LIST_ROUTES = {"CRM Task": "Tasks", "CRM Visit": "Visits"}


def get_route_name(notification):
	if notification.reference_doctype in ROUTES and notification.reference_name:
		return ROUTES[notification.reference_doctype]
	if notification.type in ("Reminder", "Support"):
		return LIST_ROUTES.get(notification.notification_type_doctype, "")
	return "Lead"


def get_hash(notification):
	_hash = ""
	if notification.type == "Mention" and notification.notification_type_doc:
		_hash = "#" + notification.notification_type_doc
		if notification.notification_type_doctype == "FCRM Note":
			_hash = "#notes"

	if notification.type == "WhatsApp":
		_hash = "#whatsapp"

	if notification.type == "Reminder" and notification.reference_doctype in ("CRM Lead", "CRM Deal"):
		_hash = {"CRM Task": "#tasks", "CRM Visit": "#visits"}.get(notification.notification_type_doctype, "")

	if notification.type == "Assignment" and notification.notification_type_doctype == "CRM Task":
		_hash = "#tasks"
		if "has been removed by" in notification.message:
			_hash = ""
	return _hash
