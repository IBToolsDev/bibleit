# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cstr

from bibleit.passages import read_passage
from bibleit.plans import is_plan_name

LONGEST_ABOUT = 300
LONGEST_READINGS = 60_000
MOST_STEPS = 1500
MOST_PASSAGES = 20


class BitPlan(Document):
	"""A list of readings, with one step in each line."""

	def validate(self):
		if not is_plan_name(self.name):
			frappe.throw(_("A new plan needs a UUID as its name."))
		if len(cstr(self.about)) > LONGEST_ABOUT:
			frappe.throw(_("The text about a plan has at most {0} letters.").format(LONGEST_ABOUT))

		steps = [line.strip() for line in cstr(self.readings).rstrip().split("\n")]
		self.readings = "\n".join(steps)
		self.check_size(steps)
		self.check_passages(steps)

	def check_size(self, steps: list[str]) -> None:
		if len(steps) > MOST_STEPS or len(self.readings) > LONGEST_READINGS:
			frappe.throw(_("This plan is too long. Please make two plans of it."))

		old = self.get_doc_before_save()
		if old and len(steps) < len(old.readings.split("\n")):
			if frappe.db.exists("Bit Plan Progress", {"plan": self.name}):
				frappe.throw(
					_(
						"Somebody has started this plan, so no reading can go. Change one, or add more at the end."
					)
				)

	def check_passages(self, steps: list[str]) -> None:
		for number, step in enumerate(steps, 1):
			passages = step.split(" ")
			if len(passages) > MOST_PASSAGES:
				frappe.throw(
					_("Reading {0} has too many passages. {1} are the most.").format(number, MOST_PASSAGES)
				)
			# No readings at all is Frappe's own message about a field that needs a value.
			if self.readings and not all(read_passage(passage) for passage in passages):
				frappe.throw(
					_(
						"Reading {0} cannot be read. Write passages such as JHN.3 or MAT.5-7, with a space between two."
					).format(number)
				)
