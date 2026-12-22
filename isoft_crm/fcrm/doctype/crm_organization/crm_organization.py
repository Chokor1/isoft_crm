# Copyright (c) 2023, Frappe Technologies Pvt. Ltd. and contributors
# For license information, please see license.txt

from __future__ import annotations

import frappe
from frappe import _
from frappe.model.document import Document

from isoft_crm.api.exchange_rate import get_exchange_rate


class CRMOrganization(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		account_owner: DF.Link | None
		address: DF.Link | None
		annual_revenue: DF.Currency
		currency: DF.Link | None
		disabled: DF.Check
		exchange_rate: DF.Float
		industry: DF.Link | None
		no_of_employees: DF.Literal["1-10", "11-50", "51-200", "201-500", "501-1000", "1000+"]
		organization_logo: DF.AttachImage | None
		organization_name: DF.Data | None
		tax_id: DF.Data | None
		territory: DF.Link | None
		website: DF.Data | None
	# end: auto-generated types

	def validate(self):
		from isoft_crm.integrations.erpnext.customer_sync import guard_customer_fields

		guard_customer_fields(self)
		self.update_exchange_rate()

	def before_rename(self, old, new, merge=False):
		if self.get("customer") and not frappe.flags.get("crm_customer_sync"):
			frappe.throw(_("This organization is a customer. Rename the Customer in ERPNext instead."))

	def after_rename(self, old, new, merge=False):
		# These hold the organization's name as plain text, so a rename does not reach them
		frappe.db.sql("update `tabContact` set company_name = %s where company_name = %s", (new, old))
		frappe.db.sql("update `tabCRM Lead` set organization = %s where organization = %s", (new, old))

	def on_trash(self):
		if (
			self.get("customer")
			and not frappe.flags.get("crm_customer_sync")
			and frappe.db.exists("Customer", self.customer)
		):
			frappe.throw(_("This organization is a customer. Delete the Customer in ERPNext instead."))

	def after_insert(self):
		# Auto-enrich a new Organization from its website (best-effort, background job).
		from isoft_crm.domain_enrichment.tasks import auto_enrich_on_create

		auto_enrich_on_create(self)

	def update_exchange_rate(self):
		if self.has_value_changed("currency") or not self.exchange_rate:
			system_currency = frappe.db.get_single_value("FCRM Settings", "currency") or "USD"
			exchange_rate = 1
			if self.currency and self.currency != system_currency:
				exchange_rate = get_exchange_rate(self.currency, system_currency)

			self.db_set("exchange_rate", exchange_rate)

	@staticmethod
	def default_list_data():
		columns = [
			{
				"label": "Organization",
				"type": "Data",
				"key": "organization_name",
				"width": "16rem",
			},
			{
				"label": "NIF",
				"type": "Data",
				"key": "tax_id",
				"width": "9rem",
			},
			{
				"label": "Account Owner",
				"type": "Link",
				"key": "account_owner",
				"options": "User",
				"width": "12rem",
			},
			{
				"label": "Website",
				"type": "Data",
				"key": "website",
				"width": "12rem",
			},
			{
				"label": "Industry",
				"type": "Link",
				"key": "industry",
				"options": "CRM Industry",
				"width": "12rem",
			},
			{
				"label": "Last Modified",
				"type": "Datetime",
				"key": "modified",
				"width": "8rem",
			},
		]
		rows = [
			"name",
			"organization_name",
			"organization_logo",
			"tax_id",
			"account_owner",
			"customer",
			"disabled",
			"website",
			"industry",
			"currency",
			"annual_revenue",
			"modified",
		]
		return {"columns": columns, "rows": rows}
