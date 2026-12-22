"""Frappe 13 port: request adapter and stand-ins for core endpoints the CRM UI calls.

The CRM frontend (frappe-ui) posts JSON bodies and expects Frappe 15 behaviour:

* Frappe 13 keeps only the first element of any list sent in a JSON body. The
  ``before_request`` hook below rebuilds the arguments for requests coming from the
  CRM UI, so lists and objects reach the CRM's own methods intact, and are passed as
  JSON text to Frappe 13 core methods (which is what those expect).
* A few core endpoints the UI calls do not exist in Frappe 13. They are mapped to the
  functions in this module through ``override_whitelisted_methods`` in hooks.py.
"""
from __future__ import annotations

import json

import frappe

API_PREFIX = "/api/method/"

# core endpoint the UI calls -> stand-in in this module
METHOD_OVERRIDES = {
	"frappe.apps.get_apps": "isoft_crm.frappe13_api.get_apps",
	"frappe.onboarding.get_onboarding_status": "isoft_crm.frappe13_api.get_onboarding_status",
	"frappe.onboarding.update_user_onboarding_status": "isoft_crm.frappe13_api.update_user_onboarding_status",
	"frappe.utils.telemetry.pulse.client.boot_config": "isoft_crm.frappe13_api.pulse_boot_config",
	"frappe.core.doctype.user.user.get_current_user_roles": "isoft_crm.frappe13_api.get_current_user_roles",
	"frappe.client.get_doc_permissions": "isoft_crm.frappe13_api.get_doc_permissions",
	"frappe.desk.form.assign_to.remove_multiple": "isoft_crm.frappe13_api.remove_multiple_assignments",
	"frappe.integrations.frappe_providers.frappecloud_billing.current_site_info": "isoft_crm.frappe13_api.current_site_info",
	"frappe.desk.search.search_link": "isoft_crm.frappe13_api.search_link",
}


def _is_crm_ui_request(request) -> bool:
	if request.path.startswith(API_PREFIX + "isoft_crm."):
		return True
	referer = request.headers.get("Referer") or ""
	if not referer:
		return False
	try:
		from urllib.parse import urlparse

		path = urlparse(referer).path
	except Exception:
		return False
	return path == "/crm" or path.startswith("/crm/") or path.startswith("/crm-form/")


def before_request():
	"""Rebuild ``frappe.form_dict`` for JSON requests sent by the CRM UI."""
	request = getattr(frappe.local, "request", None)
	if not request or not request.path.startswith("/api/"):
		return
	if "application/json" not in (request.content_type or ""):
		return
	if not _is_crm_ui_request(request):
		return

	body = request.get_data(as_text=True)
	if not body:
		return  # GET with query-string arguments: Frappe 13 already handles it
	try:
		data = json.loads(body)
	except ValueError:
		return
	if not isinstance(data, dict):
		return

	cmd = request.path[len(API_PREFIX) :] if request.path.startswith(API_PREFIX) else ""
	target = METHOD_OVERRIDES.get(cmd, cmd)
	if not target.startswith("isoft_crm."):
		# Frappe 13 core methods expect lists/objects as JSON text
		data = {k: (json.dumps(v) if isinstance(v, (list, dict)) else v) for k, v in data.items()}

	data.pop("_", None)
	frappe.local.form_dict = frappe._dict(data)


# ------------------------------------------------------------ stand-ins ----
@frappe.whitelist()
def get_apps():
	return []


def _onboarding_key() -> str:
	return "crm_onboarding_status"


@frappe.whitelist()
def get_onboarding_status():
	value = frappe.defaults.get_user_default(_onboarding_key())
	try:
		return json.loads(value) if value else {}
	except ValueError:
		return {}


@frappe.whitelist()
def update_user_onboarding_status(steps=None, appName=None):
	steps = frappe.parse_json(steps) if isinstance(steps, str) else steps
	status = get_onboarding_status()
	status[f"{appName}_onboarding_status"] = steps
	frappe.defaults.set_user_default(_onboarding_key(), json.dumps(status))
	return status


@frappe.whitelist(allow_guest=True)
def pulse_boot_config():
	return {"enabled": False}


@frappe.whitelist()
def get_current_user_roles():
	return frappe.get_roles()


@frappe.whitelist()
def get_doc_permissions(doctype=None, docname=None):
	from frappe.permissions import get_doc_permissions as _get_doc_permissions

	doc = frappe.get_doc(doctype, docname)
	doc.check_permission("read")
	return {"permissions": _get_doc_permissions(doc)}


@frappe.whitelist()
def remove_multiple_assignments(doctype=None, names=None, ignore_permissions=False):
	from frappe.desk.form.assign_to import remove

	names = frappe.parse_json(names) if isinstance(names, str) else (names or [])
	for name in names:
		assignees = frappe.get_all(
			"ToDo",
			filters={"reference_type": doctype, "reference_name": name, "status": ("!=", "Cancelled")},
			pluck="owner",
		)
		for assignee in assignees:
			remove(doctype, name, assignee)


@frappe.whitelist()
def current_site_info():
	return {}


@frappe.whitelist()
def search_link(
	doctype=None,
	txt="",
	query=None,
	filters=None,
	page_length=20,
	searchfield=None,
	reference_doctype=None,
	ignore_user_permissions=False,
	**kwargs,
):
	"""Frappe 13 puts link search results in ``results``; the CRM UI reads the
	standard ``message``. The desk keeps getting ``results`` exactly as before."""
	from frappe.desk.search import search_link as _search_link

	if isinstance(filters, (dict, list)):
		filters = json.dumps(filters)
	_search_link(
		doctype,
		txt or "",
		query=query,
		filters=filters,
		page_length=page_length,
		searchfield=searchfield,
		reference_doctype=reference_doctype,
		ignore_user_permissions=ignore_user_permissions,
	)
	request = getattr(frappe.local, "request", None)
	if request and _is_crm_ui_request(request):
		return frappe.response.pop("results", [])
