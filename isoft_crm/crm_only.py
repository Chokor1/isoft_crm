"""Users who work in the CRM and nowhere else.

A user is "CRM only" when every module except the CRM's own is blocked on their
User record (Module access) and they may open the CRM. For them the desk home is
the CRM: opening ``/app`` (which is also where the login page sends desk users)
lands on ``/crm``. Deeper desk links such as a Quotation opened from a deal keep
working.
"""
from __future__ import annotations

import frappe

CRM_MODULES = {"FCRM", "Lead Syncing", "Domain Enrichment"}
DESK_HOME_PATHS = {"/app", "/app/home", "/desk"}


def is_crm_only(user: str | None = None) -> bool:
	user = user or frappe.session.user
	if user in ("Guest", "Administrator"):
		return False
	blocked = set(
		frappe.get_all("Block Module", filters={"parent": user, "parenttype": "User"}, pluck="module")
	)
	if "FCRM" in blocked:
		return False
	allowed = set(frappe.get_all("Module Def", pluck="name")) - blocked
	return allowed <= CRM_MODULES


def before_request():
	"""Send a CRM-only user from the desk home to the CRM."""
	request = getattr(frappe.local, "request", None)
	if not request or request.method != "GET":
		return
	if (request.path.rstrip("/") or "/") not in DESK_HOME_PATHS:
		return
	try:
		crm_only = is_crm_only()
	except Exception:
		return  # never block a page load over this

	if crm_only:
		from werkzeug.exceptions import abort
		from werkzeug.utils import redirect

		# 302: the rule follows the user's module access, so it must not be cached
		abort(redirect("/crm", code=302))
