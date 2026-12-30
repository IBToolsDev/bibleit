# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The names of books, and passages as a person types them: "john 10:11-18", "1 cor 13" or "jn 3 16".

`names.json` has the usual short names of each language, and what one psalm is called. The other names stand in
the Bible itself. A person can also type the names of their own language: "Juan 3:16" opens John 3:16 in the KJV.
"""

import json
import re
from pathlib import Path

from bibleit.library.search import fold
from bibleit.passages import Passage, read_passage, write_passage

NAMES = json.loads(Path(__file__).with_name("names.json").read_text(encoding="utf-8"))

TYPED = re.compile(
	r"(?P<name>.*?[^\W\d_])[\s.]*"
	r"(?:(?P<chapter>\d+)(?:[\s:.,]+(?P<verse>\d+))?(?:\s*[-\u2013]\s*(?:(?P<last_chapter>\d+)\s*[:.,]\s*)?(?P<last>\d+))?)?"
)
# Longer than each name of a book, and too short to keep the server busy.
MOST_SIGNS = 80


def get_chapter_title(bible: dict, book: dict, chapter: int | str) -> str:
	"""Such as "John 3" or "Psalm 23"."""
	name = book["name"]
	if book["code"] == "PSA":
		name = book["chapter_label"] or NAMES.get(bible["language"], {}).get("one_psalm") or name
	return f"{name} {chapter}"


def get_reference(bible: dict, passage: Passage) -> str:
	"""Such as "John 3:16-18" or "John 2:19-3:2". A book that the Bible does not have shows its code."""
	code, chapter, verse, last_chapter, last_verse = passage
	book = next((book for book in bible["books"] if book["code"] == code), None)
	title = get_chapter_title(bible, book, chapter) if book else f"{code} {chapter}"
	if last_chapter != chapter:
		return f"{title}:{verse}-{last_chapter}:{last_verse}" if verse else f"{title}-{last_chapter}"
	if not verse:
		return title
	return f"{title}:{verse}" if last_verse == verse else f"{title}:{verse}-{last_verse}"


def find_passage(typed: str, bible: dict, language: str) -> str | None:
	"""The passage that a person means, or the code of a book when they name no chapter. *language* is that of the
	person. None when no book has this name, or when more than one can be meant."""
	match = TYPED.fullmatch(typed.strip()) if len(typed) <= MOST_SIGNS else None
	code = find_book(match["name"], bible, language) if match else None
	if not code or not match["chapter"]:
		return code

	chapter, verse, last_chapter, last = (
		int(match[part]) if match[part] else None for part in ("chapter", "verse", "last_chapter", "last")
	)
	if verse is None:
		passage = Passage(code, chapter, None, chapter if last is None else last, None)
	else:
		passage = Passage(code, chapter, verse, last_chapter or chapter, verse if last is None else last)

	text = write_passage(passage)
	return text if read_passage(text) else None


def find_book(name: str, bible: dict, language: str) -> str | None:
	"""The code of the book with exactly this name, else of the only one whose name starts like this."""
	typed = squeeze(name)
	languages = {bible["language"], language.split("-")[0]}
	usual = [NAMES[one]["names"] for one in languages if one in NAMES]
	books = {}
	for book in bible["books"]:
		names = [book["code"], book["name"], book["short_name"]]
		names += [one for short_names in usual for one in short_names.get(book["code"], [])]
		books[book["code"]] = [squeeze(one) for one in names]

	found = [code for code, names in books.items() if typed in names]
	found = found or [code for code, names in books.items() if any(one.startswith(typed) for one in names)]
	return found[0] if typed and len(found) == 1 else None


def squeeze(name: str) -> str:
	"""Without spaces, accents and capitals, so that "1 Cor." and "1cor" are the same."""
	return fold(name).replace(" ", "")
