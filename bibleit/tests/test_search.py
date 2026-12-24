# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The search rule, with the cases that the phone has to pass too."""

import json
from pathlib import Path

from frappe.tests import UnitTestCase

from bibleit.library.search import MOST_WORDS, fold, get_search_text, search

CASES = json.loads((Path(__file__).parent / "cases" / "search.json").read_text(encoding="utf-8"))


class TestSearch(UnitTestCase):
	def test_fold(self):
		for case in CASES["fold"]:
			with self.subTest(text=case["text"]):
				self.assertEqual(fold(case["text"]), case["folded"])

	def test_search(self):
		chapters = []
		for name, lines in CASES["search"]["chapters"].items():
			verses = [line.split("\t") for line in lines]
			chapters.append((name, "\n".join(f"{number}\t{fold(words)}" for number, words in verses)))

		for case in CASES["search"]["cases"]:
			with self.subTest(question=case["question"]):
				hits = search(chapters, case["question"], together=case["together"])
				self.assertEqual([f"{name}.{verse}" for name, verse in hits], case["hits"])

	def test_the_words_behind_the_eighth_do_not_count(self):
		question = "a " * MOST_WORDS + "zebra"
		self.assertEqual(search([("GEN.1", "1\ta word")], question, together=False), [("GEN.1", "1")])

	def test_a_search_text_has_one_line_for_each_verse(self):
		chapter = '<p class="p"><span data-v="1"><sup>1</sup>In the</span></p><p class="p"><span data-v="1">Day.</span><span data-v="2-3"><sup>2-3</sup>And</span></p>'
		self.assertEqual(get_search_text(chapter), "1\tin the day\n2-3\tand")
