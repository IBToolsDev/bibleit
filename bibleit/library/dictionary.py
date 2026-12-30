# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The Aquifer Open Bible Dictionary: articles on people, places and things of the Bible.

The zip holds JSON files with a list of articles: title, HTML, and the passages where the article helps. A passage
is written as two numbers such as 43003016, John 3:16. `study.py` says what we make of them.
"""

import json
import re
import zipfile
from collections import Counter
from pathlib import Path
from xml.etree.ElementTree import Element

from bibleit.library.search import fold
from bibleit.library.study import TAGS, HTMLReader, link_article, link_passage, list_chapters, write_html
from bibleit.passages import BOOKS, Passage, read_passage, write_passage

# The file has "Genesis 20:1", a dash and "18" as two links to one passage.
SPLIT_LINK = re.compile(r'(<a href="[^"]+">)([^<]*)</a>([\u2013-])\1')


def convert(path: Path) -> tuple[dict[str, str], dict[str, dict], Counter]:
	"""The part of each chapter, the articles by name, and how many articles, passages and
	left out passages and links there are."""
	with zipfile.ZipFile(path) as archive:
		names = sorted(name for name in archive.namelist() if name.endswith(".content.json"))
		rows = [row for name in names for row in json.loads(archive.read(name))]
	known = {row["content_id"] for row in rows}
	counts = Counter(articles=len(rows))

	def get_tag(element: Element) -> str:
		if element.tag != "data":
			# A long article begins with links to its own headings. Only their words stay.
			counts["left out"] += "href" in element.attrib
			return get_plain_tag(element)
		if element.get("class") == "resource-ref":
			name = element.get("data-content-id")
			tag = link_article(name) if name in known else ""
		else:
			tag = link_passage(read_place(element.get("data-start-ref"), element.get("data-end-ref")))
		counts["left out"] += not tag
		return tag

	articles, places = {}, []
	for row in rows:
		found = [read_place(place["start_ref"], place["end_ref"]) for place in row["associations"]["passage"]]
		passages = [passage for passage in found if passage]
		counts["passages"] += len(passages)
		counts["left out"] += len(found) - len(passages)
		places.append((row, passages))
		articles[row["content_id"]] = {"title": row["title"], "html": read_html(row, get_tag)}

	# Of two articles on the same passage, the one with fewer passages says more about it.
	places.sort(key=lambda place: len(place[1]))
	entries = [
		{"passage": passage, "title": row["title"], "article": row["content_id"]}
		for row, passages in places
		for passage in passages
	]
	return list_chapters(entries), articles, counts


def get_plain_tag(element: Element) -> str:
	if element.tag == "h1":
		return "h2"
	if element.tag == "ol" and element.get("start", "").isdecimal():
		return f'ol start="{int(element.get("start"))}"'
	return element.tag if element.tag in TAGS else ""


def read_html(row: dict, get_tag) -> str:
	"""The text of an article, without a heading that only has the words of its title."""
	body = HTMLReader(row["content"]).body
	first = body[0]
	if first.tag in ("h1", "h2", "h3") and get_words("".join(first.itertext())) == get_words(row["title"]):
		body.remove(first)
	if body.find("h2") is None:
		for heading in body.iter("h3"):
			heading.tag = "h2"
	return SPLIT_LINK.sub(r"\1\2\3", write_html(body, get_tag)).strip()


def get_words(title: str) -> list[str]:
	return sorted(fold(title).split())


def read_place(first: str, last: str) -> str | None:
	"""The passage from "43003016" to "43003018". None for one in two books, and for the books that the file numbers
	from 68 on, such as Tobit: they are not in our Bibles."""
	(book, chapter, verse), (last_book, last_chapter, last_verse) = (
		(int(place[:2]), int(place[2:5]), int(place[5:])) for place in (first, last)
	)
	if book != last_book or not 0 < book <= len(BOOKS):
		return None
	passage = write_passage(Passage(BOOKS[book - 1], chapter, verse, last_chapter, last_verse))
	return passage if read_passage(passage) else None
