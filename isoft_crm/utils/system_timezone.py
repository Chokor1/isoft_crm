import frappe


def get_system_timezone():
	"""The site's time zone. Frappe has this from v15; v13 does not."""
	return frappe.db.get_single_value("System Settings", "time_zone") or "Africa/Luanda"
