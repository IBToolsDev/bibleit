# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The Tyndale Open Study Notes: a note on a passage, an article on a theme or a person, and the introduction of each
book.

The zip holds an XML file for each of these, with `<item name="..."><title/><refs/><body/></item>` in it. Its
`_classes.txt` says what the classes of the paragraphs and spans mean. `study.py` says what we make of them.
"""

import re
import zipfile
from collections import Counter
from collections.abc import Callable, Iterator
from pathlib import Path
from xml.etree import ElementTree
from xml.etree.ElementTree import Element

from bibleit.library.study import link_article, link_passage, list_chapters, write_html
from bibleit.passages import BOOKS, read_passage

SOURCE_BOOKS = (
	"Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Ezra Neh Esth Job Ps Pr Eccl Song "
	"Isa Jer Lam Ezek Dan Hos Joel Amos Obad Jon Mic Nah Hab Zeph Hagg Zech Mal "
	"Matt Mark Luke John Acts Rom 1Cor 2Cor Gal Eph Phil Col 1Thes 2Thes 1Tim 2Tim Titus Phlm "
	"Heb Jas 1Pet 2Pet 1Jn 2Jn 3Jn Jude Rev"
).split()
BOOK_CODES = dict(zip(SOURCE_BOOKS, BOOKS, strict=True))

# Classes that do not stand here give a plain paragraph, or only their words.
PARAGRAPHS = {
	**dict.fromkeys(["intro-h1", "profile-h1", "theme-h2", "profile-refs-title", "theme-refs-title"], "h2"),
	**dict.fromkeys(["intro-extract", "intro-poetry-1-sp", "intro-poetry-2"], "blockquote"),
}
SPANS = {
	**dict.fromkeys(["ital", "sc-ital", "hebrew", "greek", "aramaic", "latin"], "em"),
	**dict.fromkeys(["sn-excerpt", "sn-excerpt-sc"], "em"),
	# The name of God stands in small capitals, as in a Bible. A note can be about just this.
	"divine-name": 'span class="nd"',
	**dict.fromkeys(["divine-name-ital", "sn-excerpt-divine-name"], 'em class="nd"'),
	**dict.fromkeys(["bold", "bold-sc", "bold-era", "ital-bold"], "strong"),
	**dict.fromkeys(["intro-h2", "intro-h2-sc", "intro-h2-era"], "strong"),
	"sup": "sup",
	"sub": "sub",
}
ARTICLE_LINK = re.compile(r"\?item=(.+)_(BookIntro|Profile|ThemeNote)_\w+")


class Tree(ElementTree.TreeBuilder):
	def doctype(self, *_declaration):
		raise ValueError("A file with a DOCTYPE can point to other files, so it is not read.")


def convert(path: Path) -> tuple[dict[str, str], dict[str, dict], Counter]:
	"""The part of each chapter, the articles by name, and how many notes, articles and links left out there are."""
	with zipfile.ZipFile(path) as archive:
		notes, themes, profiles, introductions = (
			list(read_items(archive, name)) for name in ("StudyNotes", "ThemeNotes", "Profiles", "BookIntros")
		)
	names = {item.get("name"): item.get("name") for item in themes + profiles}
	names |= {item.get("name"): read_reference(item.findtext("refs"))[:3] for item in introductions}
	counts = Counter()

	def get_tag(element: Element) -> str:
		if element.tag == "a":
			tag = get_link(element.get("href"), names)
			counts["left out"] += not tag
			return tag
		if element.tag == "p":
			return PARAGRAPHS.get(element.get("class"), "p")
		return SPANS.get(element.get("class"), "")

	entries = [entry for item in notes for entry in read_note(item, get_tag)]
	articles = {}
	for item in themes + profiles:
		article = articles[item.get("name")] = read_article(item, get_tag)
		passage = read_reference(item.findtext("refs"))
		entries.append({"passage": passage, "title": article["title"], "article": item.get("name")})
	for item in introductions:
		code = names[item.get("name")]
		title = get_introduction_title(code, item.findtext("title"))
		articles[code] = {"title": title, "html": write_body(item.find("body"), get_tag)}

	counts |= {"notes": len(notes), "articles": len(articles)}
	return list_chapters(entries), articles, counts


def read_items(archive: zipfile.ZipFile, name: str) -> Iterator[Element]:
	content = archive.read(f"Tyndale Open Study Notes/{name}.xml")
	yield from ElementTree.fromstring(content, parser=ElementTree.XMLParser(target=Tree()))


def read_reference(text: str) -> str | None:
	""" "John.3.16-18" is "JHN.3.16-18"."""
	book, _dot, rest = text.partition(".")
	passage = f"{BOOK_CODES.get(book)}.{rest}"
	return passage if read_passage(passage) else None


def get_link(address: str, names: dict[str, str]) -> str:
	if address.startswith("?bref="):
		return link_passage(read_reference(address.removeprefix("?bref=")))
	match = ARTICLE_LINK.fullmatch(address)
	if not match:
		return ""
	name, kind = match.groups()
	if kind == "BookIntro":
		# The file writes both "Exod_BookIntro" and "ExodIntro_BookIntro".
		name = name.removesuffix("Intro") + "Intro"
	return link_article(names[name]) if name in names else ""


def read_note(item: Element, get_tag: Callable[[Element], str]) -> list[dict]:
	"""A note begins with the passage that it is printed for, or with two, as in "6:10-11 // 24:33-34". It becomes an
	entry for each, and the app writes the passage itself. `refs` is only the place where the note stands, and can be
	shorter."""
	body = item.find("body")
	start = body[0]
	end = max(place for place, part in enumerate(start, 1) if is_reference(part))
	links = [link for part in start[:end] for link in part.iter("a")]
	start.text = (start[end - 1].tail or "").lstrip()
	del start[:end]
	html = write_body(body, get_tag)
	return [
		{"passage": read_reference(link.get("href").removeprefix("?bref=")), "html": html} for link in links
	]


def is_reference(part: Element) -> bool:
	return any(element.get("class") == "sn-ref" for element in part.iter())


def read_article(item: Element, get_tag: Callable[[Element], str]) -> dict:
	"""The printed title, which begins the text, says more than the one of the item."""
	body = item.find("body")
	title = body[0]
	body.remove(title)
	return {"title": "".join(title.itertext()).strip(), "html": write_body(body, get_tag)}


def write_body(body: Element, get_tag: Callable[[Element], str]) -> str:
	html = write_html(body, get_tag).strip()
	# What stands together in the book has more than one piece in the file.
	html = html.replace("</em><em>", "").replace("</strong><strong>", "")
	return re.sub(r"</blockquote>\s*<blockquote>", "<br>", html)


def get_introduction_title(code: str, title: str) -> str:
	if code == "SNG":
		return f"About the {title}"
	# The file has "Samuel" for both books.
	number = "" if title[0].isdigit() or not code[0].isdigit() else f"{code[0]} "
	return f"About the book of {number}{title}"
