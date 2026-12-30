# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The Bibles: their chapters for everyone who may read them, and new ones for whoever may add one."""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit

from bibleit.library import can_read, catalog
from bibleit.library.search import search_bible
from bibleit.library.words import get_words
from bibleit.passages import BOOKS, EXTRA_BOOKS, read_passage

MOST_PASSAGES = 20


@frappe.whitelist(allow_guest=True, methods=["GET"])  # nosemgrep: guest-whitelisted-method
@rate_limit(limit=1200, seconds=60)
def get_chapters(work: str, passage: str) -> dict:
	"""The HTML of one chapter ("JHN.3") or of each chapter of a book ("JHN"), and the version of the Bible."""
	check_can_read(work)

	if passage in BOOKS or passage in EXTRA_BOOKS:
		names = ["like", f"{work}/{passage}.%"]
	else:
		names = f"{work}/{passage}"
	parts = frappe.get_all(
		"Bit Part", {"work": work, "name": names}, ["name", "content"], order_by="position"
	)
	if not parts:
		frappe.throw(_("This Bible has no such chapter."), frappe.DoesNotExistError)

	return {
		"version": frappe.db.get_value("Bit Work", work, "version"),
		"chapters": {part.name.partition("/")[2]: part.content for part in parts},
	}


@frappe.whitelist(allow_guest=True, methods=["GET"])  # nosemgrep: guest-whitelisted-method
@rate_limit(limit=600, seconds=60)
def get_passages(work: str, passages: str) -> dict[str, str]:
	"""The words of up to 20 passages of verses, with a space between two of them. One that the Bible does not have
	is left out."""
	check_can_read(work)

	asked = {text: read_passage(text) for text in passages.split()[:MOST_PASSAGES]}
	asked = {text: passage for text, passage in asked.items() if passage and passage.verse}
	names = {
		f"{work}/{passage.book}.{chapter}"
		for passage in asked.values()
		for chapter in range(passage.chapter, passage.last_chapter + 1)
	}
	parts = frappe.get_all("Bit Part", {"work": work, "name": ["in", list(names)]}, ["name", "content"])

	chapters = {}
	for part in parts:
		book, _dot, number = part.name.partition("/")[2].partition(".")
		chapters.setdefault(book, {})[int(number)] = part.content
	words = {text: get_words(chapters.get(passage.book, {}), passage) for text, passage in asked.items()}
	return {text: found for text, found in words.items() if found}


@frappe.whitelist(allow_guest=True, methods=["GET"])  # nosemgrep: guest-whitelisted-method
@rate_limit(limit=120, seconds=60)
def search(
	work: str, question: str, together: bool | None = None, book: str | None = None, offset: int = 0
) -> dict:
	"""The verses of a Bible with these words. See `search_bible`."""
	check_can_read(work)
	return search_bible(work, question, together, book, max(offset, 0))


def check_can_read(work: str) -> None:
	if not can_read(work, frappe.session.user):
		frappe.throw(_("This Bible is not on this site."), frappe.DoesNotExistError)


@frappe.whitelist(methods=["GET"])
def get_catalog() -> list[dict]:
	"""Everything that the site can get, with `is_here` on those that it has."""
	frappe.has_permission("Bit Work", "create", throw=True)

	here = set(frappe.get_all("Bit Work", pluck="name"))
	return [{**bible, "is_here": bible["code"] in here} for bible in catalog.get_catalog()]


@frappe.whitelist(methods=["POST"])
def add_works(codes: str | list[str]) -> None:
	"""Add Bibles or the cross-references, from the catalog. One that is here already stays as it is, so a second tap does nothing."""
	frappe.has_permission("Bit Work", "create", throw=True)

	bibles = {bible.pop("code"): bible for bible in catalog.get_catalog()}
	for code in frappe.parse_json(codes):
		if code not in bibles:
			frappe.throw(_("There is no Bible with the code {0} to add.").format(code))
		if not frappe.db.exists("Bit Work", code):
			frappe.new_doc("Bit Work", **bibles[code]).insert(set_name=code)
			queue_load(code)


@frappe.whitelist(methods=["POST"])
def load_again(work: str) -> None:
	"""Load the text once more, after it failed or when the first load never came to its end."""
	frappe.get_doc("Bit Work", work).check_permission("write")
	queue_load(work)


def queue_load(work: str) -> None:
	frappe.enqueue("bibleit.library.importer.load_work", queue="long", enqueue_after_commit=True, work=work)
