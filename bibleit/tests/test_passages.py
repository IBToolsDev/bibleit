# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""`passages.py`, with the cases that `frontend/src/data/passages.test.ts` reads too."""

import json
import re
from pathlib import Path

import frappe
from frappe.tests import UnitTestCase

from bibleit import passages

APP_ROOT = Path(frappe.get_app_source_path("bibleit")).resolve()
CASES = json.loads((APP_ROOT / "bibleit/tests/cases/passages.json").read_text(encoding="utf-8"))


class TestPassages(UnitTestCase):
	def test_lists(self):
		self.assertEqual(" ".join(passages.BOOKS), CASES["books"])
		self.assertEqual(" ".join(passages.EXTRA_BOOKS), CASES["extra_books"])
		self.assertEqual(" ".join(passages.OUR_WORDS), CASES["our_words"])

	def test_read_and_write(self):
		for case in CASES["read_passage"]:
			with self.subTest(case["why"]):
				[text] = case["input"]
				passage = passages.read_passage(text)
				self.assertEqual(passage and list(passage), case["answer"])
				if passage:
					self.assertEqual(passages.write_passage(passage), text)

	def test_the_twins_have_the_same_functions_in_the_same_order(self):
		python = (APP_ROOT / "bibleit/passages.py").read_text(encoding="utf-8")
		twin = (APP_ROOT / "frontend/src/data/passages.ts").read_text(encoding="utf-8")
		functions = re.findall(r"^def (\w+)", python, re.MULTILINE)
		twins = re.findall(r"^export function (\w+)", twin, re.MULTILINE)
		self.assertTrue(functions)
		self.assertEqual(
			[re.sub("[A-Z]", lambda letter: f"_{letter[0].lower()}", one) for one in twins], functions
		)
