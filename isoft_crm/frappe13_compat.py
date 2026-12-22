"""Compatibility layer: lets the CRM (written for Frappe 15) run on Frappe 13.

Imported once from ``isoft_crm/__init__.py``. It registers small stand-in modules and
functions for Frappe APIs that only exist in v14+, so the rest of the app can keep
its upstream imports unchanged. Everything here is additive: nothing existing in
Frappe is replaced, a stand-in is only installed when the real thing is missing.
"""
from __future__ import annotations

import functools
import importlib
import sys
import types


def _module(name: str) -> types.ModuleType | None:
	"""Return a new empty stand-in module registered as ``name``, or None if the
	real module exists."""
	try:
		importlib.import_module(name)
		return None
	except ImportError:
		pass
	mod = types.ModuleType(name)
	mod.__frappe13_compat__ = True
	sys.modules[name] = mod
	parent_name, _, child = name.rpartition(".")
	if parent_name:
		parent = sys.modules.get(parent_name)
		if parent is None:
			try:
				parent = importlib.import_module(parent_name)
			except ImportError:
				parent = _module(parent_name)
		if parent is not None and not hasattr(parent, child):
			setattr(parent, child, mod)
	return mod


# ---------------------------------------------------------------- caching ----
def _request_cache(func):
	"""Cache the result for the lifetime of the current request."""

	@functools.wraps(func)
	def wrapper(*args, **kwargs):
		import frappe

		store = getattr(frappe.local, "_crm_request_cache", None)
		if store is None:
			store = frappe.local._crm_request_cache = {}
		try:
			key = (func.__module__, func.__qualname__, args, tuple(sorted(kwargs.items())))
			hash(key)
		except TypeError:
			return func(*args, **kwargs)
		if key not in store:
			store[key] = func(*args, **kwargs)
		return store[key]

	return wrapper


def _passthrough_cache(*dargs, **dkwargs):
	"""site_cache / redis_cache stand-in: no caching, same call signature."""
	if len(dargs) == 1 and callable(dargs[0]) and not dkwargs:
		func = dargs[0]
		func.clear_cache = lambda *a, **k: None
		return func

	def decorator(func):
		func.clear_cache = lambda *a, **k: None
		return func

	return decorator


# ------------------------------------------------------------ linked docs ----
def _get_linked_docs(doc, method="Delete"):
	import frappe
	from frappe.model.delete_doc import doctypes_to_skip
	from frappe.model.rename_doc import get_link_fields

	docs = []
	for lf in get_link_fields(doc.doctype):
		link_dt, link_field, issingle = lf["parent"], lf["fieldname"], lf["issingle"]
		if issingle:
			continue
		try:
			meta = frappe.get_meta(link_dt)
		except Exception:
			continue
		if getattr(meta, "is_virtual", 0) or not frappe.db.table_exists(link_dt):
			continue
		fields = ["name", "docstatus"]
		if meta.istable:
			fields.extend(["parent", "parenttype"])
		for item in frappe.db.get_values(link_dt, {link_field: doc.name}, fields, as_dict=True):
			item_parent = getattr(item, "parent", None)
			linked_doctype = item.parenttype if item_parent else link_dt
			if linked_doctype in doctypes_to_skip:
				continue
			reference_docname = item_parent or item.name
			if linked_doctype == doc.doctype and reference_docname == doc.name:
				continue
			if method == "Cancel" and item.docstatus != 1:
				continue
			docs.append(
				{
					"doc": doc.name,
					"reference_doctype": linked_doctype,
					"reference_docname": reference_docname,
				}
			)
	return docs


def _get_dynamic_linked_docs(doc, method="Delete"):
	import frappe
	from frappe.model.delete_doc import doctypes_to_skip
	from frappe.model.dynamic_links import get_dynamic_link_map

	docs = []
	for df in get_dynamic_link_map().get(doc.doctype, []):
		if df.parent in doctypes_to_skip:
			continue
		try:
			meta = frappe.get_meta(df.parent)
		except Exception:
			continue
		if meta.issingle:
			refdoc = frappe.db.get_singles_dict(df.parent)
			if refdoc.get(df.options) == doc.doctype and refdoc.get(df.fieldname) == doc.name:
				docs.append(
					{"doc": doc.name, "reference_doctype": df.parent, "reference_docname": df.parent}
				)
			continue
		if not frappe.db.table_exists(df.parent):
			continue
		extra = ", `parent`, `parenttype`" if meta.istable else ""
		rows = frappe.db.sql(
			"select name, docstatus {extra} from `tab{parent}` where `{options}`=%s and `{fieldname}`=%s".format(
				extra=extra, parent=df.parent, options=df.options, fieldname=df.fieldname
			),
			(doc.doctype, doc.name),
			as_dict=True,
		)
		for refdoc in rows:
			reference_doctype = refdoc.parenttype if meta.istable else df.parent
			reference_docname = refdoc.parent if meta.istable else refdoc.name
			if reference_doctype in doctypes_to_skip:
				continue
			if method == "Cancel" and refdoc.docstatus != 1:
				continue
			docs.append(
				{
					"doc": doc.name,
					"reference_doctype": reference_doctype,
					"reference_docname": reference_docname,
				}
			)
	return docs


# ---------------------------------------------------------------- install ----
def install():
	import frappe

	if getattr(frappe, "_crm_frappe13_compat", False):
		return
	frappe._crm_frappe13_compat = True

	# frappe.types.DF (only used for type hints)
	mod = _module("frappe.types")
	if mod:

		class _DF:
			def __getattr__(self, name):
				return object

		mod.DF = _DF()

	# frappe.utils.caching
	mod = _module("frappe.utils.caching")
	if mod:
		mod.request_cache = _request_cache
		mod.site_cache = _passthrough_cache
		mod.redis_cache = _passthrough_cache

	# frappe.utils.telemetry / frappe.pulse: product analytics, disabled here
	mod = _module("frappe.utils.telemetry")
	if mod:
		mod.capture = lambda *a, **k: None
		mod.capture_doc = lambda *a, **k: None
		mod.init_telemetry = lambda *a, **k: None
		mod.is_pulse_enabled = lambda *a, **k: False
		mod.POSTHOG_PROJECT_FIELD = "posthog_project_id"
		mod.POSTHOG_HOST_FIELD = "posthog_host"
	mod = _module("frappe.pulse.utils")
	if mod:
		mod.get_frappe_version = lambda: frappe.__version__

	# frappe.core.api.file
	mod = _module("frappe.core.api.file")
	if mod:
		from frappe.core.doctype.file.file import get_max_file_size

		mod.get_max_file_size = get_max_file_size

	# Frappe Cloud helpers: this is never a Frappe Cloud site
	mod = _module("frappe.integrations.frappe_providers.frappecloud_billing")
	if mod:
		mod.is_fc_site = lambda: False
		mod.current_site_info = lambda: {}
	mod = _module("frappe.cloud")
	if mod:
		mod.is_fc_site = lambda: False

	# full text search over activities (sqlite FTS) is not available
	mod = _module("frappe.search.sqlite_search")
	if mod:

		class SQLiteSearchIndexMissingError(Exception):
			pass

		class SQLiteSearch:
			INDEX_NAME = ""
			INDEX_SCHEMA: dict = {}
			INDEXABLE_DOCTYPES: dict = {}

			def __init__(self, *args, **kwargs):
				pass

			def search(self, *args, **kwargs):
				raise SQLiteSearchIndexMissingError

			def index_exists(self):
				return False

			def build_index(self, *args, **kwargs):
				return None

			def index_doc(self, *args, **kwargs):
				return None

			def remove_doc(self, *args, **kwargs):
				return None

		mod.SQLiteSearch = SQLiteSearch
		mod.SQLiteSearchIndexMissingError = SQLiteSearchIndexMissingError
		mod.build_index_in_background = lambda *a, **k: None

	# single functions missing from existing modules -------------------------
	import frappe.desk.form.assign_to as assign_to

	if not hasattr(assign_to, "_add"):

		def _add(args=None, ignore_permissions=False):
			return assign_to.add(args)

		assign_to._add = _add

	import frappe.share

	if not hasattr(frappe.share, "add_docshare"):
		frappe.share.add_docshare = frappe.share.add

	import frappe.utils.background_jobs as background_jobs

	if not hasattr(background_jobs, "is_job_enqueued"):
		background_jobs.is_job_enqueued = lambda job_id=None: False

	import frappe.model.delete_doc as delete_doc

	if not hasattr(delete_doc, "get_linked_docs"):
		delete_doc.get_linked_docs = _get_linked_docs
	if not hasattr(delete_doc, "get_dynamic_linked_docs"):
		delete_doc.get_dynamic_linked_docs = _get_dynamic_linked_docs

	import frappe.query_builder.functions as qb_functions

	if not hasattr(qb_functions, "DateFormat"):
		from pypika import CustomFunction

		qb_functions.DateFormat = CustomFunction("DATE_FORMAT", ["date", "format"])

	import frappe.translate

	if not hasattr(frappe.translate, "get_all_translations"):
		frappe.translate.get_all_translations = lambda lang: frappe.translate.get_full_dict(lang)

	if not hasattr(frappe, "is_setup_complete"):
		frappe.is_setup_complete = lambda: bool(
			frappe.utils.cint(frappe.db.get_single_value("System Settings", "setup_complete"))
		)

	import frappe.core.doctype.installed_applications.installed_applications as installed_applications

	if not hasattr(installed_applications, "has_non_admin_user"):
		installed_applications.has_non_admin_user = lambda: True
