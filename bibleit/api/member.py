# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The signed-in person."""

import json

import frappe
from frappe import _
from frappe.sessions import get_csrf_token
from frappe.utils import now

from bibleit.library import can_read
from bibleit.passages import read_passage


@frappe.whitelist(methods=["GET"])
def get_session() -> dict[str, str]:
	"""Whose session this is, and the token that Frappe wants with each change. The page has neither of them,
	because the phone keeps the page."""
	return {"user": frappe.session.user, "csrf_token": get_csrf_token()}


@frappe.whitelist(methods=["POST"])
def save_place(work: str, passage: str) -> str:
	"""Keep the verse where the person stopped, for their other devices. The answer is the time of it."""
	place = read_passage(passage)
	if not (place and place.verse and can_read(work, frappe.session.user)):
		frappe.throw(_("This is no verse of a Bible of this site."))

	time = now()
	frappe.defaults.set_user_default(
		"bit_place", json.dumps({"work": work, "passage": passage, "time": time})
	)
	return time


@frappe.whitelist(methods=["GET"])
def get_place() -> dict | None:
	"""Where the person stopped last, on any device."""
	return json.loads(frappe.defaults.get_user_default("bit_place") or "null")
