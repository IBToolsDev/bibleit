# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

r"""Turn one book in USFM into clean HTML for each chapter.

USFM is the standard format for Bible texts (https://docs.usfm.bible). A marker is a backslash and a name, such as
\p for a paragraph or \v for a verse. This reads every file by the standard and has no rule for a single Bible. The
words and the signs stay as the file has them, and all of them are escaped, so the HTML holds only our own tags.

A file from another website can hold anything. So `convert` takes the content and never a path, and no regular
expression here can run over the next marker.
"""

import html
import re
import unicodedata
from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from typing import NamedTuple

# First what a reader never sees and goes as a whole: a picture or a second chapter or verse number, such as
# \va 3\va*, and a milestone, such as \qt-s |sid="q1"\*. Then every other marker.
MARKER = re.compile(
	r"\\(?P<hidden>fig|va|vp|ca)\s[^\\]*\\(?P=hidden)\*"
	r"|\\[a-z]+\d*(?:-[se])?\s*(?:\|[^\\]*)?\\\*"
	r"|\\\+?(?P<name>[a-z]+)(?P<number>\d*(?:-\d+)?)(?:(?P<end>\*)|[ \t]?)"
)
# The number of a verse: "3", "3a", "29-30" or "29,30".
VERSE_NUMBER = re.compile(r"\s*(\d+)(?:[a-z]\b)?(?:\u200f?[-,](\d+)(?:[a-z]\b)?)*\s*")
# What a word says about itself, as in \w God|strong="H0430"\w*: the number of the Hebrew or Greek word behind it.
STRONG = re.compile(r'(?:^|\s)strong="([^"]*)"')

# Lines about the text: the names of the file and the book, the introduction, the title and remarks.
LINES_ABOUT_THE_TEXT = set(
	"id ide usfm sts rem h toc toca mt mte cp periph "
	"imt is ip ipi im imi ipq imq ipr iq ib ili iot io iex imte ie".split()
)
# The size of each heading. A number above 1, as in \s2, makes it one smaller.
HEADINGS = {"ms": 2, "cl": 2, "s": 3, "qa": 4, "d": 5, "r": 5, "mr": 5, "sr": 5, "sp": 5, "cd": 5}
PARAGRAPHS = set(
	"p m po pr cls pmo pm pmc pmr pi mi nb pc ph b pb sd q qr qc qm qd lh li lf lim lit tr".split()
)
NUMBERED = {"ms", "s", "pi", "ph", "q", "qm", "li", "lim"}
TABLE_CELLS = {"th", "thr", "thc", "tc", "tcr", "tcc"}
BLOCKS = LINES_ABOUT_THE_TEXT | set(HEADINGS) | PARAGRAPHS | TABLE_CELLS | {"c", "v"}

STYLES = {
	"add": "i", "it": "i", "em": "i", "bdit": "i", "tl": "i", "bk": "i",
	"bd": "b", "k": "b",
	"nd": 'span class="nd"', "sc": 'span class="nd"',
	"wj": 'span class="wj"', "qs": 'span class="qs"',
	"ord": 'span class="ord"', "sup": 'span class="ord"',
}  # fmt: skip
PLAIN = set("w wg wh wa ndx pn png addpn dc sig sls qt qac rb pro no litl lik liv xt jmp".split())

NOTES = {"f", "fe", "ef", "x", "ex", "rq"}
NOTE_ORIGINS = {"fr", "xo"}
NOTE_MARK_OR_TAG = re.compile(r'<a class="n".*?</a>|<[^>]*>')


class Marker(NamedTuple):
	name: str  # empty for a thing that a reader never sees
	number: str
	is_end: bool
	text: str  # the words behind it, up to the next marker
	strong: str  # as it stands there, such as "H0430", else empty


@dataclass
class Book:
	"""One converted book. The names are plain text, and empty where the file has none."""

	code: str
	name: str
	short_name: str
	chapter_label: str
	"""What one chapter is called, such as "Psalm"."""

	chapters: dict[int, str] = field(default_factory=dict)
	"""The HTML of each chapter. Front matter has none."""

	tagged: dict[int, dict[str, list[tuple[int, int, str]]]] = field(default_factory=dict)
	"""The words of each chapter and verse that name a Hebrew or Greek word: start, length and `strong`. Both count
	the signs of the verse without its spaces, because the HTML has fewer spaces than the file."""

	unknown: Counter[str] = field(default_factory=Counter)
	"""How often each marker stood there that is not known here. Its words are in the HTML."""

	source_letters: Counter[str] = field(default_factory=Counter)
	result_letters: Counter[str] = field(default_factory=Counter)
	"""How often each letter stands in the file and in the HTML. What the converter drops on purpose is in neither,
	but the letter of a verse number, as in "3a", is only in the file."""


def convert(source: bytes | str) -> Book:
	"""One book. Raises ValueError for a file that is no USFM in UTF-8."""
	markers = list(read_markers(decode(source)))
	start = next((place for place, marker in enumerate(markers) if marker.name == "c"), len(markers))
	book = read_names(markers[:start])
	body = list(drop_what_nobody_reads(markers[start:]))
	if body and not book.code:
		raise ValueError("The file does not say which book it is.")

	chapter = None
	chapters = {}
	for marker in body:
		if marker.name == "c":
			# A file can come back to a chapter, and then its words go on there.
			chapter = chapters.setdefault(read_chapter_number(marker.text), Chapter(book.unknown))
		else:
			chapter.add(marker)

	book.chapters = {number: chapter.to_html() for number, chapter in chapters.items()}
	book.tagged = {number: chapter.tagged for number, chapter in chapters.items()}
	book.source_letters = count_letters("".join(marker.text for marker in body))
	text = NOTE_MARK_OR_TAG.sub("", "".join(book.chapters.values()))
	book.result_letters = count_letters(html.unescape(text))
	return book


def decode(source: bytes | str) -> str:
	if isinstance(source, str):
		return source
	try:
		return source.decode("utf-8")
	except UnicodeDecodeError as error:
		raise ValueError("The file is not text in UTF-8.") from error


def read_markers(source: str) -> Iterator[Marker]:
	"""The markers in their order, each with the words behind it."""
	found = list(MARKER.finditer(source))
	ends = [marker.start() for marker in found[1:]] + [len(source)]

	for marker, end in zip(found, ends, strict=False):
		name, is_end = marker["name"] or "", bool(marker["end"])
		text, strong = source[marker.end() : end], None
		if name and not is_end and name not in BLOCKS:
			# \w word|strong="H1234"\w* keeps only the word.
			text, _bar, attributes = text.partition("|")
			strong = STRONG.search(attributes)
		# // is a line break that the publisher suggests, and ~ a no-break space.
		text = text.replace("//", " ").replace("~", "\N{NO-BREAK SPACE}")
		yield Marker(name, marker["number"] or "", is_end, text, strong[1] if strong else "")


def read_names(markers: Iterable[Marker]) -> Book:
	"""The code and the names of a book, from the lines before its first chapter."""
	lines = {}
	for marker in markers:
		lines.setdefault(marker.name + marker.number, collapse_spaces(marker.text).strip())

	return Book(
		code=lines.get("id", "")[:3].upper(),
		name=next((lines[line] for line in ("h", "toc2", "toc1", "mt", "mt1") if lines.get(line)), ""),
		short_name=lines.get("toc3", ""),
		chapter_label=lines.get("cl", ""),
	)


def drop_what_nobody_reads(markers: Iterable[Marker]) -> Iterator[Marker]:
	"""Leave out the lines about the text, and in a note its caller and its origin ("3:16")."""
	is_skipping = False
	for marker in markers:
		if marker.name in BLOCKS:
			is_skipping = marker.name in LINES_ABOUT_THE_TEXT
		if is_skipping:
			continue

		if marker.name in NOTE_ORIGINS and not marker.is_end:
			marker = marker._replace(text="")
		elif marker.name in NOTES - {"rq"} and not marker.is_end:
			marker = marker._replace(text=re.sub(r"^\s*\S+", "", marker.text))
		yield marker


def read_chapter_number(text: str) -> int:
	number = re.match(r"\s*(\d+)", text)
	if not number:
		raise ValueError(f"A chapter without a number: {text[:20]!r}")
	return int(number[1])


def collapse_spaces(text: str) -> str:
	"""One space for each row of spaces and line ends. A no-break space stays."""
	return re.sub(r"[ \t\r\n\f\v]+", " ", text)


def count_letters(text: str) -> Counter[str]:
	"""How often each letter stands there. A vowel sign or an accent of its own counts too."""
	return Counter(
		{sign: count for sign, count in Counter(text).items() if unicodedata.category(sign)[0] in "LM"}
	)


def get_note_letter(number: int) -> str:
	"""The mark of a note: a to z, then aa. A number would look like a verse."""
	first, last = divmod(number - 1, 26)
	return (get_note_letter(first) if first else "") + chr(ord("a") + last)


class Chapter:
	"""Builds the HTML of one chapter, marker by marker."""

	def __init__(self, unknown: Counter[str]):
		self.unknown = unknown
		self.parts = []
		self.notes = []
		self.block = None  # the open tag: "p", or "h2" to "h5"
		self.verse = None  # the verse that the words belong to: "3" or "29-30"
		self.is_verse_open = False
		self.tagged = {}
		self.lengths = Counter()  # how many signs each verse has so far, without spaces
		self.open_styles = []
		self.open_note = None  # the marker that began the note that is being read
		self.note_parts = []

	def add(self, marker: Marker) -> None:
		"""One marker and the words behind it."""
		if self.open_note and marker.name in BLOCKS:
			self.unknown[f"{self.open_note} without its end"] += 1
			self.end_note()

		if self.open_note:
			self.add_to_note(marker)
		elif marker.name in NOTES and not marker.is_end:
			self.open_note = marker.name
			self.note_parts = [marker.text]
		else:
			self.add_text(self.apply_marker(marker), marker.strong)

	def apply_marker(self, marker: Marker) -> str:
		"""Change the state for a marker, and give back the words that stay of the text behind it."""
		name = marker.name
		if name == "v":
			return self.start_verse(marker.text)
		if name in TABLE_CELLS:
			return " " + marker.text

		if name in HEADINGS or name in PARAGRAPHS:
			self.start_block(name, marker.number)
		elif name in STYLES:
			self.end_style() if marker.is_end else self.start_style(STYLES[name])
		elif name and name not in PLAIN and not marker.is_end:
			self.unknown[name + marker.number] += 1
		return marker.text

	def start_block(self, name: str, number: str = "") -> None:
		self.end_block()
		self.block = "p"
		if name in HEADINGS:
			self.block = f"h{HEADINGS[name] + (number not in ('', '1'))}"
		kind = name + (number or "1") if name in NUMBERED else name
		self.parts.append(f'<{self.block} class="{kind}">')

	def end_block(self) -> None:
		self.end_verse()
		if self.block:
			self.parts.append(f"</{self.block}>")
			self.block = None

	def start_verse(self, text: str) -> str:
		"""Open a verse with its number, and give back the words behind the number."""
		self.end_verse()
		number = VERSE_NUMBER.match(text)
		if not number:
			self.verse = None
			self.unknown["v without a number"] += 1
			return text

		self.verse = str(int(number[1]))
		if number[2]:
			self.verse += f"-{int(number[2])}"
		if self.block != "p":
			self.start_block("p")
		self.open_verse()
		self.parts.append(f"<sup>{self.verse}</sup>")
		return text[number.end() :]

	def open_verse(self) -> None:
		"""A verse that goes on in the next paragraph gets a second span with the same number."""
		if not self.block:
			self.start_block("p")
		if self.verse and self.block == "p" and not self.is_verse_open:
			self.parts.append(f'<span data-v="{self.verse}">')
			self.is_verse_open = True

	def end_verse(self) -> None:
		while self.open_styles:
			self.end_style()
		if self.is_verse_open:
			self.parts.append("</span>")
			self.is_verse_open = False

	def start_style(self, tag: str) -> None:
		self.open_verse()
		self.parts.append(f"<{tag}>")
		self.open_styles.append(tag)

	def end_style(self) -> None:
		if self.open_styles:
			tag = self.open_styles.pop().split()[0]
			self.parts.append(f"</{tag}>")

	def add_to_note(self, marker: Marker) -> None:
		if marker.name == self.open_note and marker.is_end:
			self.end_note()
			self.add_text(marker.text)
		else:
			# \fp starts a new paragraph in the note.
			self.note_parts.append(" " + marker.text if marker.name == "fp" else marker.text)

	def end_note(self) -> None:
		words = collapse_spaces("".join(self.note_parts)).strip()
		self.open_note = None
		if words:
			self.open_verse()
			self.notes.append(words)
			number = len(self.notes)
			self.parts.append(f'<a class="n" href="#n{number}"><sup>{get_note_letter(number)}</sup></a>')

	def add_text(self, text: str, strong: str = "") -> None:
		if text.strip():
			self.open_verse()
		if self.block:
			self.parts.append(html.escape(text, quote=False))

		if self.is_verse_open:
			start, length = self.lengths[self.verse], len("".join(text.split()))
			self.lengths[self.verse] += length
			if strong and length:
				self.tagged.setdefault(self.verse, []).append((start, length, strong))

	def to_html(self) -> str:
		if self.open_note:
			self.unknown[f"{self.open_note} without its end"] += 1
			self.end_note()
		self.end_block()

		# The line ends of the file are spaces, but none belongs at the edge of a paragraph or behind a verse number.
		body = collapse_spaces("".join(self.parts))
		body = re.sub(r'(<(?:p|h\d) class="\w+">) ', r"\1", body)
		body = re.sub(r" ((?:</span>)?</(?:p|h\d)>)", r"\1", body)
		body = re.sub(r"(</sup>(?:<(?!a )[^/>]*>)+) ", r"\1", body)

		notes = [
			f'<p id="n{number}">{html.escape(note, quote=False)}</p>'
			for number, note in enumerate(self.notes, start=1)
		]
		return body + (f"<aside>{''.join(notes)}</aside>" if notes else "")
