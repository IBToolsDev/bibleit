# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

import re
from itertools import count

import frappe
from frappe import _
from frappe.model.document import Document

from bibleit.library.catalog import get_catalog
from bibleit.library.importer import queue_load
from bibleit.passages import BOOKS, EXTRA_BOOKS, OUR_WORDS


class BitWork(Document):
	"""A Bible, or what helps to study one. Its name is a short code, such as kjv, and stands in every address."""

	def autoname(self):
		"""The code of a church's own Bible is its short title, such as nkjv, with a number when that one is taken."""
		title = re.sub(r"[^a-z0-9]+", "-", self.short_title.lower()).strip("-")[:30] or "bible"
		codes = (f"{title}-{number}" if number > 1 else title for number in count(1))
		self.name = next(code for code in codes if not self.is_taken(code))

	def is_taken(self, code: str) -> bool:
		"""Also by a Bible that the site can still get from the catalog."""
		return (
			has_other_meaning(code)
			or code in [work["code"] for work in get_catalog()]
			or bool(frappe.db.exists("Bit Work", code))
		)

	def validate(self):
		if not re.fullmatch(r"[a-z0-9_-]+", self.name):
			frappe.throw(_("A code has only small letters, digits, - and _, such as kjv."))
		if has_other_meaning(self.name):
			frappe.throw(
				_("{0} already has another meaning in an address. Take another code.").format(self.name)
			)
		if self.source == "Own file":
			self.keep_file_private()

	def keep_file_private(self):
		"""Whoever may not read the text must not get it as a file either."""
		file = frappe.db.exists("File", {"file_url": self.file}) if self.file else None
		if not file:
			frappe.throw(_("Attach the zip with the text of the Bible."))

		file = frappe.get_doc("File", file)
		if not file.is_private:
			file.is_private = 1
			file.save()
			self.file = file.file_url

	def on_update(self):
		if self.source == "Own file" and self.has_value_changed("file"):
			queue_load(self.name)
			frappe.msgprint(_("The text is on its way. This takes less than a minute."), alert=True)

	def before_rename(self, old: str, new: str, merge: bool = False):
		frappe.throw(_("The code of a Bible cannot change, because it is part of every address."))

	def on_trash(self):
		frappe.db.delete("Bit Part", {"work": self.name})
		if frappe.db.get_single_value("Bit Settings", "starting_bible") == self.name:
			frappe.db.set_single_value("Bit Settings", "starting_bible", None)


def has_other_meaning(code: str) -> bool:
	return code in OUR_WORDS or code.upper() in BOOKS + EXTRA_BOOKS
