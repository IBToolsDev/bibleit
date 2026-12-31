# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The cross-references of openbible.info: which passages shed light on a verse, by the votes of readers.

The zip holds one text file with a line for each pair: from, to, votes. The part of a chapter is JSON, with the best
passage of each verse first: `{"16": "ROM.5.8 1JN.4.9-10"}`. All numbers are those of English Bibles.
"""

import csv
import io
import json
import zipfile
from collections import Counter, defaultdict
from collections.abc import Iterator
from pathlib import Path

from bibleit.passages import BOOKS, Passage, write_passage

SOURCE_BOOKS = (
	"Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Ezra Neh Esth Job Ps Prov Eccl Song "
	"Isa Jer Lam Ezek Dan Hos Joel Amos Obad Jonah Mic Nah Hab Zeph Hag Zech Mal "
	"Matt Mark Luke John Acts Rom 1Cor 2Cor Gal Eph Phil Col 1Thess 2Thess 1Tim 2Tim Titus Phlm "
	"Heb Jas 1Pet 2Pet 1John 2John 3John Jude Rev"
).split()
BOOK_CODES = dict(zip(SOURCE_BOOKS, BOOKS, strict=True))

FEWEST_VOTES = 1
MOST_PASSAGES = 20


def convert(path: Path) -> tuple[dict[str, str], Counter]:
	"""The part of each chapter ("JHN.3") in the order of the Bible, and how many pairs were kept and left out."""
	found, counts = defaultdict(list), Counter()

	for source, target, votes in read_pairs(path):
		passage = read_target(target)
		if votes < FEWEST_VOTES or not passage:
			counts["left out"] += 1
			continue
		counts["kept"] += 1
		found[read_place(source)].append((votes, passage))

	chapters = defaultdict(dict)
	for (book, chapter, verse), rows in sorted(
		found.items(), key=lambda item: (BOOKS.index(item[0][0]), item[0])
	):
		# The sort keeps the order of the file for equal votes.
		rows.sort(key=lambda row: row[0], reverse=True)
		chapters[f"{book}.{chapter}"][verse] = " ".join(passage for _votes, passage in rows[:MOST_PASSAGES])
	return {
		chapter: json.dumps(verses, separators=(",", ":")) for chapter, verses in chapters.items()
	}, counts


def read_pairs(path: Path) -> Iterator[tuple[str, str, int]]:
	"""The lines of a file of openbible.info: from a verse or a topic, to a passage, and the votes or the score."""
	with zipfile.ZipFile(path) as archive, archive.open(archive.namelist()[0]) as file:
		rows = csv.reader(io.TextIOWrapper(file, "utf-8"), delimiter="\t")
		next(rows)  # the names of the columns
		for source, target, votes, *_rest in rows:
			yield source, target, int(votes)


def read_target(text: str) -> str | None:
	"""The passage from "1John.4.9-1John.4.10". None for one in two books."""
	first, _dash, last = text.partition("-")
	(book, chapter, verse), (last_book, last_chapter, last_verse) = (
		read_place(first),
		read_place(last or first),
	)
	if book != last_book:
		return None
	return write_passage(Passage(book, chapter, verse, last_chapter, last_verse))


def read_place(text: str) -> tuple[str, int, int]:
	""" "John.3.16" is ("JHN", 3, 16)."""
	book, chapter, verse = text.split(".")
	return BOOK_CODES[book], int(chapter), int(verse)
