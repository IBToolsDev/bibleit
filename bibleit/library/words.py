# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The words of each verse, read from the chapter HTML that `usfm.py` makes.

Everything that needs the words of a verse takes them from here, never from the Bible file a second time. This
reads only our own HTML, so it is no reader for HTML from elsewhere.
"""

import html
import re

from bibleit.passages import Passage

TAG = re.compile(r"(<[^>]*>)")
VERSE = re.compile(r'data-v="([^"]+)"')


def get_verses(chapter_html: str) -> dict[str, str]:
	"""Verse number ("3", or "29-30" for a joined verse) to its words, without the number and the notes."""
	verses, verse, open_tags = {}, None, []

	for piece in TAG.split(chapter_html.partition("<aside>")[0]):
		if piece.startswith("</"):
			if open_tags.pop() == "verse":
				verse = None
		elif piece.startswith("<"):
			start = VERSE.search(piece)
			open_tags.append("verse" if start else piece)
			if start:
				# A verse can go on in the next paragraph: its words must not join.
				verse = start[1]
				verses.setdefault(verse, []).append(" ")
		elif verse and open_tags[-1] != "<sup>":
			verses[verse].append(html.unescape(piece))

	return {verse: " ".join("".join(words).split()) for verse, words in verses.items()}


def get_words(chapters: dict[int, str], passage: Passage) -> str:
	"""The words of a passage of verses, from the HTML of its chapters. A joined verse counts for each of its numbers."""
	start, end = (passage.chapter, passage.verse), (passage.last_chapter, passage.last_verse)
	words = []
	for chapter in range(passage.chapter, passage.last_chapter + 1):
		for verse, text in get_verses(chapters.get(chapter, "")).items():
			first, _dash, last = verse.partition("-")
			if (chapter, int(last or first)) >= start and (chapter, int(first)) <= end:
				words.append(text)
	return " ".join(words)


def get_quote(words: str) -> str:
	"""Words to show or share outside their chapter. The sign of a new paragraph belongs to the printed page."""
	return re.sub(r"\u00b6\s*", "", words)
