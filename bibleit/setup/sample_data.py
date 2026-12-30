# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""Sample data for trying out Bibleit: a family that reads the Gospels, a class with a verse for each week, and
Grace, who leads both and has a plan, notes and memory verses of her own.

Every person is made up and has an example.com address, and no login has a password. It brings no Bible, so add one
first. Run it from the command line:

    bench --site <site> execute bibleit.setup.sample_data.create_sample_data

delete_sample_data removes it again.
"""

from uuid import uuid4

import frappe
from frappe import _
from frappe.utils import add_days, getdate, nowdate

from bibleit.api import groups, memory, plans
from bibleit.library import get_bibles
from bibleit.plans import get_ticks

READER = "Grace"
# How many readings each one has finished. The family is at reading 10 today.
FAMILY = {READER: 9, "Daniel": 10, "Ruth": 9, "Levi": 8, "Noah": 3}
FAMILY_PLAN, FAMILY_READING = "gospels-30", 10
CLASS = (
	*("Eunice", "Joel", "Jonathan", "Lydia", "Martha", "Micah"),
	*("Miriam", "Naomi", "Peter", "Silas", "Tabitha"),
)
# One for each week. The first five weeks are over.
CLASS_VERSES = (
	*("PSA.119.105", "JHN.3.16", "ROM.5.8", "EPH.2.8-9", "JHN.14.6", "PRO.3.5-6"),
	*("PHP.4.6-7", "MAT.11.28", "ISA.40.31", "1JN.1.9", "JOS.1.9", "GAL.5.22-23"),
)
WEEKS_OVER = 5
OWN_PLAN, OWN_READINGS = "psalms-30", 12
# The verses, the color and the note.
MARKS = (
	("ROM.12.10", "", "<p>Ask Martha how her mother is.</p>"),
	("EPH.2.8-9", "Pink", ""),
	(
		"JHN.15.5",
		"Green",
		"<p>What does it mean to abide in him?</p><ul><li><p>His words stay in me</p></li><li><p>I ask him</p></li></ul><p></p>",
	),
	("PSA.23.4", "Yellow", ""),
	("PSA.23.1", "Green", "<p>David says “my” shepherd, not only the shepherd of Israel.</p>"),
	(
		"MRK.4.39",
		"Blue",
		"<p>He speaks, and the storm obeys. <strong>Read this again on a hard day.</strong></p>",
	),
)
# The verse, its step, the days until it comes back and the days since the last answer.
OWN_VERSES = (
	("JHN.14.6", 1, 0, 1),
	("EPH.2.8-9", 2, 0, 3),
	("PRO.3.5-6", 0, 0, None),
	("ROM.5.8", 3, 4, 3),
	("JHN.3.16", 5, 21, 9),
	("PSA.119.105", 6, 40, 20),
)


def create_sample_data() -> None:
	"""Make the sample data. A second run changes nothing."""
	if get_users():
		print(_("The sample data is here already."))
		return

	user = frappe.session.user
	users = {first_name: make_user(first_name) for first_name in (*FAMILY, *CLASS)}
	try:
		frappe.set_user(users[READER])  # nosemgrep: frappe-setuser
		add_own_records()
		family, sunday_class = make_family(), make_class()

		for first_name, count in FAMILY.items():
			frappe.set_user(users[first_name])  # nosemgrep: frappe-setuser
			groups.join(family["join_key"], shows_reading=first_name != "Noah")
			read(family["progress_key"], get_readings(FAMILY_PLAN), count, FAMILY_READING - count)
		for first_name in CLASS:
			frappe.set_user(users[first_name])  # nosemgrep: frappe-setuser
			groups.join(sunday_class["join_key"], shows_reading=False)
	finally:
		frappe.set_user(user)  # nosemgrep: frappe-setuser


def delete_sample_data() -> None:
	"""Remove the sample people. What they have goes with them (hooks.py, User on_trash), and so does a group that has
	lost its last leader."""
	users = get_users()
	for name in users:
		frappe.delete_doc("User", name, ignore_permissions=True, delete_permanently=True)

	# Frappe keeps these when a user goes.
	for name in frappe.get_all("Contact", {"email_id": ("in", get_emails())}, pluck="name"):
		frappe.delete_doc("Contact", name, ignore_permissions=True, delete_permanently=True)
	frappe.db.delete("DefaultValue", {"parent": ("in", users)})
	kept = {"deleted_doctype": "Notification Settings", "deleted_name": ("in", users)}
	frappe.db.delete("Deleted Document", kept)


def get_emails() -> list[str]:
	return [get_email(first_name) for first_name in (*FAMILY, *CLASS)]


def get_email(first_name: str) -> str:
	return f"bit-sample-{first_name.lower()}@example.com"


def get_users() -> list[str]:
	return frappe.get_all("User", {"email": ("in", get_emails())}, pluck="name")


def make_user(first_name: str) -> str:
	values = {"email": get_email(first_name), "first_name": first_name, "last_name": "Sample"}
	user = frappe.new_doc("User", **values, send_welcome_email=0)
	return user.insert(ignore_permissions=True).name


def add_own_records() -> None:
	"""The plan, the notes and the memory verses of the signed-in person."""
	bible = get_bible()
	read(OWN_PLAN, get_readings(OWN_PLAN), OWN_READINGS, 1)
	for passage, color, note in MARKS:
		frappe.new_doc("Bit Mark", passage=passage, bible=bible, color=color, note=note).insert()

	for passage, step, days, days_ago in OWN_VERSES:
		said = None if days_ago is None else getdate(add_days(nowdate(), -days_ago))
		due_on = getdate(add_days(nowdate(), days))
		memory.save_verse(passage, bible, step=step, due_on=due_on, last_said_on=said)


def make_family() -> dict:
	days = [
		add_days(nowdate(), -FAMILY_READING + step) for step in range(1, len(get_readings(FAMILY_PLAN)) + 1)
	]
	readings = [f"{day} {passages}" for day, passages in zip(days, get_readings(FAMILY_PLAN), strict=True)]
	return groups.save(str(uuid4()), title="The Miller family", readings=readings)


def make_class() -> dict:
	"""It learns the next verse by the coming Sunday."""
	sunday = add_days(nowdate(), 6 - getdate().weekday())
	bible = get_bible()
	verses = [
		{"passage": passage, "bible": bible, "learn_by": add_days(sunday, 7 * (week - WEEKS_OVER))}
		for week, passage in enumerate(CLASS_VERSES)
	]
	return groups.save(str(uuid4()), title="Sunday class", verses=verses)


def get_bible() -> str:
	"""The first Bible of the site. Without one, the verses wait for the first one that Bibleit offers."""
	return next((bible["name"] for bible in get_bibles(frappe.session.user)), "kjv")


def get_readings(plan: str) -> list[str]:
	return frappe.db.get_value("Bit Plan", plan, "readings").split("\n")


def read(plan: str, readings: list[str], count: int, days_ago: int) -> None:
	"""Tick the first readings of a plan for the signed-in person."""
	done = " ".join(tick for step in get_ticks(readings)[:count] for tick in step)
	plans.save_progress(plan, done=done, on=getdate(add_days(nowdate(), -days_ago)))
