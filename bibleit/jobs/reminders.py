# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The email that a reading waits. It names no plan and no passage, because a site manager can read each email."""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import frappe
from frappe import _
from frappe.email.doctype.email_account.email_account import EmailAccount
from frappe.translate import get_user_lang
from frappe.utils import add_days, cint, cstr, get_url, now_datetime

from bibleit.groups import get_group_names, get_place
from bibleit.plans import get_next_reading, get_ticks

# Whoever has not been here for so long gets no more emails.
MOST_DAYS_AWAY = 14


def send() -> None:
	"""Hourly. One person that fails does not stop the others."""
	if not can_send_email():
		return

	for user in get_people():
		try:
			remind(user)
		except Exception:
			frappe.db.rollback()
			frappe.log_error("An email about a reading was not sent", frappe.get_traceback())
		# An email that is in the queue stays there, whatever happens to the next person.
		frappe.db.commit()  # nosemgrep


def can_send_email() -> bool:
	return bool(EmailAccount.find_outgoing())


def get_people() -> list[dict]:
	"""Everyone who chose an hour."""
	chose = frappe.get_all("DefaultValue", {"defkey": "bit_reminder_hour"}, pluck="parent")
	return frappe.get_all("User", {"name": ["in", chose], "enabled": 1}, ["name", "email", "last_active"])


def remind(person: dict) -> None:
	"""Decide once for each reminder time. Else an email would come an hour after somebody starts a plan or returns."""
	user = person.name
	hour, time_zone, reminded_for = (
		frappe.defaults.get_user_default(key, user)
		for key in ("bit_reminder_hour", "bit_time_zone", "bit_reminded_for")
	)
	day = get_reminder_day(int(hour), time_zone)
	if str(day) <= reminded_for:
		return

	frappe.defaults.set_user_default("bit_reminded_for", str(day), user)
	lately = add_days(now_datetime(), -MOST_DAYS_AWAY)
	is_active = person.last_active and person.last_active >= lately
	if not is_active or has_read(user, day):
		return
	if has_open_plan(user) or has_open_group(user, day):
		send_reminder(person.email, get_user_lang(user))


def get_reminder_day(hour: int, time_zone: str) -> date:
	"""The day of the last reminder time that has passed where the person is. A site that slept runs the job late, so
	nothing here asks whether it is this hour now."""
	now = datetime.now(ZoneInfo(time_zone))
	return now.date() if now.hour >= hour else now.date() - timedelta(days=1)


def has_read(user: str, day: date) -> bool:
	"""Whether the person has read since the reminder time, or earlier on its day."""
	groups = {"name": ["in", get_group_names(user)], "last_read_on": [">=", day]}
	return bool(
		frappe.db.exists("Bit Plan Progress", {"owner": user, "last_read_on": [">=", day]})
		or frappe.db.exists("Bit Group", groups)
	)


def has_open_plan(user: str) -> bool:
	rows = frappe.get_all("Bit Plan Progress", {"owner": user, "removed": 0}, ["plan", "done"])
	plans = frappe.get_all("Bit Plan", {"name": ["in", [row.plan for row in rows]]}, ["name", "readings"])
	readings = {plan.name: plan.readings.split("\n") for plan in plans}
	return any(get_next_reading(readings.get(row.plan, []), cstr(row.done)) for row in rows)


def has_open_group(user: str, day: date) -> bool:
	"""Whether a group of the person has begun and has a reading that they have not finished."""
	fields = ["readings", "read_together", "read_before", "progress_key"]
	for group in frappe.get_all("Bit Group", {"name": ["in", get_group_names(user)]}, fields):
		steps = get_ticks([line.partition(" ")[2] for line in cstr(group.readings).split("\n") if line])
		place = get_place(group.readings, group.read_together, str(day))
		if place <= cint(group.read_before) or (
			not group.read_together and str(day) < cstr(group.readings)[:10]
		):
			continue
		done = frappe.db.get_value("Bit Plan Progress", {"owner": user, "plan": group.progress_key}, "done")
		if place <= len(steps) and not {*cstr(done).split()}.issuperset(steps[place - 1]):
			return True
	return False


def send_reminder(email: str, lang: str) -> None:
	subject = _("Your reading for today is ready", lang)
	stop = _(
		"To stop these emails, open Bibleit, tap your name or the round button and choose Reminder.", lang
	)
	link = f'<a href="{get_url("/read/today")}">{_("Open Bibleit", lang)}</a>'
	message = f"<p>{subject}. {link}</p><p>{stop}</p>"
	frappe.sendmail(recipients=[email], subject=subject, message=message, add_unsubscribe_link=0)
