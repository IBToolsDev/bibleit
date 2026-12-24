# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The search rule: the same verses on the server and on the phone.

The words of a chapter and the words that a person types go through the same `fold`. A search text has one line
for each verse: its number, a tab, its folded words. `bibleit/tests/cases/search.json` holds the cases that every
version of this rule has to pass.
"""

import re
import unicodedata
from collections.abc import Iterable

from bibleit.library.words import get_verses

ACCENTS = re.compile("[\u0300-\u036f]")
APOSTROPHES = re.compile("[\u2018\u2019\u02bc]")
NOT_IN_WORDS = re.compile(r"(?:[^\w']|_)+")

# A search for many small words costs time for each word, so the rest of a long question does not count.
MOST_WORDS = 8


def fold(text: str) -> str:
	"""Small letters without accents and punctuation, with one space between words."""
	text = ACCENTS.sub("", unicodedata.normalize("NFD", text.lower()))
	text = APOSTROPHES.sub("'", unicodedata.normalize("NFC", text))
	return NOT_IN_WORDS.sub(" ", text).strip()


def get_search_text(chapter_html: str) -> str:
	"""One line for each verse: number, tab, folded words."""
	return "\n".join(f"{verse}\t{fold(words)}" for verse, words in get_verses(chapter_html).items())


def search_chapter(search_text: str, words: str) -> list[str]:
	"""The numbers of the verses that hold these folded words as whole words, in one pass over the chapter."""
	if words not in search_text:
		return []

	# The sign before the word is part of the hit, because older iPhones cannot look behind. A line end is not
	# in the list, or a search for "3" would find the number of the verse.
	expression = re.compile(rf"[\t ']{re.escape(words)}(?![^\n '])")
	verses = []
	hit = expression.search(search_text)
	while hit:
		line_start = search_text.rfind("\n", 0, hit.start()) + 1
		verses.append(search_text[line_start : search_text.index("\t", line_start)])

		line_end = search_text.find("\n", hit.end())
		hit = expression.search(search_text, line_end) if line_end >= 0 else None
	return verses


def search(
	chapters: Iterable[tuple[str, str]], question: str, together: bool = True
) -> list[tuple[str, str]]:
	"""Chapter and verse of each hit, in the order of the chapters.

	`chapters` gives the name and the search text of each chapter. `together` finds the words as they stand.
	Without it a verse must hold all of them, in any order.
	"""
	question = fold(question)
	parts = [question] if together else question.split()[:MOST_WORDS]
	if not question:
		return []

	hits = []
	for name, search_text in chapters:
		found = [search_chapter(search_text, words) for words in parts]
		hits += [(name, verse) for verse in found[0] if all(verse in verses for verses in found[1:])]
	return hits
