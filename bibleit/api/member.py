# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The signed-in person."""

import json
from zoneinfo import available_timezones

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.sessions import get_csrf_token
from frappe.utils import now

from bibleit.api.boot import get_languages
from bibleit.jobs.reminders import can_send_email, get_reminder_day
from bibleit.library import can_read, get_bibles
from bibleit.passages import read_passage


@frappe.whitelist(methods=["GET"])
def get_session() -> dict[str, str]:
	"""Whose session this is, and the token that Frappe wants with each change. The page has neither of them,
	because the phone keeps the page."""
	return {"user": frappe.session.user, "csrf_token": get_csrf_token()}


@frappe.whitelist(allow_guest=True, methods=["POST"])  # nosemgrep: guest-whitelisted-method
@rate_limit(limit=600, seconds=60)
def save_language(language: str) -> None:
	"""Show the whole website in this language: Frappe looks at the account, and for a guest at the cookie."""
	if language not in [known["name"] for known in get_languages()]:
		frappe.throw(_("Bibleit does not speak this language."))

	if frappe.session.user == "Guest":
		frappe.local.cookie_manager.set_cookie("preferred_language", language, max_age=365 * 24 * 60 * 60)
		return
	user = frappe.get_doc("User", frappe.session.user)
	user.language = language
	user.save(ignore_permissions=True)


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


@frappe.whitelist(methods=["POST"])
def save_bible(work: str) -> None:
	"""Keep the Bible that the person chose, for their other devices and for the page without JavaScript."""
	if work not in [bible["name"] for bible in get_bibles(frappe.session.user)]:
		frappe.throw(_("This Bible is not on this site."))
	frappe.defaults.set_user_default("bit_bible", work)


@frappe.whitelist(methods=["GET"])
def get_place() -> dict[str, str | None]:
	"""Where the person stopped last, on any device, and as `bible` the Bible that they chose. An older app that is
	still open knows only the place, and takes an answer without a time as no place."""
	place = json.loads(frappe.defaults.get_user_default("bit_place") or "{}")
	bible = frappe.defaults.get_user_default("bit_bible")
	return {**place, "bible": bible if bible and can_read(bible, frappe.session.user) else None}


@frappe.whitelist(methods=["POST"])
def save_reminder(hour: int | None = None, time_zone: str | None = None) -> dict | None:
	"""The hour at which the email about a reading comes, in the time zone of the person. None stops it."""
	reminded_for = None
	if hour is None:
		time_zone = None
	elif hour in range(24) and time_zone in available_timezones():
		# The hour that has passed today counts as done, so the first email comes at the next one.
		reminded_for = str(get_reminder_day(hour, time_zone))
	else:
		frappe.throw(_("Please choose the hour of the reminder again."))

	frappe.defaults.set_user_default("bit_reminder_hour", hour)
	frappe.defaults.set_user_default("bit_time_zone", time_zone)
	frappe.defaults.set_user_default("bit_reminded_for", reminded_for)
	return get_reminder()


def get_reminder() -> dict | None:
	"""None when the site cannot send an email."""
	if not can_send_email():
		return None
	hour = frappe.defaults.get_user_default("bit_reminder_hour")
	time_zone = frappe.defaults.get_user_default("bit_time_zone")
	return {"hour": int(hour) if hour else None, "time_zone": time_zone}
