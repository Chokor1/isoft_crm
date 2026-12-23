from __future__ import annotations

# Frappe 13 port: v13 turns every public name in this file into a hook and pickles
# the result, and a module cannot be pickled. Underscore names are skipped.
import frappe as _frappe

app_name = "isoft_crm"
app_title = "ISOFT CRM"
app_publisher = "Frappe Technologies Pvt. Ltd."
app_description = "Kick-ass Open Source CRM"
app_email = "shariq@frappe.io"
app_license = "AGPLv3"
app_icon_url = "/assets/isoft_crm/images/logo.svg"
app_icon_title = "CRM"
app_icon_route = "/crm"

# Apps
# ------------------

# required_apps = []
add_to_apps_screen = [
	{
		"name": "isoft_crm",
		"logo": "/assets/isoft_crm/images/logo.svg",
		"title": "CRM",
		"route": "/crm",
		"has_permission": "isoft_crm.api.check_app_permission",
	}
]

get_site_info = "isoft_crm.activation.get_site_info"

export_python_type_annotations = True
require_type_annotated_api_methods = True

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/isoft_crm/css/crm.css"
# app_include_js = "/assets/isoft_crm/js/crm.js"

# include js, css files in header of web template
# web_include_css = "/assets/isoft_crm/css/crm.css"
# web_include_js = "/assets/isoft_crm/js/crm.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "isoft_crm/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
doctype_js = {
	"Quotation": "public/js/erpnext_quotation_prefill.js",
	"Sales Order": "public/js/erpnext_sales_order_customer.js",
	"CRM Lead": "public/js/domain_enrichment.js",
	"CRM Organization": "public/js/domain_enrichment.js",
	"CRM Deal": "public/js/domain_enrichment.js",
}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# "Role": "home_page"
# }

website_route_rules = [
	{"from_route": "/crm/<path:app_path>", "to_route": "crm"},
	{"from_route": "/crm-form/<route>", "to_route": "crm_form"},
]

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# "methods": "isoft_crm.utils.jinja_methods",
# "filters": "isoft_crm.utils.jinja_filters"
# }

# Setup wizard
# setup_wizard_requires = "assets/crm/js/setup_wizard.js"
# setup_wizard_stages = "crm.setup.setup_wizard.setup_wizard.get_setup_stages"
# setup_wizard_test = "crm.setup.setup_wizard.test_setup_wizard.run_setup_wizard_test"

# Installation
# ------------

# Frappe 13 port: request adapter + stand-ins for core endpoints missing in v13
before_request = [
	"isoft_crm.frappe13_api.before_request",
	# users whose module access is the CRM alone land on /crm instead of the desk
	"isoft_crm.crm_only.before_request",
]

from isoft_crm.frappe13_api import METHOD_OVERRIDES as _FRAPPE13_METHOD_OVERRIDES

override_whitelisted_methods = dict(_FRAPPE13_METHOD_OVERRIDES)

before_install = "isoft_crm.install.before_install"
after_install = [
	"isoft_crm.install.after_install",
	"frappe.search.sqlite_search.build_index_in_background",
]

# Uninstallation
# ------------

before_uninstall = "isoft_crm.uninstall.before_uninstall"
# after_uninstall = "isoft_crm.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "isoft_crm.utils.before_app_install"
# after_app_install = "isoft_crm.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "isoft_crm.utils.before_app_uninstall"
# after_app_uninstall = "isoft_crm.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "crm.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

permission_query_conditions = {
	"CRM Lead": "isoft_crm.permissions.org_hierarchy.get_lead_permission_query_conditions",
	"CRM Deal": "isoft_crm.permissions.org_hierarchy.get_deal_permission_query_conditions",
	"CRM Notification": "isoft_crm.fcrm.doctype.crm_notification.crm_notification.get_permission_query_conditions",
	"CRM Enrichment Run": "isoft_crm.domain_enrichment.doctype.crm_enrichment_run.crm_enrichment_run.get_permission_query_conditions",
}

has_permission = {
	"CRM Lead": "isoft_crm.permissions.org_hierarchy.has_lead_permission",
	"CRM Deal": "isoft_crm.permissions.org_hierarchy.has_deal_permission",
	"CRM Notification": "isoft_crm.fcrm.doctype.crm_notification.crm_notification.has_permission",
	"CRM Enrichment Run": "isoft_crm.domain_enrichment.doctype.crm_enrichment_run.crm_enrichment_run.has_permission",
}

# Automation Engine
# ---------------
# CRM relationships, actions and events available to Automation Flows

automation_relationships = ["isoft_crm.automation.relationships.CRMRelationshipProvider"]

automation_actions = [
	"isoft_crm.automation.actions.AdjustLeadScore",
	"isoft_crm.automation.actions.SetLeadTemperature",
	"isoft_crm.automation.actions.ConvertLeadToDeal",
	"isoft_crm.automation.actions.SendEmailToRecord",
	"isoft_crm.automation.actions.SendCRMNotification",
]

# Correlation options are the keys `isoft_crm.automation.events` actually emits, offered to the
# builder so waiting on an event never means hand-writing a Jinja expression.
MESSAGE_CORRELATIONS = [
	{"label": "This email thread", "value": "{{ doc.message_id or doc.name }}"},
	{
		"label": "This lead or deal",
		"value": "{{ doc.reference_doctype }}:{{ doc.reference_name }}",
	},
]
RECORD_CORRELATION = [{"label": "This record", "value": "{{ doc.name }}"}]

# `subject` names the record an event is about, so a flow triggers on that record rather than
# on whatever document the emitter held. Either a fixed doctype with the payload key holding
# its name, or the payload keys for a reference that may be a Lead or a Deal.
REFERENCE_SUBJECT = {
	"doctype_key": "reference_doctype",
	"name_key": "reference_name",
	"doctypes": ["CRM Lead", "CRM Deal"],
}
LEAD_SUBJECT = {"doctype": "CRM Lead", "name_key": "lead"}
DEAL_SUBJECT = {"doctype": "CRM Deal", "name_key": "deal"}

automation_events = [
	{
		"crm.prospect_message_sent": {
			"label": "We emailed the prospect",
			"subject": REFERENCE_SUBJECT,
			"correlation_options": MESSAGE_CORRELATIONS,
		},
		"crm.prospect_message_received": {
			"label": "The prospect replied",
			"subject": REFERENCE_SUBJECT,
			"correlation_options": MESSAGE_CORRELATIONS,
		},
		"crm.lead_qualified": {"label": "Lead was qualified", "subject": LEAD_SUBJECT},
		"crm.lead_converted": {
			"label": "Lead became a deal",
			"subject": LEAD_SUBJECT,
			"correlation_options": RECORD_CORRELATION,
		},
		"crm.deal_stage_changed": {
			"label": "Deal changed stage",
			"subject": DEAL_SUBJECT,
			"correlation_options": RECORD_CORRELATION,
		},
		"crm.deal_won": {
			"label": "Deal was won",
			"subject": DEAL_SUBJECT,
			"correlation_options": RECORD_CORRELATION,
		},
		"crm.deal_lost": {
			"label": "Deal was lost",
			"subject": DEAL_SUBJECT,
			"correlation_options": RECORD_CORRELATION,
		},
		"crm.task_overdue": {
			"label": "Task went overdue",
			"subject": REFERENCE_SUBJECT,
			"correlation_options": RECORD_CORRELATION,
		},
	}
]

# DocType Class
# ---------------
# Override standard doctype classes

override_doctype_class = {
	"Contact": "isoft_crm.overrides.contact.CustomContact",
	"Email Template": "isoft_crm.overrides.email_template.CustomEmailTemplate",
}

# Mixins stack with other apps' overrides, e.g. Helpdesk's Assignment Rule
extend_doctype_class = {
	"Data Import": ["isoft_crm.overrides.data_import.DataImportListView"],
	"Assignment Rule": ["isoft_crm.overrides.assignment_rule.CRMAssignmentRule"],
}

# Frappe v15 has no extend_doctype_class
if int(_frappe.__version__.split(".")[0]) < 16:
	override_doctype_class["Data Import"] = "isoft_crm.overrides.data_import.DataImportV15"
	override_doctype_class["Assignment Rule"] = "isoft_crm.overrides.assignment_rule.CRMAssignmentRuleV15"

# Document Events
# ---------------
# Hook on document methods and events

doc_events = {
	"Contact": {
		"validate": ["isoft_crm.api.contact.validate"],
	},
	"Notification Log": {
		"before_insert": ["isoft_crm.extends.notification_log.before_insert"],
	},
	"ToDo": {
		"validate": ["isoft_crm.api.todo.validate"],
		"after_insert": ["isoft_crm.api.todo.after_insert"],
		"on_update": ["isoft_crm.api.todo.on_update"],
	},
	"Communication": {
		"after_insert": [
			"isoft_crm.utils.on_communication_insert",
			"isoft_crm.automation.events.on_communication",
		],
		"on_update": ["isoft_crm.utils.on_communication_update"],
		"on_change": ["isoft_crm.api.email.stamp_send_time"],
	},
	"Comment": {
		"after_insert": ["isoft_crm.utils.on_comment_insert"],
		"on_update": ["isoft_crm.api.comment.on_update"],
	},
	"WhatsApp Message": {
		"validate": ["isoft_crm.api.whatsapp.validate"],
		"on_update": [
			"isoft_crm.api.whatsapp.on_update",
			"isoft_crm.automation.events.on_whatsapp_message",
		],
	},
	"CRM Deal": {
		"on_update": [
			"isoft_crm.fcrm.doctype.erpnext_crm_settings.erpnext_crm_settings.create_customer_in_erpnext",
			"isoft_crm.automation.events.on_deal_update",
		],
	},
	"CRM Lead": {
		"on_update": ["isoft_crm.automation.events.on_lead_update"],
	},
	# Every ERPNext Customer is a CRM Organization (isoft_crm/integrations/erpnext/customer_sync.py)
	"Customer": {
		"on_update": ["isoft_crm.integrations.erpnext.customer_sync.on_customer_update"],
		"after_rename": ["isoft_crm.integrations.erpnext.customer_sync.after_customer_rename"],
		"on_trash": ["isoft_crm.integrations.erpnext.customer_sync.on_customer_trash"],
	},
	"Sales Order": {
		"before_validate": [
			"isoft_crm.fcrm.doctype.erpnext_crm_settings.erpnext_crm_settings.create_customer_on_sales_order"
		],
	},
	"Quotation": {
		"after_insert": [
			"isoft_crm.fcrm.doctype.erpnext_crm_settings.erpnext_crm_settings.notify_deal_quotation_change",
			"isoft_crm.pipeline.on_quotation_event",
		],
		"on_update": [
			"isoft_crm.fcrm.doctype.erpnext_crm_settings.erpnext_crm_settings.notify_deal_quotation_change",
			"isoft_crm.pipeline.on_quotation_event",
		],
		"on_submit": [
			"isoft_crm.fcrm.doctype.erpnext_crm_settings.erpnext_crm_settings.notify_deal_quotation_change",
			"isoft_crm.pipeline.on_quotation_event",
		],
		"on_cancel": [
			"isoft_crm.fcrm.doctype.erpnext_crm_settings.erpnext_crm_settings.notify_deal_quotation_change",
			"isoft_crm.pipeline.on_quotation_event",
		],
		"on_update_after_submit": ["isoft_crm.pipeline.on_quotation_event"],
		"on_trash": [
			"isoft_crm.fcrm.doctype.erpnext_crm_settings.erpnext_crm_settings.notify_deal_quotation_change",
			"isoft_crm.pipeline.on_quotation_event",
		],
	},
	"Item": {
		"after_insert": ["isoft_crm.integrations.erpnext.item.after_insert"],
		"on_update": ["isoft_crm.integrations.erpnext.item.on_update"],
		"before_rename": ["isoft_crm.integrations.erpnext.item.before_rename"],
		"after_rename": ["isoft_crm.integrations.erpnext.item.after_rename"],
		"on_trash": ["isoft_crm.integrations.erpnext.item.on_trash"],
	},
	"User Permission": {
		"before_validate": ["isoft_crm.integrations.erpnext.user_permission.before_validate"],
		"after_insert": ["isoft_crm.integrations.erpnext.user_permission.after_insert"],
		"on_update": ["isoft_crm.integrations.erpnext.user_permission.on_update"],
		"on_trash": ["isoft_crm.integrations.erpnext.user_permission.on_trash"],
	},
	"DocShare": {
		"before_validate": ["isoft_crm.integrations.erpnext.doc_share.before_validate"],
		"after_insert": ["isoft_crm.integrations.erpnext.doc_share.after_insert"],
		"on_update": ["isoft_crm.integrations.erpnext.doc_share.on_update"],
		"on_trash": ["isoft_crm.integrations.erpnext.doc_share.on_trash"],
	},
	"User": {
		"before_validate": ["isoft_crm.api.live_demo.validate_user"],
		"validate": ["isoft_crm.api.availability.validate_user"],
		"on_update": ["isoft_crm.api.availability.on_user_update"],
		"validate_reset_password": ["isoft_crm.api.live_demo.validate_reset_password"],
	},
}

# Scheduled Tasks
# ---------------

scheduler_events = {
	"hourly": ["isoft_crm.automation.events.emit_overdue_tasks"],
	"daily": [
		"isoft_crm.pipeline.refresh_open_deals",
		"isoft_crm.fcrm.doctype.crm_invitation.crm_invitation.expire_invitations",
		"isoft_crm.fcrm.doctype.crm_view_settings.crm_view_settings.clear_old_versions",
		"isoft_crm.telemetry.capture_feature_state",
	],
	"daily_long": ["isoft_crm.lead_syncing.background_sync.sync_leads_from_sources_daily"],
	"hourly_long": ["isoft_crm.lead_syncing.background_sync.sync_leads_from_sources_hourly"],
	"monthly_long": ["isoft_crm.lead_syncing.background_sync.sync_leads_from_sources_monthly"],
	"cron": {
		# follow-up reminders (isoft_crm/followups.py)
		"*/15 * * * *": [
			"isoft_crm.lead_syncing.background_sync.sync_leads_from_sources_15_minutes",
			"isoft_crm.followups.send_reminders",
		],
		"0 7 * * *": ["isoft_crm.followups.send_daily_digest"],
		"*/5 * * * *": ["isoft_crm.lead_syncing.background_sync.sync_leads_from_sources_5_minutes"],
		"*/10 * * * *": ["isoft_crm.lead_syncing.background_sync.sync_leads_from_sources_10_minutes"],
	},
}

# Testing
# -------

before_tests = "isoft_crm.tests.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# "frappe.desk.doctype.event.event.get_events": "crm.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# "Task": "crm.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

ignore_links_on_delete = ["Failed Lead Sync Log"]

# Request Events
# ----------------
# before_request = ["isoft_crm.utils.before_request"]
# after_request = ["isoft_crm.utils.after_request"]

# Job Events
# ----------
# before_job = ["isoft_crm.utils.before_job"]
# after_job = ["isoft_crm.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# {
# "doctype": "{doctype_1}",
# "filter_by": "{filter_by}",
# "redact_fields": ["{field_1}", "{field_2}"],
# "partial": 1,
# },
# {
# "doctype": "{doctype_2}",
# "filter_by": "{filter_by}",
# "partial": 1,
# },
# {
# "doctype": "{doctype_3}",
# "strict": False,
# },
# {
# "doctype": "{doctype_4}"
# }
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# "crm.auth.validate"
# ]

on_session_creation = ["isoft_crm.api.onboarding.complete_setup_for_fc_site"]

after_migrate = [
	"isoft_crm.fcrm.doctype.fcrm_settings.fcrm_settings.after_migrate",
	"isoft_crm.api.whatsapp.add_roles",
	"isoft_crm.install.add_default_scripts",
	"isoft_crm.install.add_web_form_custom_fields",
	"isoft_crm.install.add_frappe13_custom_fields",
	"isoft_crm.domain_enrichment.install.seed_default_rules_and_mappings",
]

sqlite_search = ["isoft_crm.search_sqlite.CRMSearch"]

standard_dropdown_items = [
	{
		"name1": "app_selector",
		"label": "Apps",
		"type": "Route",
		"route": "#",
		"is_standard": 1,
	},
	{
		"name1": "settings",
		"label": "Settings",
		"type": "Route",
		"icon": "settings",
		"route": "#",
		"is_standard": 1,
	},
	{
		"name1": "login_to_fc",
		"label": "Login to Frappe Cloud",
		"type": "Route",
		"route": "#",
		"is_standard": 1,
	},
	{
		"name1": "about",
		"label": "About",
		"type": "Route",
		"icon": "info",
		"route": "#",
		"is_standard": 1,
	},
	{
		"name1": "separator",
		"label": "",
		"type": "Separator",
		"is_standard": 1,
	},
	{
		"name1": "logout",
		"label": "Log out",
		"type": "Route",
		"icon": "log-out",
		"route": "#",
		"is_standard": 1,
	},
]
