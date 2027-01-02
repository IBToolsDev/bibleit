# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The Hebrew and Greek words behind a Bible, by the numbers of Strong's dictionaries.

The file of the Bible has the number behind a word (`Book.tagged`), and three files in `texts/` say what stands there:
Strong's dictionary of each language, and the short meanings of John Jeffrey Dodson for the Greek.

The part of a chapter has the tagged words of each verse: `{"16": [[4, "God", "G2316"], [11, "loved", "G25"]]}`. The
start counts the signs before the word in what `words.get_quote` gives of the verse. A Bible with a newer text can have
another word there, and then the app shows no number.

The part of a number is its entry. `meanings`, `usage` (how the KJV translates the word) and `origin` are HTML, and
`verses` has the words with this number: `["JHN.3.16", [11, "loved"]]`.
"""

import csv
import zipfile
from collections import Counter
from collections.abc import Iterable, Iterator
from html import escape
from operator import attrgetter
from pathlib import Path
from xml.etree import ElementTree
from xml.etree.ElementTree import Element

from bibleit.library.study import link_article, write_html, write_json
from bibleit.library.usfm import Book, collapse_spaces
from bibleit.library.words import get_quote, get_verses

TEXTS = Path(__file__).parent / "texts"
LANGUAGE = "{http://www.w3.org/XML/1998/namespace}lang"


def convert(books: Iterable[Book]) -> tuple[dict[str, str], dict[str, dict], Counter]:
	"""The part of each chapter, the entries by number, and how many words, entries and words left out there are."""
	chapters, entries = {}, read_entries()
	counts = Counter(entries=len(entries))

	for book in books:
		for chapter, html in book.chapters.items():
			words, part = get_verses(html), {}
			for verse, tagged in book.tagged[chapter].items():
				part[verse] = [place for place in get_places(words[verse], tagged) if place[2] in entries]
				counts["words"] += len(part[verse])
				counts["left out"] += len(tagged) - len(part[verse])

				passage = f"{book.code}.{chapter}.{verse}"
				for start, word, number in part[verse]:
					verses = entries[number]["verses"]
					if not verses or verses[-1][0] != passage:
						verses.append([passage])
					verses[-1].append((start, word))
			chapters[f"{book.code}.{chapter}"] = write_json(part)
	return chapters, entries, counts


def get_places(words: str, tagged: Iterable[tuple[int, int, str]]) -> Iterator[tuple[int, str, str]]:
	"""The start of each tagged word in the quote of its verse, the word and its number: "H0430" is "H430"."""
	signs = [place for place, sign in enumerate(words) if not sign.isspace()]
	for start, length, strong in tagged:
		first, last = signs[start], signs[start + length - 1]
		yield len(get_quote(words[:first])), words[first : last + 1], strong[:1] + strong[1:].lstrip("0")


def read_entries() -> dict[str, dict]:
	"""The entries of both dictionaries by number, such as "H430", still without verses."""
	with zipfile.ZipFile(TEXTS / "StrongsGreekDictionaryXML_1.4.zip") as archive:
		greek = read_xml(archive.read("strongsgreek.xml"))
	hebrew = read_xml((TEXTS / "HebrewStrong.xml").read_bytes())
	with (TEXTS / "dodson.csv").open(encoding="utf-8", newline="") as file:
		rows = csv.DictReader(file, delimiter="\t")
		short = {f"G{int(row["Strong's"])}": row["English Definition (longer)"] for row in rows}

	# Strong left out a hundred Greek numbers. Their entries have no word.
	greek = {f"G{int(entry.get('strongs'))}": entry for entry in greek if entry.find("greek") is not None}
	hebrew = {entry.get("id"): entry for entry in hebrew}
	numbers = {*greek, *hebrew}
	return {
		**{number: read_greek(entry, numbers, short.get(number, "")) for number, entry in greek.items()},
		**{number: read_hebrew(entry, numbers) for number, entry in hebrew.items()},
	}


def read_xml(content: bytes) -> list[Element]:
	"""The entries of a dictionary. The tags lose the address that ElementTree puts before them."""
	root = ElementTree.fromstring(content)
	for element in root.iter():
		element.tag = element.tag.rpartition("}")[2]
	return list(root.iter("entry"))


def read_greek(entry: Element, numbers: set[str], short_meaning: str) -> dict:
	"""Of a word with several forms only the first one."""
	word = entry.find("greek")
	# Behind the words of the KJV can stand "Compare G5368".
	tags = [part.tag for part in entry]
	usage = entry[tags.index("kjv_def") :] if "kjv_def" in tags else []
	return write_entry(
		(word.get("unicode"), "grc", word.get("translit"), entry.find("pronunciation").get("strongs")),
		[escape(short_meaning, quote=False), write_text(entry.findall("strongs_def"), numbers)],
		write_text(usage, numbers).removeprefix(":").removeprefix("--"),
		write_text(entry.findall("strongs_derivation"), numbers),
	)


def read_hebrew(entry: Element, numbers: set[str]) -> dict:
	word = entry.find("w")
	return write_entry(
		(word.text, "arc" if word.get(LANGUAGE) == "arc" else "he", word.get("xlit"), word.get("pron")),
		[write_text(entry.findall("meaning"), numbers)],
		write_text(entry.findall("usage"), numbers),
		write_text(entry.findall("source"), numbers),
	)


def write_entry(word: tuple[str, str, str, str], meanings: list[str], usage: str, origin: str) -> dict:
	return {
		**dict(zip(("word", "lang", "transliteration", "pronunciation"), word, strict=True)),
		"meanings": [meaning.strip() for meaning in meanings if meaning],
		"usage": usage.strip(),
		"origin": origin.removesuffix(";"),
		"verses": [],
	}


def write_text(elements: Iterable[Element], numbers: set[str]) -> str:
	"""What stands in these elements and behind them, as HTML. Both files keep some of the words in attributes."""
	text = Element("")
	text.extend(elements)
	for one in text.iter():
		tag, one.tag = one.tag, ""
		if tag == "def":
			one.tag = "em"
		elif tag == "note":
			# What the editors of the file changed in it.
			one.text = ""
		elif tag == "pronunciation":
			one.text = f"({one.get('strongs')})"
		elif tag == "greek":
			one.tag, one.text = 'span lang="grc"', one.get("unicode")
			one.tail = f" {one.get('translit')}{one.tail or ''}"
		elif tag == "w" and not one.get("src"):
			one.tag = 'span lang="he" dir="rtl"'
			one.tail = f" {one.get('xlit')} ({one.get('pron')}){one.tail or ''}"
		elif tag in ("w", "strongsref"):
			one.text = one.get("src") or f"{one.get('language')[0]}{int(one.get('strongs'))}"
			one.tag = link_article(one.text) if one.text in numbers else ""
	return collapse_spaces(write_html(text, attrgetter("tag"))).strip()
