# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The reading plans, and how far the signed-in person is in each. Nobody has a right to these records themselves:
everything that a person does with a plan goes through here."""

from datetime import date

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.rate_limiter import rate_limit
from frappe.utils import add_days, cstr, getdate, nowdate
from frappe.utils.html_utils import unescape_html

from bibleit.api.member import get_reminder
from bibleit.bibleit.doctype.bit_mark.bit_mark import write_time
from bibleit.plans import SHIPPED, get_ticks, is_plan_name
from bibleit.private import forget_form


@frappe.whitelist(allow_guest=True, methods=["GET"])  # nosemgrep: guest-whitelisted-method
@rate_limit(limit=1200, seconds=60)
def get_offered() -> list[dict]:
	"""The plans that everyone sees, with the number of readings: first the newest ones of this site, then ours."""
	plans = read_plans({"offered": 1, "removed": 0})
	plans.sort(key=lambda plan: SHIPPED.index(plan["name"]) if plan["name"] in SHIPPED else -1)
	return [
		{**{key: plan[key] for key in ("name", "title", "about", "pace")}, "count": len(plan["readings"])}
		for plan in plans
	]


@frappe.whitelist(allow_guest=True, methods=["GET"])  # nosemgrep: guest-whitelisted-method
@rate_limit(limit=1200, seconds=60)
def get_plan(name: str) -> dict:
	"""Any plan, for whoever has its address. One that its maker took off is still here for those who follow it."""
	plans = read_plans({"name": name})
	if not plans:
		throw_gone()
	return plans[0]


@frappe.whitelist(methods=["GET"])
def get_mine() -> dict:
	"""Everything about plans that a phone keeps of this person, and the version of each plan that they follow."""
	user = frappe.session.user
	fields = ["plan", "done", "last_read_on", "removed", "modified"]
	rows = frappe.get_all("Bit Plan Progress", {"owner": user}, fields, order_by="creation")

	# Ours belong to Administrator, who did not make them.
	plans = read_plans({"owner": user, "name": ["not in", SHIPPED]})
	followed = {row.plan for row in rows if not row.removed} - {plan["name"] for plan in plans}
	versions = frappe.get_all("Bit Plan", {"name": ["in", list(followed)]}, ["name", "modified"])
	return {
		"progress": [write_progress(row) for row in rows],
		"plans": plans,
		"followed": {plan.name: write_time(plan.modified) for plan in versions},
		"reminder": get_reminder(),
	}


@frappe.whitelist(methods=["POST"])
def save_progress(
	plan: str, done: str = "", undone: str = "", on: date | None = None, removed: bool | None = None
) -> dict:
	"""Add the ticks of *done* and take those of *undone* away. A second try changes nothing, and two phones add up.
	*on* is the day of the reading, and *removed* says whether the person stopped the plan. The last three work also
	when the plan is gone from the site."""
	forget_form()
	if not is_plan_name(plan):
		throw_gone()

	row = lock_progress(plan)
	if done:
		check_ticks(plan, done)

	ticks = {*cstr(row.done).split(), *done.split()} - {*undone.split()}
	values = {
		"done": " ".join(sorted(ticks, key=lambda tick: [int(number) for number in tick.split(".")])),
		"last_read_on": get_last_day(row.last_read_on, on),
		"removed": row.removed if removed is None else int(removed),
	}
	if row.is_new() or any((row.get(key) or "") != (value or "") for key, value in values.items()):
		row.update(values).save(ignore_permissions=True)

	return write_progress(row)


@frappe.whitelist(methods=["POST"])
def save_plan(
	name: str, title: str, about: str, pace: str, readings: str | list[str], removed: bool = False
) -> dict:
	"""Make a plan, or change an own one. Whether everyone sees it is for the site manager alone."""
	is_here = frappe.db.exists("Bit Plan", name)
	plan = (
		frappe.get_doc("Bit Plan", name, for_update=True)
		if is_here
		else frappe.new_doc("Bit Plan", name=name)
	)
	if name in SHIPPED or (is_here and plan.owner != frappe.session.user):
		frappe.throw(_("Only the person who made a plan can change it."), frappe.PermissionError)

	lines = "\n".join(frappe.parse_json(readings))
	plan.update({"title": title, "about": about, "pace": pace, "readings": lines, "removed": int(removed)})
	plan.save(ignore_permissions=True)
	return read_plans({"name": plan.name})[0]


def read_plans(filters: dict) -> list[dict]:
	"""Plans as the app knows them, the newest first. They never say who made one."""
	fields = ["name", "title", "about", "pace", "readings", "removed", "modified"]
	return [
		{
			**plan,
			# Frappe writes "&lt;" for a sign in the words of a person. The app shows them as plain text.
			"title": unescape_html(plan.title),
			"about": unescape_html(cstr(plan.about)),
			"readings": plan.readings.split("\n"),
			"removed": bool(plan.removed),
			"modified": write_time(plan.modified),
		}
		for plan in frappe.get_all("Bit Plan", filters, fields, order_by="creation desc")
	]


def lock_progress(plan: str) -> Document:
	"""The own row for a plan, or a new one.

	The first lock lets one request of a person in at a time, so two phones that start a plan at once make one row. The
	locks on the row make each read see its newest state, also when this request had read something before it waited."""
	user = frappe.session.user
	frappe.db.get_value("User", user, "name", for_update=True)
	name = frappe.db.get_value("Bit Plan Progress", {"owner": user, "plan": plan}, "name", for_update=True)
	if name:
		return frappe.get_doc("Bit Plan Progress", name, for_update=True)
	return frappe.new_doc("Bit Plan Progress", plan=plan)


def check_ticks(plan: str, done: str) -> None:
	readings = frappe.db.get_value("Bit Plan", plan, "readings")
	if not readings:
		throw_gone()

	ticks = {tick for step in get_ticks(readings.split("\n")) for tick in step}
	if not ticks.issuperset(done.split()):
		frappe.throw(_("This plan has no such reading."))


def get_last_day(known: date | None, on: date | None) -> date | None:
	"""The day never goes back. A phone can be a day ahead of the site, and one with a wrong clock counts as that."""
	if not on:
		return known
	on = min(on, getdate(add_days(nowdate(), 1)))
	return max(known, on) if known else on


def write_progress(row) -> dict:
	return {
		"plan": row.plan,
		"done": cstr(row.done),
		"last_read_on": cstr(row.last_read_on),
		"removed": bool(row.removed),
		"modified": write_time(row.modified),
	}


def throw_gone() -> None:
	frappe.throw(_("This plan is no longer here."), frappe.DoesNotExistError)
