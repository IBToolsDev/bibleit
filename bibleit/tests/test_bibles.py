# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The Bibles that come with the app, each from its zip to a search. A new one in the catalog needs its line in FOUND."""

import html
import json
import re
import zipfile
from pathlib import Path
from typing import NamedTuple

from frappe.tests import UnitTestCase

import bibleit
from bibleit.library.catalog import get_catalog, get_file
from bibleit.library.importer import describe_book
from bibleit.library.search import get_search_text, search
from bibleit.library.usfm import Book, convert
from bibleit.library.words import get_verses
from bibleit.passages import BOOKS, read_passage

APP = Path(bibleit.__file__).parent

# How many verses each Bible has, and in how many of them stand these words.
FOUND = {
	"kjv": (31102, {"In the beginning": 17, "LORD": 6748}),
	"bsb": (31086, {"In the beginning": 5, "LORD": 6674}),
}

# A second reader, for these files only. It shares no code with the converter.
NOTE = re.compile(r"\\f \+ \\fr \S+ \\ft (.*?)\\f\*", re.S)
HEADING = re.compile(r"\\(?:d|ms1|mr|s1|s2|r|qa) .*")
STYLE = re.compile(r"\|[^\\]*|\\\+?(?:w|add|nd|wj|tl|it)[ *]")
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


class Bible(NamedTuple):
	code: str
	books: list[Book]
	chapters: list[tuple[str, str, str]]
	"""The name of each chapter, its source without its number, and its HTML."""


def read_bible(code: str, source_id: str) -> Bible:
	with zipfile.ZipFile(get_file(source_id)) as file:
		sources = [file.read(name) for name in sorted(file.namelist()) if name.endswith(".usfm")]
	books = [convert(source) for source in sources]
	chapters = [
		(f"{book.code}.{number}", chapter_source, book.chapters[number])
		for source, book in zip(sources, books, strict=True)
		for number, chapter_source in enumerate(re.split(r"\\c \d+", source.decode())[1:], start=1)
	]
	return Bible(code, books, chapters)


class TestBibles(UnitTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.bibles = [
			read_bible(row["code"], row["source_id"]) for row in get_catalog() if row["kind"] == "Bible"
		]

	def test_every_book_chapter_and_verse_is_there(self):
		for bible in self.bibles:
			with self.subTest(bible=bible.code):
				self.assertEqual([book.code for book in bible.books], BOOKS)
				self.assertEqual(sum(len(book.chapters) for book in bible.books), 1189)
				verses = sum(len(get_verses(chapter)) for _name, _source, chapter in bible.chapters)
				self.assertEqual(verses, FOUND[bible.code][0])
				self.assertEqual([book.code for book in bible.books if book.unknown], [])
				self.assertEqual(bible.books[BOOKS.index("JHN")].name, "John")

	def test_every_letter_of_the_file_is_in_the_result(self):
		for bible in self.bibles:
			for book in bible.books:
				with self.subTest(bible=bible.code, book=book.code):
					self.assertTrue(book.source_letters)
					self.assertEqual(book.source_letters, book.result_letters)

	def test_no_word_is_lost_changed_or_joined(self):
		"""Not in a chapter, not in the words of its verses and not in its notes."""
		for bible in self.bibles:
			for name, source, chapter in bible.chapters:
				with self.subTest(bible=bible.code, chapter=name):
					self.assertEqual(read_html_words(chapter), read_words(source))
					verses = " ".join(get_verses(chapter).values())
					self.assertEqual(verses.split(), read_words(HEADING.sub("", source)))

					notes = re.findall(r'<p id="n\d+">(.*?)</p>', chapter)
					self.assertEqual(
						[html.unescape(note) for note in notes],
						[read_note(note) for note in NOTE.findall(source)],
					)

	def test_the_numbers_of_hebrew_and_greek_words_do_not_change_the_html(self):
		for bible in self.bibles:
			for name, source, chapter in bible.chapters:
				with self.subTest(bible=bible.code, chapter=name):
					plain = re.sub(r"\\\+?w |\|[^\\]*\\\+?w\*", "", source)
					[converted] = convert(f"\\id GEN\n\\c 1{plain}").chapters.values()
					self.assertEqual(converted, chapter)

	def test_known_searches(self):
		for bible in self.bibles:
			texts = [(name, get_search_text(chapter)) for name, _source, chapter in bible.chapters]
			for words, count in FOUND[bible.code][1].items():
				with self.subTest(bible=bible.code, words=words):
					self.assertEqual(len(search(texts, words)), count)
			with self.subTest(bible=bible.code):
				self.assertIn(("JHN.1", "1"), search(texts, "In the beginning"))

	def test_every_bible_has_the_numbers_of_the_kjv(self):
		"""Notes, plans, memory verses and related passages have one number for every Bible."""
		kjv, *others = [
			{book.code: describe_book(book)["last_verses"] for book in bible.books} for bible in self.bibles
		]
		for bible, last_verses in zip(self.bibles[1:], others, strict=True):
			with self.subTest(bible=bible.code):
				self.assertEqual(
					last_verses,
					kjv,
					"This Bible counts its verses in another way than the KJV. Before it can come with the app, "
					"the app needs a way to carry a passage from one numbering to the other.",
				)

	def test_every_passage_that_comes_with_the_app_has_its_words(self):
		"""The readings of the plans and the verses to start learning with."""
		passages = set(json.loads((APP / "library" / "memory_verses.json").read_text()))
		for file in (APP / "plans").glob("*.json"):
			passages |= {
				passage for day in json.loads(file.read_text())["readings"] for passage in day.split()
			}

		for bible in self.bibles:
			verses = {name: get_verses(chapter) for name, _source, chapter in bible.chapters}
			for text in sorted(passages):
				with self.subTest(bible=bible.code, passage=text):
					passage = read_passage(text)
					first = verses.get(f"{passage.book}.{passage.chapter}", {})
					last = verses.get(f"{passage.book}.{passage.last_chapter}", {})
					self.assertTrue(first and last)
					if passage.verse:
						self.assertTrue(first.get(str(passage.verse)) and last.get(str(passage.last_verse)))
