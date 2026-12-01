"""Sales performance reports: per salesperson and consolidated.

One call returns every section of the Reports page for a period. All totals,
rates and averages are worked out here, so the page only displays them.
Amounts are in the CRM's base currency (FCRM Settings): a deal's amount is its
deal value, else its products' net total, else its expected value, times its
exchange rate.

Salespeople see only their own figures; Sales Managers and System Managers see
everyone and can pick one salesperson.
"""
from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import add_days, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

DEAL_AMOUNT = (
	"(case when ifnull(d.deal_value, 0) > 0 then d.deal_value"
	" when ifnull(d.net_total, 0) > 0 then d.net_total"
	" else ifnull(d.expected_deal_value, 0) end) * ifnull(nullif(d.exchange_rate, 0), 1)"
)
# when a lost deal was lost: the status log entry that moved it to its current status
LOST_ON = (
	"coalesce((select max(l.to_date) from `tabCRM Status Change Log` l"
	" where l.parent = d.name and l.parenttype = 'CRM Deal' and l.to = d.status), d.modified)"
)

METRICS = [
	"leads_new",
	"deals_new",
	"open_deals",
	"pipeline_value",
	"weighted_value",
	"forecast_value",
	"won_count",
	"won_value",
	"lost_count",
	"lost_value",
	"win_rate",
	"avg_days_to_close",
	"quotations",
	"quoted_value",
	"visits_done",
	"visits_planned",
	"calls",
	"tasks_done",
	"tasks_overdue",
	"support_open",
]


def _is_manager(user: str) -> bool:
	roles = frappe.get_roles(user)
	return user == "Administrator" or "Sales Manager" in roles or "System Manager" in roles


def _rows(sql: str, values: dict) -> dict:
	"""{user: value} for a query selecting `user` and `value`."""
	return {r[0]: r[1] for r in frappe.db.sql(sql, values) if r[0]}


@frappe.whitelist()
def get_sales_report(from_date: str | None = None, to_date: str | None = None, salesperson: str | None = None):
	user = frappe.session.user
	roles = frappe.get_roles(user)
	if not ({"Sales User", "Sales Manager", "System Manager"} & set(roles)) and user != "Administrator":
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	manager = _is_manager(user)
	if not manager:
		salesperson = user

	from_date = getdate(from_date or get_first_day(nowdate()))
	to_date = getdate(to_date or get_last_day(nowdate()))
	if to_date < from_date:
		frappe.throw(_("The end date is before the start date."))
	end = add_days(to_date, 1)  # datetimes are compared against the day after
	v = {"from": from_date, "end": end, "now": frappe.utils.now_datetime(), "sp": salesperson}

	won = tuple(frappe.get_all("CRM Deal Status", filters={"type": "Won"}, pluck="name")) or ("",)
	lost = tuple(frappe.get_all("CRM Deal Status", filters={"type": "Lost"}, pluck="name")) or ("",)
	v.update({"won": won, "lost": lost})
	only = " and {col} = %(sp)s" if salesperson else ""

	def q(sql, col):
		return _rows(sql + only.format(col=col) + " group by 1", v)

	m = {}
	m["leads_new"] = q(
		"select lead_owner, count(*) from `tabCRM Lead` where creation >= %(from)s and creation < %(end)s",
		"lead_owner",
	)
	m["deals_new"] = q(
		"select deal_owner, count(*) from `tabCRM Deal` where creation >= %(from)s and creation < %(end)s",
		"deal_owner",
	)
	open_where = "from `tabCRM Deal` d where d.status not in %(won)s and d.status not in %(lost)s"
	m["open_deals"] = q("select d.deal_owner, count(*) " + open_where, "d.deal_owner")
	m["pipeline_value"] = q(f"select d.deal_owner, sum({DEAL_AMOUNT}) " + open_where, "d.deal_owner")
	m["weighted_value"] = q(
		f"select d.deal_owner, sum({DEAL_AMOUNT} * ifnull(d.probability, 0) / 100) " + open_where, "d.deal_owner"
	)
	m["forecast_value"] = q(
		f"select d.deal_owner, sum({DEAL_AMOUNT}) "
		+ open_where
		+ " and d.expected_closure_date >= %(from)s and d.expected_closure_date < %(end)s",
		"d.deal_owner",
	)
	won_where = "from `tabCRM Deal` d where d.status in %(won)s and d.closed_date >= %(from)s and d.closed_date < %(end)s"
	m["won_count"] = q("select d.deal_owner, count(*) " + won_where, "d.deal_owner")
	m["won_value"] = q(f"select d.deal_owner, sum({DEAL_AMOUNT}) " + won_where, "d.deal_owner")
	days_to_close = q(
		"select d.deal_owner, sum(greatest(datediff(d.closed_date, d.creation), 0)) " + won_where, "d.deal_owner"
	)
	lost_where = f"from `tabCRM Deal` d where d.status in %(lost)s and {LOST_ON} >= %(from)s and {LOST_ON} < %(end)s"
	m["lost_count"] = q("select d.deal_owner, count(*) " + lost_where, "d.deal_owner")
	m["lost_value"] = q(f"select d.deal_owner, sum({DEAL_AMOUNT}) " + lost_where, "d.deal_owner")

	if frappe.db.exists("DocType", "Quotation") and frappe.get_meta("Quotation").has_field("crm_deal"):
		quote_where = (
			"from `tabQuotation` qt join `tabCRM Deal` d on d.name = qt.crm_deal"
			" where qt.docstatus != 2 and qt.creation >= %(from)s and qt.creation < %(end)s"
		)
		m["quotations"] = q("select d.deal_owner, count(*) " + quote_where, "d.deal_owner")
		m["quoted_value"] = q("select d.deal_owner, sum(qt.base_grand_total) " + quote_where, "d.deal_owner")

	visit_where = "from `tabCRM Visit` where start >= %(from)s and start < %(end)s"
	m["visits_done"] = q("select salesperson, count(*) " + visit_where + " and status = 'Done'", "salesperson")
	m["visits_planned"] = q("select salesperson, count(*) " + visit_where + " and status = 'Planned'", "salesperson")
	m["calls"] = q(
		"select coalesce(nullif(caller, ''), owner), count(*) from `tabCRM Call Log`"
		" where creation >= %(from)s and creation < %(end)s",
		"coalesce(nullif(caller, ''), owner)",
	)
	m["tasks_done"] = q(
		"select coalesce(nullif(assigned_to, ''), owner), count(*) from `tabCRM Task`"
		" where status = 'Done' and modified >= %(from)s and modified < %(end)s",
		"coalesce(nullif(assigned_to, ''), owner)",
	)
	m["tasks_overdue"] = q(
		"select coalesce(nullif(assigned_to, ''), owner), count(*) from `tabCRM Task`"
		" where status not in ('Done', 'Canceled') and due_date < %(now)s",
		"coalesce(nullif(assigned_to, ''), owner)",
	)
	m["support_open"] = q(
		"select d.deal_owner, count(*) " + open_where + " and d.support_needed = 1 and d.support_status != 'Resolved'",
		"d.deal_owner",
	)

	people = sorted({u for values in m.values() for u in values}, key=lambda u: u or "")
	if salesperson and salesperson not in people:
		people = [salesperson]

	rows = []
	for person in people:
		row = {"salesperson": person, "full_name": frappe.db.get_value("User", person, "full_name") or person}
		for key in METRICS:
			if key in ("win_rate", "avg_days_to_close"):
				continue
			row[key] = flt(m.get(key, {}).get(person, 0), 2)
		_rates(row, flt(days_to_close.get(person, 0)))
		rows.append(row)
	rows.sort(key=lambda r: (-r["won_value"], -r["pipeline_value"], r["full_name"]))

	totals = {"salesperson": None, "full_name": _("Total")}
	for key in METRICS:
		if key not in ("win_rate", "avg_days_to_close"):
			totals[key] = flt(sum(r[key] for r in rows), 2)
	_rates(totals, flt(sum(days_to_close.get(r["salesperson"], 0) for r in rows)))

	return {
		"from_date": str(from_date),
		"to_date": str(to_date),
		"days": date_diff(to_date, from_date) + 1,
		"currency": frappe.db.get_single_value("FCRM Settings", "currency"),
		"salesperson": salesperson,
		"is_manager": manager,
		"rows": rows,
		"totals": totals,
		"stages": _stages(v, salesperson),
		"lost_by_reason": _lost_by_reason(v, salesperson, lost_where),
		"lost_by_competitor": _lost_by_competitor(v, salesperson, lost_where),
		"salespeople": _salespeople() if manager else [],
	}


def _rates(row: dict, days_total: float):
	closed = row["won_count"] + row["lost_count"]
	row["win_rate"] = flt(row["won_count"] * 100 / closed, 1) if closed else None
	row["avg_days_to_close"] = flt(days_total / row["won_count"], 1) if row["won_count"] else None


def _stages(v, salesperson):
	"""Open pipeline by stage, in pipeline order (a snapshot, not the period)."""
	only = " and d.deal_owner = %(sp)s" if salesperson else ""
	data = frappe.db.sql(
		f"""select s.name, s.position, s.probability, count(d.name), coalesce(sum({DEAL_AMOUNT}), 0)
		from `tabCRM Deal Status` s
		left join `tabCRM Deal` d on d.status = s.name{only}
		where s.type not in ('Won', 'Lost')
		group by s.name, s.position, s.probability order by s.position""",
		v,
	)
	return [
		{"stage": r[0], "probability": flt(r[2]), "deals": cint(r[3]), "value": flt(r[4], 2)} for r in data
	]


def _lost_by_reason(v, salesperson, lost_where):
	only = " and d.deal_owner = %(sp)s" if salesperson else ""
	data = frappe.db.sql(
		f"select coalesce(nullif(d.lost_reason, ''), %(none)s), count(*), sum({DEAL_AMOUNT}) "
		+ lost_where
		+ only
		+ " group by 1 order by 2 desc, 3 desc",
		dict(v, none=_("Not given")),
	)
	return [{"reason": r[0], "deals": cint(r[1]), "value": flt(r[2], 2)} for r in data]


def _lost_by_competitor(v, salesperson, lost_where):
	"""Deals lost to each competitor: how many, our value, and their average winning price."""
	if not frappe.get_meta("CRM Deal").has_field("lost_to_competitor"):
		return []
	only = " and d.deal_owner = %(sp)s" if salesperson else ""
	data = frappe.db.sql(
		f"""select d.lost_to_competitor, count(*), sum({DEAL_AMOUNT}),
			avg(nullif(d.competitor_price, 0) * ifnull(nullif(d.exchange_rate, 0), 1))
		"""
		+ lost_where
		+ " and ifnull(d.lost_to_competitor, '') != ''"
		+ only
		+ " group by 1 order by 2 desc, 3 desc",
		v,
	)
	return [
		{
			"competitor": r[0],
			"deals": cint(r[1]),
			"our_value": flt(r[2], 2),
			"their_avg_price": flt(r[3], 2) if r[3] is not None else None,
		}
		for r in data
	]


def _salespeople():
	"""Everyone who owns a lead or deal, for the salesperson picker."""
	users = frappe.db.sql_list(
		"""select distinct x.u from (
			select lead_owner u from `tabCRM Lead` union select deal_owner from `tabCRM Deal`
			union select salesperson from `tabCRM Visit`) x
		where ifnull(x.u, '') != ''"""
	)
	return sorted(
		({"value": u, "label": frappe.db.get_value("User", u, "full_name") or u} for u in users),
		key=lambda r: r["label"],
	)
