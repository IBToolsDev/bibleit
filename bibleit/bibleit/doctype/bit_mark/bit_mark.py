# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

import re

import frappe
from frappe import _
from frappe.utils import cstr, get_datetime
from frappe.utils.data import DATETIME_FORMAT

from bibleit.passages import read_passage
from bibleit.private import PrivateDocument

LONGEST_NOTE = 100_000
MOST_VERSIONS = 20
COLORS = {"Yellow", "Green", "Blue", "Pink"}
CODE_OF_BIBLE = re.compile(r"[a-z0-9_-]{1,40}")


class BitMark(PrivateDocument):
	"""A highlight, a note, or both, on verses of one chapter. The phone makes its name."""

	def validate(self):
		if self.removed:
			self.update({"passage": "", "bible": "", "color": "", "note": ""})
			return

		passage = read_passage(self.passage)
		if not passage or not passage.verse or passage.chapter != passage.last_chapter:
			frappe.throw(_("A note needs verses of one chapter, such as JHN.3.16-18."))
		# The Bible itself can be gone from the site. The note stays.
		if not CODE_OF_BIBLE.fullmatch(cstr(self.bible)):
			frappe.throw(_("A note needs the code of its Bible, such as kjv."))
		if not set(cstr(self.color).split()) <= COLORS:
			frappe.throw(_("A highlight is yellow, green, blue or pink."))
		if len(cstr(self.note)) > LONGEST_NOTE:
			frappe.throw(_("This note is too long. Please make two notes of it."))

	def before_save(self):
		"""Name the versions that this one replaces: a phone sees by them whether a newer note knew its own."""
		old = self.get_doc_before_save()
		versions = [*cstr(old.earlier).split(), write_time(old.modified)] if old else []
		self.earlier = "\n".join(versions[-MOST_VERSIONS:])


def write_time(modified) -> str:
	"""One form for the phone and the server, also when the microseconds are 0. It has no space."""
	return get_datetime(modified).strftime(DATETIME_FORMAT).replace(" ", "T")


def on_doctype_update():
	frappe.db.add_index("Bit Mark", ["owner", "modified"])
