# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""Groups of people who read together: how the rest of the app finds the groups of a person."""

import frappe
from frappe.utils import cstr

GROUP_DOCTYPES = ("Bit Group", "Bit Group Member", "Bit Group Verse")


def get_group_names(user: str) -> list[str]:
	return frappe.get_all(
		"Bit Group Member", {"user": user, "parenttype": "Bit Group"}, pluck="parent", order_by="creation"
	)


def get_readings(progress_key: str, user: str) -> list[str] | None:
	"""The passages of each reading, for a person in the group. It locks the group, so that no tick comes in while the
	person leaves it or its readings go."""
	key = {"progress_key": progress_key}
	group = frappe.db.get_value("Bit Group", key, ["name", "readings"], as_dict=True, for_update=True)
	member = group and {"parent": group.name, "user": user}
	if not member or not frappe.db.get_value("Bit Group Member", member, "name", for_update=True):
		return None
	return [line.partition(" ")[2] for line in cstr(group.readings).split("\n") if line]


def get_place(readings: str | None, read_together: int | None, today: str) -> int:
	"""The step where a group is: after the last one that it read together, else the first one that is not over yet.

	`frontend/src/data/group.ts` has the twin, and `tests/cases/groups.json` holds both to the same answers."""
	if read_together:
		return read_together + 1
	days = [line[:10] for line in cstr(readings).split("\n") if line]
	return next((step for step, day in enumerate(days, 1) if day >= today), len(days) + 1)


def leave_groups(user: str) -> None:
	"""Take a person who goes out of every group."""
	for name in get_group_names(user):
		group = frappe.get_doc("Bit Group", name, for_update=True)
		group.remove_members(*[member for member in group.members if member.user == user])


def merge_members(user: str) -> None:
	"""Two accounts have become one, and both can have been in a group."""
	names = get_group_names(user)
	for name in {name for name in names if names.count(name) > 1}:
		group = frappe.get_doc("Bit Group", name, for_update=True)
		first, *others = [member for member in group.members if member.user == user]
		first.is_leader = max(member.is_leader for member in (first, *others))
		for member in others:
			group.remove(member)
		group.save(ignore_permissions=True)


def has_permission(doc, ptype=None, user=None) -> bool:
	"""Not even its maker opens a group outside the app: a member would see every name."""
	return (user or frappe.session.user) == "Administrator"


def get_permission_query_conditions(user: str | None = None, doctype: str | None = None) -> str:
	return "" if (user or frappe.session.user) == "Administrator" else "1=0"
