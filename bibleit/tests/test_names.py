# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""Passages as a person types them, with the names of the books in the KJV. The app has to pass the same cases."""

import itertools
import json
import zipfile
from pathlib import Path

from frappe.tests import UnitTestCase

from bibleit.library.catalog import get_file
from bibleit.library.names import NAMES, find_passage, get_chapter_title, get_reference
from bibleit.library.usfm import convert
from bibleit.passages import BOOKS, read_passage

CASES = json.loads((Path(__file__).parent / "cases" / "names.json").read_text(encoding="utf-8"))
KJV = {
	"language": "en",
	"books": [
		{"code": code, "name": name, "short_name": short_name, "chapter_label": ""}
		for code, name, short_name in CASES["books"]
	],
}


class TestNames(UnitTestCase):
	def test_the_cases_have_the_names_of_the_file(self):
		with zipfile.ZipFile(get_file("eng-kjv2006")) as file:
			names = sorted(name for name in file.namelist() if name.endswith(".usfm"))
			# The names stand before the first chapter.
			books = [convert(file.read(name).partition(b"\\c ")[0]) for name in names]
		self.assertEqual([[book.code, book.name, book.short_name] for book in books], CASES["books"])
		self.assertEqual([book.chapter_label for book in books], [""] * 66)

	def test_what_people_type(self):
		for typed, passage in CASES["found"]:
			with self.subTest(typed=typed):
				self.assertEqual(find_passage(typed, KJV, "en"), passage)

	def test_what_has_no_clear_meaning(self):
		for typed in (*CASES["unclear"], "a" * 5000, "1 " * 5000):
			with self.subTest(typed=typed[:20]):
				self.assertIsNone(find_passage(typed, KJV, "en"))

	def test_every_book_is_found_by_each_of_its_names(self):
		self.assertEqual([book["code"] for book in KJV["books"]], BOOKS)
		for language, book in itertools.product(NAMES, KJV["books"]):
			short_names = NAMES[language]["names"].get(book["code"], [])
			for name in (book["code"], book["name"], book["short_name"], *short_names):
				with self.subTest(language=language, name=name):
					self.assertEqual(find_passage(name, KJV, language), book["code"])

	def test_a_person_can_type_the_names_of_their_language(self):
		for typed, passage in CASES["found_in_spanish"]:
			with self.subTest(typed=typed):
				self.assertEqual(find_passage(typed, KJV, "es-MX"), passage)
		self.assertIsNone(find_passage("Juan 3:16", KJV, "en"))

	def test_one_psalm_has_a_name_of_its_own(self):
		psalms, john = (
			next(book for book in KJV["books"] if book["code"] == code) for code in ("PSA", "JHN")
		)
		self.assertEqual(get_chapter_title(KJV, psalms, 23), "Psalm 23")
		self.assertEqual(get_chapter_title(KJV, john, 3), "John 3")

	def test_references(self):
		# The same answers as in frontend/src/data/names.test.ts.
		for passage, reference in {
			"JHN.3": "John 3",
			"JHN.3.16": "John 3:16",
			"JHN.3.16-18": "John 3:16-18",
			"JHN.2.19-3.2": "John 2:19-3:2",
			"MRK.4-6": "Mark 4-6",
			"PSA.103.8-14": "Psalm 103:8-14",
			"TOB.2.1": "TOB 2:1",
		}.items():
			with self.subTest(passage=passage):
				self.assertEqual(get_reference(KJV, read_passage(passage)), reference)
