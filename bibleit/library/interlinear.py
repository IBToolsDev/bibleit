# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The Old Testament in Hebrew and Aramaic, and the New Testament in Greek, word by word, from the files of STEPBible.
Their publisher asks everyone to link to the files and to pass on no copies, so each site gets them itself.

The part of a chapter is JSON, `{"verses": {"16": [...]}, "kjv": {}}`. A verse is a list of words, such as
`["ἠγάπησεν", "ēgapēsen", "loved", "G25", 217]`: the word, how to say it, what it means there, its number in Strong's
dictionaries or "", and its forms, by their place in the list that is the part `article.forms`. The first one is the
form of the word itself, and the others are those of what is joined to it. Verse 0 is the title of a psalm.

The verses have the numbers of the KJV. `kjv` has a verse again when the Greek text behind the KJV has other words there
than NA27, the text behind most Bibles of today.
"""

import re
from collections import Counter, defaultdict
from collections.abc import Collection, Iterable
from typing import NamedTuple

from bibleit.library.study import write_json
from bibleit.passages import BOOKS

ADDRESS = (
	"https://raw.githubusercontent.com/STEPBible/STEPBible-Data/5de0a47f35f0fc13dfe1430d104e5db8a4285f9c"
)
# Each file with its SHA-256. The first one of a language explains the forms, and the others have the words.
FILES = {
	"TAHOT": (
		(
			"Morphology codes/TEHMC - Translators Expansion of Hebrew Morphology Codes - STEPBible.org CC BY.txt",
			"fe37e62b97e531410159e5f1b1ac8a69db4512c3e8407c03bae38639bd09f97f",
		),
		(
			"Translators Amalgamated OT+NT/TAHOT Gen-Deu - Translators Amalgamated Hebrew OT - STEPBible.org CC BY.txt",
			"7763ef367bb0e6e1c1a95fb9b652e1d611b2481827611433e82abbf229216d70",
		),
		(
			"Translators Amalgamated OT+NT/TAHOT Jos-Est - Translators Amalgamated Hebrew OT - STEPBible.org CC BY.txt",
			"b79add01a8c95673e31ec3ab8ad86183d2312cd96421ddf21f3d1f74377526a7",
		),
		(
			"Translators Amalgamated OT+NT/TAHOT Job-Sng - Translators Amalgamated Hebrew OT - STEPBible.org CC BY.txt",
			"e0416880bb78f46715bb17ce526b623c3051da0ef83f7bf83beaad350e6272e8",
		),
		(
			"Translators Amalgamated OT+NT/TAHOT Isa-Mal - Translators Amalgamated Hebrew OT - STEPBible.org CC BY.txt",
			"d5a609f5a4b9f7757a2615e55877b07f9f6931a8afccef012c0b4bf662caf540",
		),
	),
	"TAGNT": (
		(
			"Morphology codes/TEGMC - Translators Expansion of Greek Morphhology Codes - STEPBible.org CC BY.txt",
			"9e8443fd4759f112253d7a1858c0687a8cf833f4d537e8fda97bfff74ea4c168",
		),
		(
			"Translators Amalgamated OT+NT/TAGNT Mat-Jhn - Translators Amalgamated Greek NT - STEPBible.org CC-BY.txt",
			"d4c0c820fdf9f2b450c9f96ce6103d6875028affd2e44094d753f1329ca1fd85",
		),
		(
			"Translators Amalgamated OT+NT/TAGNT Act-Rev - Translators Amalgamated Greek NT - STEPBible.org CC-BY.txt",
			"122040eeeaeba50d6abbf67b39cacaff687211bda69b080e5d53927c830d9968",
		),
	),
}

# The reference of a word, such as "Mat.17.15[17.14]#03=NKO". The KJV can have it in another verse.
REFERENCE = re.compile(r"(\w{3})\.(\d+)\.(\d+)[^#\[]*(?:\[(\d+)\.(\d+)\])?[^#]*#\d+=")
# Some old copies of Mark end with other words than Mark 16:9 to 20. They have no verse of their own in the Bibles here.
SHORT_ENDING = re.compile(r"Mrk\.16\.8#\d+=O$")
# What another edition has in the place of a word, such as "Ἀμών (t=Amōn) Amon - G0300=N-ASM-P in: TR+Byz".
VARIANT = re.compile(r"(.+?) \(\w=(.*?)\) (.*) - (\S+(?: \+ \S+)*) in: (.+)")
# An edition, and by how many places the word stands earlier («) or later (») there: "TR«3".
EDITION = re.compile(r"([^«»+]+)(?:([«»])(\d+))?")
NUMBER = re.compile(r"([GH])0*(\d+)")


class Word(NamedTuple):
	text: str
	say: str
	meaning: str
	number: str
	forms: list[str]


def convert(
	codes: str, texts: Iterable[str], numbers: Collection[str]
) -> tuple[dict[str, str], list[tuple[str, str]], Counter]:
	"""The part of each chapter in the order of the Bible, the forms, and how many verses and words there are. *codes* is
	the file that explains the forms, each text has whole books, and *numbers* are those that have an entry."""
	forms = read_forms(codes)
	places = {code: place for place, code in enumerate(forms)}

	def write(word: Word) -> list[str | int]:
		number = word.number if word.number in numbers else ""
		return [word.text, word.say, word.meaning, number, *(places[code] for code in word.forms)]

	parts, counts = {}, Counter()
	for text in texts:
		chapters = defaultdict(lambda: {"verses": {}, "kjv": {}})
		for (book, chapter, verse), rows in sorted(read_rows(text).items()):
			words, kjv = (read_greek if book >= BOOKS.index("MAT") else read_hebrew)(rows)
			part = chapters[f"{BOOKS[book]}.{chapter}"]
			if words:
				part["verses"][str(verse)] = list(map(write, words))
			if kjv != words:
				part["kjv"][str(verse)] = list(map(write, kjv))
			counts.update(verses=1, words=len(words))
		parts |= {name: write_json(part) for name, part in chapters.items()}
	return parts, list(forms.values()), counts


def read_rows(text: str) -> dict[tuple[int, int, int], list[list[str]]]:
	"""The rows of each verse, by the place of its book, its chapter and its number."""
	verses = defaultdict(list)
	for line in text.split("\n"):
		if found := REFERENCE.match(line):
			book, chapter, verse, kjv_chapter, kjv_verse = found.groups()
			place = (BOOKS.index(book.upper()), int(kjv_chapter or chapter), int(kjv_verse or verse))
			verses[place].append(line.split("\t", 7)[:7])
	return verses


def read_greek(rows: list[list[str]]) -> tuple[list[Word], list[Word]]:
	"""The words of a verse in NA27, and in the text behind the KJV. That is the Textus Receptus, but for the words where
	the file names the KJV."""
	places = [read_places(row) for row in rows if not SHORT_ENDING.match(row[0])]
	return arrange([place.get("NA27") for place in places]), arrange(
		[place.get("KJV" if "KJV" in place else "TR") for place in places]
	)


def read_places(row: list[str]) -> dict[str, tuple[Word, float]]:
	"""The word of a row in each edition that has one there, and how far it moves in it."""
	text, _space, say = row[1].rpartition(" (")
	places = read_editions(write_greek(text, say.removesuffix(")"), row[2], row[3]), row[5])
	for variant in filter(None, map(VARIANT.fullmatch, map(str.strip, row[6].split("¦")))):
		text, say, meaning, tags, editions = variant.groups()
		places |= read_editions(write_greek(text, say, meaning, tags), editions)
	return places


def read_editions(word: Word, editions: str) -> dict[str, tuple[Word, float]]:
	"""The half lets a moved word stand between two others."""
	moves = {"": 0, "«": -1, "»": 1}
	return {
		name: (word, moves[sign or ""] * (int(count or 0) + (0.5 if sign == "»" else -0.5)))
		for name, sign, count in EDITION.findall(editions)
	}


def arrange(places: list[tuple[Word, float] | None]) -> list[Word]:
	moved = [(row + place[1], place[0]) for row, place in enumerate(places) if place]
	return [word for _row, word in sorted(moved, key=lambda one: one[0])]


def write_greek(text: str, say: str, meaning: str, tags: str) -> Word:
	# Of two words in one, such as "and there", the number is that of the verb, noun, adjective or adverb.
	pairs = sorted((tag.split("=", 1) for tag in tags.split(" + ")), key=lambda pair: pair[1][0] not in "VNA")
	return Word(
		re.sub(r"[¶¬\[\]]", "", text),
		say,
		clean_meaning(re.sub(r"[\[{(][\d.]+b?[\]})] ?", "", meaning)),
		read_number(pairs[0][0]),
		[form for _number, form in pairs],
	)


def read_hebrew(rows: list[list[str]]) -> tuple[list[Word], list[Word]]:
	"""The words of a verse as they are read aloud. A few verses have words from the old Greek translation too, put back
	into Hebrew. They are in no Hebrew text, so they are left out."""
	words = [write_hebrew(*row[1:6]) for row in rows if row[1] and "=X" not in row[0]]
	return words, words


def write_hebrew(text: str, say: str, meaning: str, tags: str, forms: str) -> Word:
	"""A slash stands between the parts of a word, and a backslash before a sign that is no part of it. Braces mark the part
	that the word is about."""
	numbers = tags.split("\\")[0].split("/")
	main = next((place for place, number in enumerate(numbers) if "{" in number), 0)
	language, codes = forms[0], forms[1:].split("/")
	codes = [codes[main], *codes[:main], *codes[main + 1 :]]
	return Word(
		re.sub(r"[/\\]", "", text.replace("/ /", " ").split("\\ \\")[0]),
		re.sub(r"[.·]+", "-", say.replace("/ /", " ").replace("/", "")).strip("-"),
		clean_meaning(re.sub(r"/ ?", " ", meaning.replace("¿", ""))),
		read_number(numbers[main]),
		[f"{language}{code}" for code in codes if code],
	)


def clean_meaning(meaning: str) -> str:
	"""Square brackets have words that a translation adds, and pointed ones a word that it leaves out. Such a word only
	stands there when it is the whole meaning. The sign of an object has none."""
	meaning = re.sub(r"<[^>]*>", "", meaning).strip() or meaning.replace("<obj.>", "")
	meaning = re.sub(r"\s+", " ", re.sub(r"[<>\[\]\u2018\u2019]", "", meaning))
	return re.sub(r" (?=[!?])", "", meaning).strip(" .,;:-\N{EM DASH}")


def read_number(tag: str) -> str:
	""" "{H0430G}" is "H430". The word for "I know" has a number of its own here, and Strong has it under G1492."""
	found = NUMBER.search(tag)
	number = found[1] + found[2] if found else ""
	return "G1492" if number == "G6063" else number


def read_forms(codes: str) -> dict[str, tuple[str, str]]:
	"""What each form is, by its code: "Verb Aorist Active Indicative 3rd Singular", and "An action that happened, by a
	person or thing being discussed"."""
	lines = [line.strip().strip('"').strip() for line in codes.split("\n")]
	return {
		line.partition("\t")[0]: (lines[place + 1].replace(" : ", " "), write_explanation(lines[place + 2]))
		for place, line in enumerate(lines)
		if "\tFunction=" in line
	}


def write_explanation(text: str) -> str:
	text = re.sub(r"[A-Z]{2,}", lambda word: word[0].lower(), text).replace(" - ", ", ")
	return text[:1].upper() + text[1:]
