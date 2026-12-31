# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""Groups. Whoever is in one gets it from here, and only its leaders get the names. A leader can change everything but
what another person shows of their reading."""

from datetime import date

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import cint, cstr, nowdate
from frappe.utils.html_utils import unescape_html

from bibleit.groups import get_group_names, get_place
from bibleit.library import can_read
from bibleit.plans import get_last_day, get_ticks
from bibleit.private import forget_form

VERSE_FIELDS = ("passage", "bible", "learn_by")


def get_groups() -> list[dict]:
	"""Every group of the person, for `plans.get_mine`."""
	return [write_group(frappe.get_doc("Bit Group", name)) for name in get_group_names(frappe.session.user)]


@frappe.whitelist(methods=["POST"])
def save(
	name: str,
	version: int = 0,
	title: str | None = None,
	readings: list | None = None,
	is_new_list: bool = False,
	verses: list | None = None,
) -> dict:
	"""Make a group, or change what a leader can change. *version* is the one that the leader has seen.
	*is_new_list*: these readings take the place of the old ones, so everyone begins with the first."""
	forget_form()
	if frappe.db.exists("Bit Group", name):
		group = open_group(name, is_leader=True)
	else:
		group = frappe.new_doc("Bit Group", name=name, progress_key=make_key(), join_key=make_key())
		add_member(group, is_leader=1)

	values = {}
	if title is not None:
		values["title"] = title.strip()
	if readings is not None:
		values["readings"] = "\n".join(readings)
	has_new_verses = verses is not None and get_verses(group) != sorted(verses, key=get_day)
	is_known = cint(group.version) == version
	has_changes = has_new_verses or any(cstr(group.get(key)) != value for key, value in values.items())
	# A second try has the version from before the first one.
	if not has_changes and not (is_new_list and is_known):
		return write_group(group)

	if not is_known:
		message = _("Another leader has just changed this group. Please look at it again.")
		frappe.throw(message, frappe.TimestampMismatchError)
	if is_new_list:
		frappe.db.delete("Bit Plan Progress", {"plan": group.progress_key})
		values |= {"progress_key": make_key(), "read_together": 0, "read_before": 0}
	if has_new_verses:
		group.set(
			"verses", [{key: verse.get(key) for key in VERSE_FIELDS} for verse in sorted(verses, key=get_day)]
		)
	group.update({**values, "version": version + 1}).save(ignore_permissions=True)
	return write_group(group)


@frappe.whitelist(methods=["POST"])
def save_member(group: str, member: str, is_leader: bool | None = None, removed: bool = False) -> dict:
	"""Make somebody a leader or not, or take them out of the group."""
	doc = open_group(group, is_leader=True)
	row = next((row for row in doc.members if row.name == member), None)
	if row and removed:
		if row.user == frappe.session.user:
			frappe.throw(_("To go yourself, leave the group."))
		doc.remove_members(row)
	elif row and is_leader is not None:
		row.is_leader = int(is_leader)
		doc.save(ignore_permissions=True)
	return write_group(doc)


@frappe.whitelist(methods=["POST"])
def save_invitation(group: str, is_open: bool) -> dict:
	"""A new link, or none. The old one no longer works."""
	doc = open_group(group, is_leader=True)
	doc.join_key = make_key() if is_open else None
	doc.save(ignore_permissions=True)
	return write_group(doc)


@frappe.whitelist(methods=["POST"])
def save_together(
	group: str, progress_key: str, step: int, instead_of: int | None = None, on: date | None = None
) -> dict:
	"""The group has read together up to this step. *instead_of* takes back that it had come to another one. It can
	come late and twice."""
	doc = open_group(group, is_leader=True)
	known = cint(doc.read_together)
	is_next = step > known if instead_of is None else step < instead_of == known
	if is_next and doc.progress_key == progress_key and 0 <= step <= len(doc.get_lines()):
		doc.update({"read_together": step, "last_read_on": get_last_day(doc.last_read_on, on)})
		doc.save(ignore_permissions=True)
	return write_group(doc)


@frappe.whitelist(methods=["POST"])
def go_by_days(group: str) -> dict:
	"""The group goes by its days again. What it has read together stays read."""
	doc = open_group(group, is_leader=True)
	doc.update({"read_together": 0, "read_before": max(cint(doc.read_before), cint(doc.read_together))})
	doc.save(ignore_permissions=True)
	return write_group(doc)


@frappe.whitelist(methods=["POST"])
def save_shows_reading(group: str, shows_reading: bool) -> dict:
	"""Whether the leaders see when this person has finished a reading."""
	doc = open_group(group)
	doc.get_member(frappe.session.user).shows_reading = int(shows_reading)
	doc.save(ignore_permissions=True)
	return write_group(doc)


@frappe.whitelist(methods=["POST"])
def leave(group: str) -> None:
	"""The last person of a group takes it along."""
	doc = open_group(group)
	me = doc.get_member(frappe.session.user)
	others = [member for member in doc.members if member != me]
	if others and not any(member.is_leader for member in others):
		frappe.throw(_("You are the last leader. Please choose another one first."))
	doc.remove_members(me)


@frappe.whitelist(methods=["POST"])
def delete(group: str) -> None:
	open_group(group, is_leader=True).remove_for_good()


@frappe.whitelist(allow_guest=True, methods=["GET"])  # nosemgrep: guest-whitelisted-method
@rate_limit(limit=1200, seconds=60)
def get_invitation(key: str) -> dict:
	"""What somebody with the link sees before they join."""
	group = frappe.get_doc("Bit Group", find_invited(key))
	lines, verses = group.get_lines(), get_verses(group)
	place = get_place(group.readings, group.read_together, nowdate())
	verse = next(
		(verse for verse in verses if verse["learn_by"] >= nowdate()), verses[-1] if verses else None
	)
	# No name of a Bible for a guest who cannot read it.
	if verse and not can_read(verse["bible"], frappe.session.user):
		verse["bible"] = ""
	member = group.get_member(frappe.session.user)
	return {
		"title": group.title,
		"leaders": get_leaders(group),
		"reading": " ".join(lines[place - 1][1]) if place <= len(lines) else "",
		"verse": verse,
		# Whoever is in it already goes there.
		"name": group.name if member else "",
	}


@frappe.whitelist(methods=["POST"])
def join(key: str, shows_reading: bool) -> dict:
	forget_form()
	# Their account can be on its way out. Its deletion also locks the user first and the groups after it.
	if not frappe.db.get_value("User", frappe.session.user, "name", for_update=True):
		raise frappe.AuthenticationError
	doc = frappe.get_doc("Bit Group", find_invited(key), for_update=True)
	# A leader can have closed the invitation while this request waited.
	if doc.join_key != key:
		throw_closed()
	if not doc.get_member(frappe.session.user):
		add_member(doc, shows_reading=int(shows_reading))
		doc.save(ignore_permissions=True)
	return write_group(doc)


def find_invited(key: str) -> str:
	name = key and frappe.db.get_value("Bit Group", {"join_key": key})
	return name or throw_closed()


def throw_closed() -> None:
	message = _("This invitation no longer works. Ask for a new link.")
	frappe.throw(message, frappe.DoesNotExistError)


def open_group(name: str, is_leader: bool = False):
	"""A group for a change, when the person is in it. Nobody else learns whether there is one."""
	forget_form()
	known = frappe.db.exists("Bit Group Member", {"parent": name, "user": frappe.session.user})
	group = known and frappe.get_doc("Bit Group", name, for_update=True)
	member = group and group.get_member(frappe.session.user)
	if not member:
		frappe.throw(_("You are not in this group."), frappe.DoesNotExistError)
	if is_leader and not member.is_leader:
		frappe.throw(_("Only a leader can change this."), frappe.PermissionError)
	return group


def add_member(group, **values) -> None:
	"""The person stands in the group with their first name, and with a letter of the last one when that is taken."""
	user = frappe.get_cached_doc("User", frappe.session.user)
	# Somebody without a name has their email address there.
	first_name, *_others = [*unescape_html(cstr(user.first_name)).partition("@")[0].split(), ""]
	if any(member.first_name == first_name for member in group.members) and user.last_name:
		first_name = f"{first_name} {user.last_name[0]}."
	group.append("members", {"user": user.name, "first_name": first_name[:40], **values})


def make_key() -> str:
	return frappe.generate_hash(length=16)


def get_day(verse: dict) -> str:
	return cstr(verse.get("learn_by"))


def get_verses(group) -> list[dict]:
	return [{key: cstr(verse.get(key)) for key in VERSE_FIELDS} for verse in group.verses]


def get_leaders(group) -> list[str]:
	return [member.first_name for member in group.members if member.is_leader]


def write_group(group) -> dict | None:
	"""A group as its person may see it. The names and the invitation are for the leaders."""
	me = group.get_member(frappe.session.user)
	answer = {
		"name": group.name,
		"title": group.title,
		"version": group.version,
		"progress_key": group.progress_key,
		"readings": [line for line in cstr(group.readings).split("\n") if line],
		"read_together": cint(group.read_together),
		"read_before": cint(group.read_before),
		"verses": get_verses(group),
		"leaders": get_leaders(group),
		"is_leader": bool(me.is_leader),
		"shows_reading": bool(me.shows_reading),
	}
	if me.is_leader:
		answer |= {
			"join_key": cstr(group.join_key),
			"members": [
				{
					"name": row.name,
					"first_name": row.first_name,
					"is_leader": bool(row.is_leader),
					"is_me": row == me,
				}
				for row in group.members
			],
			"finished": get_finished(group, me),
		}
	return answer


def get_finished(group, me) -> list[dict]:
	"""For the reading of now and the ones around it: who has finished, of those who show it, and how many others there
	are. The number says nothing about anybody, because it also counts whoever shows nothing."""
	if group.read_together:
		return []

	others = [member for member in group.members if member != me]
	shown = [member.user for member in others if member.shows_reading]
	rows = frappe.get_all(
		"Bit Plan Progress",
		{"plan": group.progress_key, "owner": ["in", shown]},
		["owner", "done"],
		as_list=True,
	)
	done = {owner: {*cstr(ticks).split()} for owner, ticks in rows}
	steps = get_ticks([" ".join(passages) for _day, passages in group.get_lines()])

	place = get_place(group.readings, group.read_together, nowdate())
	answer = []
	# The day of the phone can be another one than the day of the site.
	first = max(1, place - 2, cint(group.read_before) + 1)
	for step in range(first, min(place + 1, len(steps)) + 1):
		names = [
			member.first_name for member in others if done.get(member.user, set()).issuperset(steps[step - 1])
		]
		answer.append({"step": step, "names": names, "others": len(others) - len(names)})
	return answer
