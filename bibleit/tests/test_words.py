# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The words of a passage. The app reads the same cases."""

import json
from pathlib import Path

from frappe.tests import UnitTestCase

from bibleit.library.words import get_words
from bibleit.passages import read_passage

CASES = json.loads((Path(__file__).parent / "cases" / "words.json").read_text(encoding="utf-8"))


class TestWords(UnitTestCase):
	def test_the_words_of_a_passage(self):
		chapters = {int(number): html for number, html in CASES["chapters"].items()}
		for passage, words in CASES["words"].items():
			with self.subTest(passage):
				self.assertEqual(get_words(chapters, read_passage(passage)), words)
