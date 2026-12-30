# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

import re

import frappe
from frappe import _
from frappe.utils import cstr, getdate

from bibleit.bibleit.doctype.bit_mark.bit_mark import CODE_OF_BIBLE
from bibleit.passages import read_passage
from bibleit.plans import UUID
from bibleit.private import PrivateDocument

LONGEST_TITLE = 100
MOST_READINGS = 1500
MOST_PASSAGES = 20
LONGEST_READINGS = 80_000
MOST_VERSES = 300
MOST_MEMBERS = 500
DAY = re.compile(r"\d{4}-\d\d-\d\d")


def is_day(text: str) -> bool:
	"""Frappe reads 0000-00-00 as no day and throws when there is no such day."""
	return bool(DAY.fullmatch(text) and getdate(text))


class BitGroup(PrivateDocument):
	"""A family, a class or a study group. Only `api/groups.py` opens it, for the people in it."""

	def set_user_and_timestamp(self):
		"""Frappe names whoever saves the group in each row, and Download My Data gives a member their whole row."""
		super().set_user_and_timestamp()
		for member in self.members:
			member.owner = member.modified_by = member.user

	def validate(self):
		if not UUID.fullmatch(self.name):
			frappe.throw(_("A new group needs a UUID as its name."))
		if len(self.title) > LONGEST_TITLE:
			frappe.throw(_("The name of a group has at most {0} letters.").format(LONGEST_TITLE))
		if not any(member.is_leader for member in self.members):
			frappe.throw(_("A group needs a leader."))
		if len(self.members) > MOST_MEMBERS:
			frappe.throw(_("A group can have {0} people.").format(MOST_MEMBERS))

		self.check_readings()
		self.check_verses()

	def check_readings(self) -> None:
		lines = self.get_lines()
		if len(lines) > MOST_READINGS or len(cstr(self.readings)) > LONGEST_READINGS:
			frappe.throw(_("A group can have {0} readings.").format(MOST_READINGS))

		days = [day for day, _passages in lines]
		for number, (day, passages) in enumerate(lines, 1):
			is_right = is_day(day) and all(read_passage(one) for one in passages)
			if not is_right or not 0 < len(passages) <= MOST_PASSAGES:
				frappe.throw(_("Reading {0} cannot be read.").format(number))
		if days != sorted(days):
			frappe.throw(_("The days of the readings have to follow each other."))

		old = self.get_doc_before_save()
		# A tick names the number of its line.
		if old and old.progress_key == self.progress_key and len(lines) < len(old.get_lines()):
			frappe.throw(_("Somebody can have read this already, so no reading can go. Change one."))

	def check_verses(self) -> None:
		if len(self.verses) > MOST_VERSES:
			frappe.throw(_("A group can have {0} memory verses.").format(MOST_VERSES))
		for verse in self.verses:
			passage = read_passage(verse.passage)
			if not passage or passage.chapter != passage.last_chapter:
				frappe.throw(_("A memory verse needs a passage of one chapter, such as JHN.3.16-18."))
			if not CODE_OF_BIBLE.fullmatch(cstr(verse.bible)) or not is_day(cstr(verse.learn_by)):
				frappe.throw(_("A memory verse needs its Bible and its day."))

	def get_lines(self) -> list[tuple[str, list[str]]]:
		"""The day and the passages of each reading."""
		lines = [line.split(" ") for line in cstr(self.readings).split("\n") if line]
		return [(day, passages) for day, *passages in lines]

	def get_member(self, user: str):
		return next((member for member in self.members if member.user == user), None)

	def remove_members(self, *members) -> None:
		"""Their ticks go too. A group without a leader has nobody who can look after it, so it goes."""
		for member in members:
			self.remove(member)
			frappe.db.delete("Bit Plan Progress", {"plan": self.progress_key, "owner": member.user})

		if any(member.is_leader for member in self.members):
			self.save(ignore_permissions=True)
		else:
			self.remove_for_good()

	def remove_for_good(self) -> None:
		frappe.db.delete("Bit Plan Progress", {"plan": self.progress_key})
		frappe.delete_doc(
			"Bit Group", self.name, ignore_permissions=True, force=True, delete_permanently=True
		)
