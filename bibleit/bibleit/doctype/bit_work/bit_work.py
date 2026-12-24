# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

import re

import frappe
from frappe import _
from frappe.model.document import Document


class BitWork(Document):
	"""A Bible. Its name is a short code, such as kjv, and stands in every address."""

	def validate(self):
		if not re.fullmatch(r"[a-z0-9_-]+", self.name):
			frappe.throw(_("A code has only small letters, digits, - and _, such as kjv."))

	def before_rename(self, old: str, new: str, merge: bool = False):
		frappe.throw(_("The code of a Bible cannot change, because it is part of every address."))

	def on_trash(self):
		frappe.db.delete("Bit Part", {"work": self.name})
		if frappe.db.get_single_value("Bit Settings", "starting_bible") == self.name:
			frappe.db.set_single_value("Bit Settings", "starting_bible", None)
