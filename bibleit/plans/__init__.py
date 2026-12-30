# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The reading plans: the ones that come with the app, one file each, and what a person reads next.

A plan has steps, days or weeks, with one or more passages in each. A tick names a passage in it by both numbers:
`3.2` is the second passage of step 3.
"""

import json
import re
from datetime import date
from pathlib import Path

import frappe
from frappe.utils import add_days, getdate, nowdate

# In the order in which a person sees them.
SHIPPED = (
	"few-verses",
	"john-21",
	"gospels-30",
	"psalms-30",
	"new-testament-90",
	"bible-365",
	"chronological",
	"mcheyne",
)
UUID = re.compile(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}")


def is_plan_name(name: str) -> bool:
	"""A plan of ours, or one that a person made: their phone gives it a UUID."""
	return name in SHIPPED or bool(UUID.fullmatch(name))


def insert_shipped_plans() -> None:
	"""after_install and after_migrate. A plan that is there stays as the site manager left it."""
	for name in SHIPPED:
		if not frappe.db.exists("Bit Plan", name):
			plan = json.loads(Path(__file__).with_name(f"{name}.json").read_text(encoding="utf-8"))
			plan["readings"] = "\n".join(plan["readings"])
			frappe.new_doc("Bit Plan", **plan, offered=1).insert(ignore_permissions=True, set_name=name)


def get_ticks(readings: list[str]) -> list[list[str]]:
	"""The tick of each passage, for each step."""
	return [
		[f"{step}.{number}" for number, _passage in enumerate(passages.split(), 1)]
		for step, passages in enumerate(readings, 1)
	]


def get_next_reading(readings: list[str], done: str) -> dict | None:
	"""The last step that a person has begun, with its open passages. When none is open, the step after it.

	`frontend/src/data/readings.ts` has the twin, and `tests/cases/plans.json` holds both to the same answers."""
	steps, read = get_ticks(readings), set(done.split())
	begun = [place for place, ticks in enumerate(steps) if read.intersection(ticks)]
	last = begun[-1] if begun else 0

	for place in range(last, min(last + 2, len(readings))):
		passages = zip(steps[place], readings[place].split(), strict=True)
		if unread := [passage for tick, passage in passages if tick not in read]:
			return {"step": place + 1, "open": unread}

	return None


def get_last_day(known: date | None, on: date | None) -> date | None:
	"""The day never goes back. A phone can be a day ahead of the site, and one with a wrong clock counts as that."""
	if not on:
		return known
	on = min(on, getdate(add_days(nowdate(), 1)))
	return max(known, on) if known else on
