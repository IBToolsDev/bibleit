# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The verses that the signed-in person learns. The phone knows when a verse comes back
(`frontend/src/data/review.ts`), and this keeps it for their other devices."""

from datetime import date

import frappe
from frappe.utils import add_days, cstr, date_diff, getdate, nowdate

from bibleit.bibleit.doctype.bit_mark.bit_mark import write_time
from bibleit.private import forget_form, lock_own

FIELDS = ["passage", "bible", "step", "due_on", "last_said_on", "removed", "modified"]


@frappe.whitelist(methods=["GET"])
def get_mine() -> list[dict]:
	"""Also the verses that the person took away, so that each phone hears of it."""
	verses = {"owner": frappe.session.user}
	return [
		write_verse(row) for row in frappe.get_all("Bit Memory Verse", verses, FIELDS, order_by="creation")
	]


@frappe.whitelist(methods=["POST"])
def save_verse(
	passage: str,
	bible: str,
	step: int | None = None,
	due_on: date | None = None,
	last_said_on: date | None = None,
	removed: bool | None = None,
	instead_of: date | None = None,
) -> dict:
	"""Learn a verse, or keep an answer. A second try changes nothing. An answer that is older than the one from
	another phone does not count, and only *removed* takes a verse away or brings it back. *instead_of* is the day of
	an answer that the person took back."""
	forget_form()
	verse = lock_own("Bit Memory Verse", passage=passage, bible=bible)
	values = {}

	# A phone can be a day ahead of the site. One with a wrong clock counts as that.
	tomorrow = getdate(add_days(nowdate(), 1))
	too_far = max(0, date_diff(last_said_on or due_on, tomorrow)) if due_on else 0
	if too_far:
		due_on = getdate(add_days(due_on, -too_far))
		last_said_on = last_said_on and tomorrow
	is_undone = bool(instead_of) and verse.last_said_on == min(instead_of, tomorrow)

	if step is not None and (is_undone or counts(verse, due_on, last_said_on)):
		said = last_said_on if last_said_on or is_undone else verse.last_said_on
		values = {"step": step, "due_on": due_on, "last_said_on": said}
	if removed is not None:
		values["removed"] = int(removed)

	if verse.is_new() or any(verse.get(key) != value for key, value in values.items()):
		verse.update(values).save(ignore_permissions=True)
	return write_verse(verse)


def counts(verse, due_on: date | None, said: date | None) -> bool:
	"""Whether this step takes the place of the one that is there. To begin once more with a verse that the person
	learns changes nothing, and of two answers on one day the one that comes back first counts."""
	if not said:
		return verse.is_new() or bool(verse.removed)
	known = verse.last_said_on
	return not known or said > known or (said == known and bool(due_on) and due_on <= verse.due_on)


def write_verse(row) -> dict:
	return {
		"passage": row.passage,
		"bible": row.bible,
		"step": row.step,
		"due_on": cstr(row.due_on),
		"last_said_on": cstr(row.last_said_on),
		"removed": bool(row.removed),
		"modified": write_time(row.modified),
	}
