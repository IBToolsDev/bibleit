# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The Bibles and the study helps: their chapters, articles and topics for everyone who may read them, and new
ones for whoever may add one."""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit

from bibleit.library import can_read, catalog
from bibleit.library.importer import queue_load
from bibleit.library.search import fold, search_bible
from bibleit.library.words import get_words
from bibleit.passages import BOOKS, EXTRA_BOOKS, read_passage

MOST_PASSAGES = 20
MOST_HELPS = 10
MOST_TOPICS = 5
MOST_ARTICLES = 8


@frappe.whitelist(allow_guest=True, methods=["GET"])  # nosemgrep: guest-whitelisted-method
@rate_limit(limit=1200, seconds=60)
def get_chapters(work: str, passage: str) -> dict:
	"""One chapter ("JHN.3"), each chapter of a book with its introduction ("JHN") or an article or a topic
	("article.TheWorld"), and the version of the work. A chapter of a Bible is HTML, and everything else JSON."""
	check_can_read(work)

	found = find_chapters(work, passage)
	if not found["chapters"]:
		frappe.throw(_("This Bible has no such chapter."), frappe.DoesNotExistError)
	return found


@frappe.whitelist(allow_guest=True, methods=["GET"])  # nosemgrep: guest-whitelisted-method
@rate_limit(limit=1200, seconds=60)
def get_helps(works: str, book: str) -> dict[str, dict]:
	"""What helps with a book, each work as `get_chapters` gives it. They come in one answer and have a limit of their
	own, so that they never use up the chapters of the Bible for everyone in a church."""
	codes = [work for work in works.split()[:MOST_HELPS] if can_read(work, frappe.session.user)]
	return {work: find_chapters(work, book) for work in codes}


def find_chapters(work: str, passage: str) -> dict:
	names = [["name", "=", f"{work}/{passage}"]]
	if passage in BOOKS or passage in EXTRA_BOOKS:
		names = [["name", "like", f"{work}/{passage}.%"], ["name", "=", f"{work}/article.{passage}"]]
	parts = frappe.get_all(
		"Bit Part", {"work": work}, ["name", "content"], or_filters=names, order_by="position"
	)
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
	if frappe.db.get_value("Bit Work", work, "kind") != "Bible":
		frappe.throw(_("This Bible is not on this site."), frappe.DoesNotExistError)
	return search_bible(work, question, together, book, max(offset, 0))


@frappe.whitelist(allow_guest=True, methods=["GET"])  # nosemgrep: guest-whitelisted-method
@rate_limit(limit=600, seconds=60)
def find_articles(question: str) -> list[dict[str, str]]:
	"""Up to 5 topics and 8 articles of a dictionary whose title starts with these words. The topic with exactly these
	words comes first and then the most used ones (`topics.convert`). The articles stand in the order of the alphabet."""
	words = fold(question)
	return [
		# No name of a topic has an apostrophe.
		*find_titles("Topics", words.replace("'", ""), "position", MOST_TOPICS),
		*find_titles("Dictionary", words, "search_text", MOST_ARTICLES),
	]


def find_titles(kind: str, words: str, order: str, most: int) -> list[dict[str, str]]:
	"""The one with exactly these words, then the others in this order."""
	if len(words) < 2:
		return []

	works = frappe.get_all("Bit Work", {"kind": kind}, pluck="name")
	works = [work for work in works if can_read(work, frappe.session.user)]
	if not works:
		return []

	part = frappe.qb.DocType("Bit Part")
	parts = (
		frappe.qb.from_(part)
		.select(part.name, part.work, part.content)
		.where(part.work.isin(works) & part.search_text.like(f"{words}%"))
		.orderby(part.search_text == words, order=frappe.qb.desc)
		.orderby(part[order], part.position)
		.limit(most)
		.run(as_dict=True)
	)
	return [
		{
			"work": part.work,
			"article": part.name.partition("/article.")[2],
			"title": frappe.parse_json(part.content)["title"],
		}
		for part in parts
	]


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
	"""Add works from the catalog. One that is here already stays as it is, so a second tap does nothing."""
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
