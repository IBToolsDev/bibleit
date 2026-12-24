# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The one way to write a passage: `JHN.3`, `MRK.4-6`, `JHN.3.16`, `JHN.3.16-18` or `ACT.7.54-8.3`.

`frontend/src/data/passages.ts` is the twin of this module, and `tests/cases/passages.json` holds both to the same
answers. Each passage has one text, so two texts are the same passage only when they are equal. All else is None:

- A code in small letters, a space, or another sign than the full stop and the hyphen.
- A code that is no book, such as `FRT` for front matter.
- A chapter or a verse 0, a number that starts with 0, and one with more than three digits.
- Digits of other scripts. Whoever reads what a person types turns them into these.
- An end that is before the beginning, or the same: `JHN.3.16-16` is `JHN.3.16`.
- A second chapter that is the first one: `JHN.3.16-3.18` is `JHN.3.16-18`.
- Whole chapters mixed with verses, such as `JHN.3-4.5`, and a passage in two books.
- What is no text at all.

A chapter or a verse that the book does not have is read, because the Bible says what it has.
"""

import re
from typing import NamedTuple

# The codes of USFM in the order of the Bible.
BOOKS = (
	"GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG "
	"ISA JER LAM EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL "
	"MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM "
	"HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV"
).split()
# Books that only some Bibles have, such as Tobit.
EXTRA_BOOKS = (
	"TOB JDT ESG WIS SIR BAR LJE S3Y SUS BEL 1MA 2MA 3MA 4MA 1ES 2ES MAN PS2 ODA PSS "
	"EZA 5EZ 6EZ DAG PS3 2BA LBA JUB ENO 1MQ 2MQ 3MQ REP 4BA LAO"
).split()

# These stand behind /read/ in the place of the code of a Bible, so no Bible can have one of them as its code.
# The last six are kept for later.
OUR_WORDS = "plan join group today notes learn search translate check topic study words ask".split()

NUMBER = "([1-9][0-9]{0,2})"
FORM = re.compile(rf"([A-Z0-9]{{3}})\.{NUMBER}(?:\.{NUMBER})?(?:-(?:{NUMBER}\.)?{NUMBER})?")


class Passage(NamedTuple):
	"""From a first to a last verse, which can be the same one. Whole chapters have None for both verses."""

	book: str
	chapter: int
	verse: int | None
	last_chapter: int
	last_verse: int | None


def read_passage(text: object) -> Passage | None:
	match = FORM.fullmatch(text) if isinstance(text, str) else None
	if not match or not (match[1] in BOOKS or match[1] in EXTRA_BOOKS):
		return None

	book = match[1]
	chapter, verse, last_chapter, last = (int(number) if number else None for number in match.groups()[1:])
	if verse:
		passage = Passage(book, chapter, verse, last_chapter or chapter, last or verse)
	else:
		passage = Passage(book, chapter, None, last or chapter, None)

	is_in_order = (chapter, verse or 0) <= (passage.last_chapter, passage.last_verse or 0)
	return passage if is_in_order and write_passage(passage) == text else None


def write_passage(passage: Passage) -> str:
	book, chapter, verse, last_chapter, last_verse = passage
	if verse is None:
		return f"{book}.{chapter}" if chapter == last_chapter else f"{book}.{chapter}-{last_chapter}"

	start = f"{book}.{chapter}.{verse}"
	if chapter != last_chapter:
		return f"{start}-{last_chapter}.{last_verse}"
	return start if verse == last_verse else f"{start}-{last_verse}"
