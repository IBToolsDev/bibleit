# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""Passages as a person types them, with the names of the books in the KJV."""

import zipfile

from frappe.tests import UnitTestCase

from bibleit.library.catalog import get_file
from bibleit.library.names import NAMES, find_passage, get_chapter_title
from bibleit.library.usfm import convert
from bibleit.passages import BOOKS


class TestNames(UnitTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		with zipfile.ZipFile(get_file("eng-kjv2006")) as file:
			names = sorted(name for name in file.namelist() if name.endswith(".usfm"))
			# The names stand before the first chapter.
			books = [convert(file.read(name).partition(b"\\c ")[0]) for name in names]
		cls.kjv = {"language": "en", "books": [vars(book) for book in books]}

	def test_what_people_type(self):
		for typed, passage in {
			"John 3:16": "JHN.3.16",
			"jn 3 16": "JHN.3.16",
			"jn3.16": "JHN.3.16",
			"  John  3 : 16 - 18 ": "JHN.3.16-18",
			"john 3:16\u201318": "JHN.3.16-18",
			"acts 7:54-8:3": "ACT.7.54-8.3",
			"mark 4-6": "MRK.4-6",
			"1 cor 13": "1CO.13",
			"1cor13": "1CO.13",
			"1 John 4:8": "1JN.4.8",
			"2 Tim. 3:16": "2TI.3.16",
			"Psalm 23": "PSA.23",
			"ps 119:105": "PSA.119.105",
			"Song of Songs 2": "SNG.2",
			"phil 4:13": "PHP.4.13",
			"Jude": "JUD",
			"rev": "REV",
			"JHN": "JHN",
		}.items():
			with self.subTest(typed=typed):
				self.assertEqual(find_passage(typed, self.kjv), passage)

	def test_what_has_no_clear_meaning(self):
		for typed in ("", "3", "3:16", "jo 3", "ma 4", "Jonn 3", "john 0", "john 3:0", "john 3:18-16", "john 3:5-0",
			"john 1000", "john 3:16 and more", "-", "\x00", "a" * 5000, "1 " * 5000):  # fmt: skip
			with self.subTest(typed=typed[:20]):
				self.assertIsNone(find_passage(typed, self.kjv))

	def test_every_book_is_found_by_each_of_its_names(self):
		self.assertEqual([book["code"] for book in self.kjv["books"]], BOOKS)
		for book in self.kjv["books"]:
			short_names = NAMES["en"]["names"].get(book["code"], [])
			for name in (book["code"], book["name"], book["short_name"], *short_names):
				with self.subTest(name=name):
					self.assertEqual(find_passage(name, self.kjv), book["code"])

	def test_one_psalm_has_a_name_of_its_own(self):
		psalms, john = (
			next(book for book in self.kjv["books"] if book["code"] == code) for code in ("PSA", "JHN")
		)
		self.assertEqual(get_chapter_title(self.kjv, psalms, 23), "Psalm 23")
		self.assertEqual(get_chapter_title(self.kjv, john, 3), "John 3")
