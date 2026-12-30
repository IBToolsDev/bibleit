# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

import frappe
from frappe import _
from frappe.utils import add_days, cstr, getdate, nowdate

from bibleit.bibleit.doctype.bit_mark.bit_mark import CODE_OF_BIBLE
from bibleit.passages import read_passage
from bibleit.private import PrivateDocument

LAST_STEP = 7
# The longest wait is 120 days, and a phone can be a day ahead of the site.
MOST_DAYS = 121


class BitMemoryVerse(PrivateDocument):
	"""A verse that one person learns. Only `api/memory.py` writes it, so that there is one for each passage."""

	def validate(self):
		passage = read_passage(self.passage)
		if not passage or passage.chapter != passage.last_chapter:
			frappe.throw(_("A memory verse needs a passage of one chapter, such as JHN.3.16-18."))
		if not CODE_OF_BIBLE.fullmatch(cstr(self.bible)):
			frappe.throw(_("A memory verse needs the code of its Bible, such as kjv."))
		if self.step not in range(LAST_STEP + 1):
			frappe.throw(_("A memory verse has the steps 0 to {0}.").format(LAST_STEP))
		if not self.due_on or getdate(self.due_on) > getdate(add_days(nowdate(), MOST_DAYS)):
			frappe.throw(_("The day of this verse is too far away. Please check the date of your device."))


def on_doctype_update():
	frappe.db.add_index("Bit Memory Verse", ["owner"])
