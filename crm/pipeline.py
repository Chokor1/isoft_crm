"""Deal pipeline rules added for ISOFT: stage moves, RFQs and quotations.

* A deal only ever moves forward on its own, and never out of Won or Lost:
  logging an RFQ moves it to "RFQ Received", submitting a quotation to
  "Proposal/Quotation", when those stages exist and are later than where it is.
* The deal carries a summary of its ERPNext quotations (latest, status, amount,
  count), kept up to date from the Quotation's own events. Quotation status
  changes ERPNext writes directly (Ordered, Lost, Expired) are picked up when
  the deal's Quotations tab is opened and by a daily refresh.
Nothing here may stop a Quotation from being saved in the ERP.
"""
from __future__ import annotations

import frappe

RFQ_STAGE = "RFQ Received"
QUOTATION_STAGE = "Proposal/Quotation"
SUMMARY_FIELDS = ("latest_quotation", "quotation_status", "quoted_amount", "quotation_currency", "quotation_count")


def _stage(name: str):
	return frappe.db.get_value("CRM Deal Status", name, ["name", "type", "position"], as_dict=True)


def advance_stage(doc, stage_name: str) -> bool:
	"""Move the deal to `stage_name` if that is a step forward. Returns True if moved."""
	target = _stage(stage_name)
	current = _stage(doc.status) if doc.status else None
	if not target or not current:
		return False
	if current.type in ("Won", "Lost") or (target.position or 0) <= (current.position or 0):
		return False
	doc.status = target.name
	return True


def on_deal_validate(doc):
	"""Called from CRMDeal.validate, before the status change is logged."""
	if doc.rfq_date and (doc.is_new() or doc.has_value_changed("rfq_date")):
		advance_stage(doc, RFQ_STAGE)
	if not doc.is_new() and doc.has_value_changed("quote_due_date"):
		doc.quote_due_reminder_sent = 0


# ---------------------------------------------------------------------------
# quotation summary
# ---------------------------------------------------------------------------


def quotation_summary(deal: str, exclude: str | None = None) -> dict:
	filters = {"crm_deal": deal, "docstatus": ["!=", 2]}
	if exclude:
		filters["name"] = ["!=", exclude]
	rows = frappe.get_all(
		"Quotation",
		filters=filters,
		fields=["name", "status", "grand_total", "currency", "docstatus"],
		order_by="transaction_date desc, creation desc",
	)
	if not rows:
		return {
			"latest_quotation": None,
			"quotation_status": None,
			"quoted_amount": 0,
			"quotation_currency": None,
			"quotation_count": 0,
		}
	latest = rows[0]
	return {
		"latest_quotation": latest.name,
		"quotation_status": latest.status,
		"quoted_amount": latest.grand_total,
		"quotation_currency": latest.currency,
		"quotation_count": len(rows),
	}


def refresh_deal_quotations(deal: str, exclude: str | None = None):
	if not deal or not frappe.db.exists("CRM Deal", deal):
		return
	summary = quotation_summary(deal, exclude)
	current = frappe.db.get_value("CRM Deal", deal, list(SUMMARY_FIELDS), as_dict=True)
	changes = {k: v for k, v in summary.items() if (current.get(k) or None) != (v or None)}
	if changes:
		frappe.db.set_value("CRM Deal", deal, changes, update_modified=False)


def on_quotation_event(doc, method=None):
	"""Quotation doc_events: keep the deal's summary current; a submitted
	quotation moves the deal to the quotation stage."""
	deal = doc.get("crm_deal")
	if not deal or not frappe.get_meta("CRM Deal").has_field("quotation_count"):
		return
	try:
		refresh_deal_quotations(deal, exclude=doc.name if method == "on_trash" else None)
		if method == "on_submit":
			deal_doc = frappe.get_doc("CRM Deal", deal)
			if advance_stage(deal_doc, QUOTATION_STAGE):
				deal_doc.flags.ignore_permissions = True
				deal_doc.save()
	except Exception:
		frappe.log_error(frappe.get_traceback(), f"CRM: could not update deal {deal} from quotation {doc.name}")


def refresh_open_deals():
	"""Daily: pick up quotation statuses ERPNext changed without saving (Ordered, Lost, Expired)."""
	if not frappe.db.exists("DocType", "Quotation"):
		return
	open_statuses = frappe.get_all("CRM Deal Status", filters={"type": ["not in", ["Won", "Lost"]]}, pluck="name")
	for deal in frappe.get_all(
		"CRM Deal",
		filters={"latest_quotation": ["is", "set"], "status": ["in", open_statuses]},
		pluck="name",
	):
		refresh_deal_quotations(deal)
	frappe.db.commit()


# ---------------------------------------------------------------------------
# competitors on lost deals
# ---------------------------------------------------------------------------

COMPETITOR_REASONS = ("Competition", "Pricing")


def validate_lost_to_competitor(doc):
	"""Lost on Competition or Pricing: say to whom, and on Pricing at what price.
	The winning offer is also kept in the deal's competitor offers."""
	from frappe import _

	if not doc.status or frappe.get_cached_value("CRM Deal Status", doc.status, "type") != "Lost":
		return
	if doc.lost_reason not in COMPETITOR_REASONS:
		return
	if not doc.lost_to_competitor:
		frappe.throw(_("Choose the competitor the deal was lost to."), frappe.ValidationError)
	if doc.lost_reason == "Pricing" and not doc.competitor_price:
		frappe.throw(_("Enter the competitor's winning price."), frappe.ValidationError)
	row = next((r for r in doc.get("competitors") or [] if r.competitor == doc.lost_to_competitor), None)
	if not row:
		row = doc.append("competitors", {"competitor": doc.lost_to_competitor})
	if doc.competitor_price:
		row.price = doc.competitor_price
		row.currency = doc.currency
