# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""Load a Bible, or what helps with it, into the database, in one step or not at all."""

import re
import zipfile
import zlib
from collections.abc import Iterable
from functools import cache
from hashlib import sha256
from pathlib import Path, PurePath
from typing import NamedTuple
from urllib.parse import quote, urlsplit

import frappe
import requests
from frappe import _
from frappe.model.document import Document
from frappe.utils import now

from bibleit.library import cross_references, dictionary, interlinear, strongs, study_notes, topics
from bibleit.library.catalog import get_file
from bibleit.library.search import fold, get_search_text
from bibleit.library.study import write_json
from bibleit.library.usfm import Book, convert
from bibleit.library.words import get_verses
from bibleit.passages import BOOKS, EXTRA_BOOKS

# Several times what a Bible has with the tags of its words. More fills the memory of a small server.
MOST_BYTES = 100 * 1024**2
# English Bibles differ from the KJV in a few chapters, such as 3 John. One with the numbers of the Hebrew text
# differs in about 100.
MOST_OTHER_CHAPTERS = 10


class FileError(Exception):
	"""What is wrong with a file, in words for whoever attached it."""


class Text(NamedTuple):
	"""What a file holds: a row of passage, content and words for the search for each chapter and each article."""

	parts: Iterable[tuple[str, str, str]]
	books: list[dict]
	report: str


def queue_load(work: str) -> None:
	frappe.enqueue(load_work, queue="long", enqueue_after_commit=True, work=work)


def load_work(work: str) -> None:
	"""Background job: put the text from the file in the place of the old one. A second run gives the same rows."""
	if not frappe.db.exists("Bit Work", work):
		return

	doc = frappe.get_doc("Bit Work", work)
	doc.db_set({"status": "Getting", "reason": None}, notify=True, commit=True)
	try:
		store(doc, read_text(doc))
	except FileError as error:
		doc.db_set({"status": "Failed", "reason": str(error)}, notify=True, commit=True)
	except Exception:
		frappe.db.rollback()
		frappe.log_error(
			"The text of a Bible could not be loaded", reference_doctype="Bit Work", reference_name=work
		)
		reason = _("Something went wrong while the text was loaded. The Error Log says what it was.")
		doc.db_set({"status": "Failed", "reason": reason}, notify=True, commit=True)


def read_text(work: Document) -> Text:
	if work.file:
		return read_own_bible(work.file)
	if work.source_id in interlinear.FILES:
		return read_interlinear(work.source_id)
	return READERS[work.kind](get_file(work.source_id))


def read_cross_references(path: Path) -> Text:
	chapters, counts = cross_references.convert(path)
	report = _("Related passages: {0}, left out: {1}").format(
		f"{counts['kept']:,}", f"{counts['left out']:,}"
	)
	return Text([(passage, content, "") for passage, content in chapters.items()], [], report)


def read_study_notes(path: Path) -> Text:
	chapters, articles, counts = study_notes.convert(path)
	report = _("Notes: {0}, articles: {1}, links left out: {2}").format(
		f"{counts['notes']:,}", f"{counts['articles']:,}", f"{counts['left out']:,}"
	)
	parts = [(passage, content, "") for passage, content in chapters.items()]
	parts += [(f"article.{name}", write_json(article), "") for name, article in articles.items()]
	return Text(parts, [], report)


def read_dictionary(path: Path) -> Text:
	chapters, articles, counts = dictionary.convert(path)
	report = _("Articles: {0}, passages: {1}, passages and links left out: {2}").format(
		f"{counts['articles']:,}", f"{counts['passages']:,}", f"{counts['left out']:,}"
	)
	parts = [(passage, content, "") for passage, content in chapters.items()]
	return Text(parts + get_titled_parts(articles), [], report)


def read_topics(path: Path) -> Text:
	found, counts = topics.convert(path)
	report = _("Topics: {0}, passages: {1}, topics and passages left out: {2}").format(
		f"{counts['topics']:,}", f"{counts['passages']:,}", f"{counts['left out']:,}"
	)
	return Text(get_titled_parts(found), [], report)


def get_titled_parts(articles: dict[str, dict]) -> list[tuple[str, str, str]]:
	"""Articles that a person finds by the title."""
	return [
		(f"article.{name}", write_json(article), fold(article["title"])) for name, article in articles.items()
	]


def read_words(path: Path) -> Text:
	"""*path* is the Bible that has the numbers. The dictionaries lie beside it."""
	chapters, entries, counts = strongs.convert(read_books(path))
	report = _("Words with a number: {0}, entries: {1}, left out: {2}").format(
		f"{counts['words']:,}", f"{counts['entries']:,}", f"{counts['left out']:,}"
	)
	parts = [(passage, content, "") for passage, content in chapters.items()]
	parts += [(f"article.{number}", write_json(entry), "") for number, entry in entries.items()]
	return Text(parts, [], report)


def read_interlinear(source_id: str) -> Text:
	"""One file after the other, because all of them together would fill the memory of a small server."""
	files = (
		download(f"{interlinear.ADDRESS}/{quote(path)}", checksum)
		for path, checksum in interlinear.FILES[source_id]
	)
	chapters, forms, counts = interlinear.convert(next(files), files, strongs.read_entries())
	report = _("Verses: {0}, words: {1}").format(f"{counts['verses']:,}", f"{counts['words']:,}")
	parts = [(passage, content, "") for passage, content in chapters.items()]
	return Text([*parts, ("article.forms", write_json(forms), "")], [], report)


def download(address: str, checksum: str) -> str:
	message = _("The text did not come from {0}. Look whether the server has internet, and try again.")
	message = message.format(urlsplit(address).hostname)
	try:
		content = requests.get(address, timeout=60).content
	except requests.RequestException as error:
		raise FileError(message) from error
	if sha256(content).hexdigest() != checksum:
		raise FileError(message)
	return content.decode("utf-8-sig")


def read_bible(path: Path) -> Text:
	return get_text(read_books(path))


READERS = {
	"Bible": read_bible,
	"Cross-references": read_cross_references,
	"Study notes": read_study_notes,
	"Dictionary": read_dictionary,
	"Topics": read_topics,
	"Words": read_words,
}


def read_own_bible(file_url: str) -> Text:
	"""A Bible that a church brings itself. Notes, plans and related passages have the verse numbers of the KJV, so
	one with other numbers cannot come."""
	path = Path(frappe.get_doc("File", {"file_url": file_url}).get_full_path())
	text = get_text(read_books(path))
	others = find_other_numbers(text.books)
	if len(others) > MOST_OTHER_CHAPTERS:
		message = _(
			"This Bible counts its verses in another way than the King James Version, for example in {0}. Bibleit cannot read such a Bible yet."
		)
		raise FileError(message.format(others[0]))
	if not others:
		return text

	report = _("Chapters that end with another verse than in the King James Version: {0}")
	return text._replace(report=f"{text.report}\n{report.format(', '.join(others))}")


def find_other_numbers(books: list[dict]) -> list[str]:
	"""The chapters, such as "Psalms 3", that end with another verse than in the KJV, or that it does not have."""
	kjv = get_kjv_verses()
	return [
		f"{book['name']} {number}"
		for book in books
		if book["code"] in kjv
		for number, last in book["last_verses"].items()
		if kjv[book["code"]].get(number) != last
	]


@cache
def get_kjv_verses() -> dict[str, dict[int, int]]:
	"""The last verse of each chapter, by the code of its book."""
	return {
		book["code"]: book["last_verses"] for book in map(describe_book, read_books(get_file("eng-kjv2006")))
	}


def read_books(path: Path) -> list[Book]:
	"""The books of a zip in the order of its files, or in that of the Bible when their names have no numbers. What
	has no chapter, such as a foreword, is left out, and so is a book that is no part of a Bible."""
	files = read_files(path)
	books = [book for name, content in files for book in convert_file(name, content)]
	books = [book for book in books if book.chapters and book.code in BOOKS + EXTRA_BOOKS]
	if not books:
		raise FileError(_("No file in the zip has a chapter in USFM. Such a file ends with .usfm or .sfm."))

	codes = [book.code for book in books]
	if twice := next((code for code in codes if codes.count(code) > 1), None):
		raise FileError(_("The zip has the book {0} twice.").format(twice))
	numbers = [get_number(name) for name, _content in files]
	if None in numbers or len(set(numbers)) < len(numbers):
		books.sort(key=lambda book: (BOOKS + EXTRA_BOOKS).index(book.code))
	return books


def read_files(path: Path) -> list[tuple[str, bytes]]:
	try:
		with zipfile.ZipFile(path) as file:
			# A Mac adds a second, hidden file to each one.
			names = [name for name in file.namelist() if not PurePath(name).name.startswith(".")]
			names = [name for name in names if name.lower().endswith((".usfm", ".sfm"))]
			names.sort(key=lambda name: (get_number(name) or 0, name))
			if sum(file.getinfo(name).file_size for name in names) > MOST_BYTES:
				raise FileError(_("The files in the zip have more than 100 MB."))
			return [(name, file.read(name)) for name in names]
	except (zipfile.BadZipFile, zlib.error, RuntimeError) as error:
		raise FileError(_("The file is no zip, or it is damaged or has a password.")) from error


def get_number(name: str) -> int | None:
	"""The number that a file begins with, such as 41 for "NT/41-MAT.usfm"."""
	number = re.match(r"\d+", PurePath(name).name)
	return int(number[0]) if number else None


def convert_file(name: str, content: bytes) -> list[Book]:
	"""By the standard a file has one book, but some programs write the whole Bible into one. Then the mark that a
	file begins with (BOM) can stand before each book."""
	try:
		return [convert(book) for book in re.split(rb"(?:\xef\xbb\xbf)?(?=\\id\s)", content)]
	except ValueError as error:
		message = _(
			"{0} is no book in USFM that Bibleit can read. It needs UTF-8, and \\id with the code of the book."
		)
		raise FileError(message.format(name)) from error


def get_text(books: list[Book]) -> Text:
	table = [describe_book(book) for book in books]
	chapters = [(f"{book.code}.{number}", html) for book in books for number, html in book.chapters.items()]
	# A Bible can leave out a number, so the last verses do not say how many there are.
	verses = sum(last - first + 1 for _passage, html in chapters for first, last in get_spans(html))
	report = _("Books: {0}, chapters: {1}, verses: {2}").format(
		len(books), f"{len(chapters):,}", f"{verses:,}"
	)
	return Text(((passage, html, get_search_text(html)) for passage, html in chapters), table, report)


def store(work: Document, text: Text) -> None:
	"""One transaction: until its end everyone reads the old text."""
	# Two loads at once would each lock the place where the other one writes. So the second one waits here.
	frappe.db.get_value("DocType", "Bit Part", "name", for_update=True)

	# The lock lets a second load of the same work wait, and finds out whether somebody has deleted it or brought
	# another file, which has a load of its own.
	known = frappe.db.get_value("Bit Work", work.name, ["version", "file"], as_dict=True, for_update=True)
	if not known or known.file != work.file:
		return

	fields = ["name", "work", "position", "content", "search_text"]
	fields += ["owner", "modified_by", "creation", "modified"]
	stamp = (frappe.session.user, frappe.session.user, now(), now())

	frappe.db.delete("Bit Part", {"work": work.name})
	rows = (
		(f"{work.name}/{passage}", work.name, position, content, words, *stamp)
		for position, (passage, content, words) in enumerate(text.parts, start=1)
	)
	# 1,000 rows at once, Frappe's default, can be more than MariaDB takes in one packet.
	frappe.db.bulk_insert("Bit Part", fields, rows, chunk_size=200)

	values = {
		"status": "Ready",
		"version": known.version + 1,
		"books": frappe.as_json(text.books, indent=None),
	}
	work.db_set({**values, "report": text.report}, notify=True, commit=True)


def describe_book(book: Book) -> dict:
	"""What a reader needs to know about a book before it opens a chapter."""
	name = book.name or book.code
	last_verses = {}
	for number, html in book.chapters.items():
		spans = get_spans(html)
		if not spans:
			raise FileError(_("{0} has no verses.").format(f"{name} {number}"))
		last_verses[number] = max(last for _first, last in spans)

	return {
		"code": book.code,
		"name": name,
		"short_name": book.short_name,
		"chapter_label": book.chapter_label,
		"last_verses": last_verses,
	}


def get_spans(chapter_html: str) -> list[tuple[int, int]]:
	"""The first and the last number of each verse. They differ in a joined verse, such as "29-30"."""
	verses = [verse.partition("-") for verse in get_verses(chapter_html)]
	return [(int(first), int(last or first)) for first, _dash, last in verses]
