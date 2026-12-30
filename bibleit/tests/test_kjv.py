# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The King James Version that comes with the app, from its zip to a search."""

import html
import json
import re
import zipfile
from pathlib import Path

from frappe.tests import UnitTestCase

import bibleit
from bibleit.library.search import get_search_text, search
from bibleit.library.usfm import convert
from bibleit.library.words import get_verses
from bibleit.passages import read_passage

APP = Path(bibleit.__file__).parent
KJV = APP / "library" / "texts" / "eng-kjv2006_usfm.zip"

# A second reader, for this one file. It shares no code with the converter.
NOTE = re.compile(r"\\f \+ \\fr \S+ \\ft (.*?)\\f\*", re.S)
HEADING = re.compile(r"\\(?:d|s1) .*")
STYLE = re.compile(r"\|[^\\]*|\\\+?(?:w|add|nd|wj|tl)[ *]")
VERSE_OR_PARAGRAPH = re.compile(r"\\v \d+|\\[a-z]+\d*")


def read_words(source: str) -> list[str]:
	"""Every verse, paragraph and line end counts as a space, and the marker of a style as nothing."""
	return VERSE_OR_PARAGRAPH.sub(" ", STYLE.sub("", NOTE.sub("", source))).split()


def read_note(source: str) -> str:
	return " ".join(STYLE.sub("", source).split())


def read_html_words(chapter: str) -> list[str]:
	text = re.sub(r'<a class="n".*?</a>', "", chapter.partition("<aside>")[0])
	text = re.sub(r"<sup>\d+</sup>|</?(?:p|h\d)[^>]*>", " ", text)
	return html.unescape(re.sub(r"<[^>]*>", "", text)).split()


class TestKingJamesVersion(UnitTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		with zipfile.ZipFile(KJV) as file:
			names = sorted(name for name in file.namelist() if name.endswith(".usfm"))
			cls.sources = [file.read(name) for name in names]
		cls.books = [convert(source) for source in cls.sources]
		# The source of each chapter, without its number, beside its HTML.
		cls.chapters = [
			(f"{book.code}.{number}", chapter_source, book.chapters[number])
			for source, book in zip(cls.sources, cls.books, strict=True)
			for number, chapter_source in enumerate(re.split(r"\\c \d+", source.decode())[1:], start=1)
		]
		cls.search_texts = [(name, get_search_text(chapter)) for name, _source, chapter in cls.chapters]

	def test_every_book_and_chapter_is_there(self):
		self.assertEqual(len(self.books), 66)
		self.assertEqual(sum(len(book.chapters) for book in self.books), 1189)
		self.assertEqual(sum(len(get_verses(chapter)) for _name, _source, chapter in self.chapters), 31102)
		self.assertEqual([book.code for book in self.books if book.unknown], [])

		john = next(book for book in self.books if book.code == "JHN")
		self.assertEqual((john.name, john.short_name), ("John", "Jhn"))

	def test_every_letter_of_the_file_is_in_the_result(self):
		for book in self.books:
			with self.subTest(book=book.code):
				self.assertTrue(book.source_letters)
				self.assertEqual(book.source_letters, book.result_letters)

	def test_no_word_is_lost_changed_or_joined(self):
		"""Not in a chapter, not in the words of its verses and not in its notes."""
		for name, source, chapter in self.chapters:
			with self.subTest(chapter=name):
				self.assertEqual(read_html_words(chapter), read_words(source))
				verses = " ".join(get_verses(chapter).values())
				self.assertEqual(verses.split(), read_words(HEADING.sub("", source)))

				notes = re.findall(r'<p id="n\d+">(.*?)</p>', chapter)
				self.assertEqual(
					[html.unescape(note) for note in notes],
					[read_note(note) for note in NOTE.findall(source)],
				)

	def test_known_searches(self):
		found = search(self.search_texts, "In the beginning")
		self.assertEqual(len(found), 17)
		self.assertIn(("JHN.1", "1"), found)
		self.assertEqual(len(search(self.search_texts, "LORD")), 6748)

	def test_every_passage_that_comes_with_the_app_has_its_words(self):
		"""The readings of the plans and the verses to start learning with."""
		verses = {name: get_verses(chapter) for name, _source, chapter in self.chapters}
		passages = set(json.loads((APP / "library" / "memory_verses.json").read_text()))
		for file in (APP / "plans").glob("*.json"):
			passages |= {
				passage for day in json.loads(file.read_text())["readings"] for passage in day.split()
			}

		for text in sorted(passages):
			with self.subTest(text):
				passage = read_passage(text)
				first = verses.get(f"{passage.book}.{passage.chapter}", {})
				last = verses.get(f"{passage.book}.{passage.last_chapter}", {})
				self.assertTrue(first and last)
				if passage.verse:
					self.assertTrue(first.get(str(passage.verse)) and last.get(str(passage.last_verse)))
