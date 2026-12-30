# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""Load a Bible, or what helps with it, into the database, in one step or not at all."""

import zipfile
from collections.abc import Iterable
from pathlib import Path
from typing import NamedTuple

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now

from bibleit.library import cross_references, dictionary, study_notes
from bibleit.library.catalog import get_file
from bibleit.library.search import fold, get_search_text
from bibleit.library.study import write_json
from bibleit.library.usfm import Book, convert
from bibleit.library.words import get_verses


class Text(NamedTuple):
	"""What a file holds: a row of passage, content and words for the search for each chapter and each article."""

	parts: Iterable[tuple[str, str, str]]
	books: list[dict]
	report: str


def load_work(work: str) -> None:
	"""Background job: put the text from the file in the place of the old one. A second run gives the same rows."""
	if not frappe.db.exists("Bit Work", work):
		return

	doc = frappe.get_doc("Bit Work", work)
	doc.db_set({"status": "Getting", "reason": None}, notify=True, commit=True)
	try:
		store(doc, READERS[doc.kind](get_file(doc.source_id)))
	except Exception:
		frappe.db.rollback()
		frappe.log_error(
			"The text of a Bible could not be loaded", reference_doctype="Bit Work", reference_name=work
		)
		reason = _("Something went wrong while the text was loaded. The Error Log says what it was.")
		doc.db_set({"status": "Failed", "reason": reason}, notify=True, commit=True)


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
	"""The titles are the words for the search."""
	chapters, articles, counts = dictionary.convert(path)
	report = _("Articles: {0}, passages: {1}, passages and links left out: {2}").format(
		f"{counts['articles']:,}", f"{counts['passages']:,}", f"{counts['left out']:,}"
	)
	parts = [(passage, content, "") for passage, content in chapters.items()]
	parts += [
		(f"article.{name}", write_json(article), fold(article["title"])) for name, article in articles.items()
	]
	return Text(parts, [], report)


def read_bible(path: Path) -> Text:
	return get_text(read_books(path))


READERS = {
	"Bible": read_bible,
	"Cross-references": read_cross_references,
	"Study notes": read_study_notes,
	"Dictionary": read_dictionary,
}


def read_books(path: Path) -> list[Book]:
	"""The books in the order of the file. Front matter has no chapter and is left out."""
	with zipfile.ZipFile(path) as file:
		names = sorted(name for name in file.namelist() if name.endswith(".usfm"))
		books = [convert(file.read(name)) for name in names]

	books = [book for book in books if book.chapters]
	if not books:
		raise ValueError(f"{path.name} has no chapter.")
	return books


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

	# The lock lets a second load of the same work wait, and finds out whether somebody has deleted it.
	version = frappe.db.get_value("Bit Work", work.name, "version", for_update=True)
	if version is None:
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

	values = {"status": "Ready", "version": version + 1, "books": frappe.as_json(text.books, indent=None)}
	work.db_set({**values, "report": text.report}, notify=True, commit=True)


def describe_book(book: Book) -> dict:
	"""What a reader needs to know about a book before it opens a chapter."""
	return {
		"code": book.code,
		"name": book.name,
		"short_name": book.short_name,
		"chapter_label": book.chapter_label,
		"last_verses": {
			number: max(last for _first, last in get_spans(html)) for number, html in book.chapters.items()
		},
	}


def get_spans(chapter_html: str) -> list[tuple[int, int]]:
	"""The first and the last number of each verse. They differ in a joined verse, such as "29-30"."""
	verses = [verse.partition("-") for verse in get_verses(chapter_html)]
	return [(int(first), int(last or first)) for first, _dash, last in verses]
