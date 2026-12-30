# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""What the study notes and the dictionary have in common: the HTML that we write from their files, and the list of
each chapter.

The part of a chapter is JSON, a list with the shortest passage first. An entry is a note, `{"passage": "JHN.3.16",
"html": "..."}`, or an article to open, `{"passage": "GEN.2.18-25", "title": "Biblical Marriage", "article":
"BiblicalMarriage"}`. The part of an article is `{"title": "...", "html": "..."}`.
"""

import json
from collections import defaultdict
from collections.abc import Callable, Iterable
from html import escape
from html.parser import HTMLParser
from xml.etree.ElementTree import Element, TreeBuilder

from bibleit.passages import BOOKS, Passage, read_passage

# Everything else in a file gives its words only. sup and sub keep "8 1/3 miles" from being 81/3.
TAGS = "p h2 h3 ul ol li em strong sup sub table tbody tr th td blockquote br".split()
EMPTY_TAGS = ("br", "td", "th")


class HTMLReader(HTMLParser):
	"""Makes a tree of a piece of HTML."""

	def __init__(self, content: str):
		super().__init__()
		self.tree = TreeBuilder()
		self.tree.start("body", {})
		self.feed(content)
		self.close()
		self.tree.end("body")
		self.body = self.tree.close()

	def handle_starttag(self, tag, attributes):
		self.tree.start(tag, dict(attributes))
		if tag in ("br", "col"):
			self.tree.end(tag)

	def handle_endtag(self, tag):
		self.tree.end(tag)

	def handle_data(self, data):
		self.tree.data(data)


def write_html(element: Element, get_tag: Callable[[Element], str]) -> str:
	"""*element* as HTML. `get_tag` gives the tag of ours for an element, such as "em" or 'a href="/read/JHN.3"', or
	"" when only its words stay."""
	inner = escape(element.text or "", quote=False)
	for child in element:
		inner += write_html(child, get_tag) + escape(child.tail or "", quote=False)

	tag = get_tag(element)
	name = tag.partition(" ")[0]
	if not name or not (inner.strip() or name in EMPTY_TAGS):
		return inner
	return "<br>" if name == "br" else f"<{tag}>{inner}</{name}>"


def link_passage(passage: str | None) -> str:
	"""The tag of a link to a passage, "" for None."""
	return f'a href="/read/{passage}"' if passage else ""


def link_article(name: str) -> str:
	return f'a data-article="{escape(name)}"'


def list_chapters(entries: Iterable[dict]) -> dict[str, str]:
	"""The part of each chapter ("JHN.3") in the order of the Bible. An entry stands in every chapter that its
	passage touches. Those with passages of equal length keep their order."""
	placed = [(read_passage(entry["passage"]), entry) for entry in entries]
	# A passage can go on in the next chapter, so its length needs the last verse of a chapter: the highest one here.
	last_verses = defaultdict(int)
	for (book, chapter, verse, last_chapter, last_verse), _entry in placed:
		last_verses[book, chapter] = max(last_verses[book, chapter], verse)
		last_verses[book, last_chapter] = max(last_verses[book, last_chapter], last_verse)

	def get_length(row: tuple[Passage, dict]) -> int:
		book, chapter, verse, last_chapter, last_verse = row[0]
		return sum(last_verses[book, number] for number in range(chapter, last_chapter)) + last_verse - verse

	chapters = defaultdict(list)
	for passage, entry in sorted(placed, key=get_length):
		for chapter in range(passage.chapter, passage.last_chapter + 1):
			chapters[BOOKS.index(passage.book), chapter].append(entry)
	return {
		f"{BOOKS[book]}.{chapter}": write_json(chapters[book, chapter]) for book, chapter in sorted(chapters)
	}


def write_json(value: list | dict) -> str:
	return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
