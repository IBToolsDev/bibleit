# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The Hebrew and Greek words behind the KJV: read from their files, loaded, and given to everyone."""

import csv
import html
import json
import re
import zipfile
from unittest.mock import patch

import frappe
from frappe.tests import UnitTestCase

from bibleit.api.boot import get_boot
from bibleit.api.library import find_articles, get_chapters, get_passages, search
from bibleit.library import importer, strongs
from bibleit.library.catalog import get_catalog, get_file
from bibleit.library.study import HTMLReader
from bibleit.library.usfm import convert
from bibleit.library.words import get_quote, get_verses
from bibleit.tests.test_read import JOHN, ReadTestCase, add_bible

TAG = re.compile(
	r'<em>|</em>|</a>|</span>|<a data-article="([GH][1-9]\d*)">|<span lang="grc">|<span lang="he" dir="rtl">'
)

# A second reader for these files only. It shares no code with the app.
NOTE_OR_HEADING = re.compile(r"\\f .*?\\f\*|\\(?:d|ms1|mr|s1|s2|r|qa) [^\n]*", re.S)
TAGGED = re.compile(r'\\\+?w ([^|\\]+)\|strong="([GH])0*(\d+)"\\\+?w\*')


def read_tags(kjv: zipfile.ZipFile) -> dict[str, list[tuple[str, str]]]:
	"""Each verse of the file with its tagged words and their numbers."""
	verses = {}
	for name in kjv.namelist():
		if name.endswith(".usfm"):
			source = NOTE_OR_HEADING.sub("", kjv.read(name).decode())
			for chapter in re.split(r"\\c (?=\d)", source)[1:]:
				for verse in re.split(r"\\v (?=\d)", chapter)[1:]:
					passage = f"{source[4:7]}.{int(chapter.split()[0])}.{int(verse.split()[0])}"
					words = [(word, letter + number) for word, letter, number in TAGGED.findall(verse)]
					if words:
						verses[passage] = words
	return verses


def read_signs(source: str) -> str:
	"""Every letter and sign, without tags and spaces."""
	return "".join(html.unescape(re.sub(r"<[^>]*>", "", source)).split())


def read_greek_source(source: str) -> str:
	source = re.sub(r'<greek BETA="[^"]*"\s+unicode="([^"]*)"\s+translit="([^"]*)"/>', r"\1\2", source)
	source = re.sub(r'<pronunciation strongs="([^"]*)"/>', r"(\1)", source)
	source = re.sub(r'<strongsref language="([GH])[A-Z]+" strongs="0*(\d+)"/>', r"\1\2", source)
	return read_signs(source)


def read_hebrew_source(source: str) -> str:
	source = re.sub(r"<note>.*?</note>", "", source, flags=re.S)
	source = re.sub(r'<w src="(H\d+)">\w+</w>', r"\1", source)
	source = re.sub(r'<w pron="([^"]*)" xlit="([^"]*)">([^<]*)</w>', r"\3\2(\1)", source)
	return read_signs(source)


class TestKjv(UnitTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		path = get_file("eng-kjv2006")
		cls.books = importer.read_books(path)
		chapters, cls.entries, cls.counts = strongs.convert(cls.books)
		cls.chapters = {name: json.loads(part) for name, part in chapters.items()}
		with zipfile.ZipFile(path) as file:
			cls.source = read_tags(file)

	def test_every_tag_of_the_file_stands_at_its_word(self):
		found = {}
		for book in self.books:
			for number, chapter in book.chapters.items():
				words = get_verses(chapter)
				for verse, places in self.chapters[f"{book.code}.{number}"].items():
					found[f"{book.code}.{number}.{verse}"] = [(word, tag) for _start, word, tag in places]
					quote, end = get_quote(words[verse]), 0
					for start, word, _number in places:
						self.assertGreaterEqual(start, end)
						end = start + len(word)
						self.assertEqual(quote[start:end], word, (book.code, number, verse))
		self.assertEqual(len(self.chapters), 1189)
		self.assertEqual(found, self.source)

	def test_every_number_has_its_verses(self):
		expected = {}
		for passage, words in self.source.items():
			for word, number in words:
				expected.setdefault(number, {}).setdefault(passage, []).append(word)
		found = {
			number: {passage: [word for _start, word in places] for passage, *places in entry["verses"]}
			for number, entry in self.entries.items()
			if entry["verses"]
		}
		self.assertEqual(found, expected)

		for passage, *places in self.entries["G25"]["verses"]:
			chapter, _dot, verse = passage.rpartition(".")
			tagged = [
				[start, word] for start, word, number in self.chapters[chapter][verse] if number == "G25"
			]
			self.assertEqual([list(place) for place in places], tagged)

	def test_known_numbers(self):
		self.assertEqual(self.counts, {"words": 348_884, "entries": 5523 + 8674, "left out": 0})
		self.assertIn([17, "God", "H430"], self.chapters["GEN.1"]["1"])
		self.assertIn([11, "loved", "G25"], self.chapters["JHN.3"]["16"])
		counts = {number: len(self.entries[number]["verses"]) for number in ("G26", "H2617", "G25", "H3068")}
		self.assertEqual(counts, {"G26": 106, "H2617": 241, "G25": 109, "H3068": 5519})
		# This word for a psalm stands only in the titles of psalms, which are no verses.
		self.assertEqual(self.entries["H4210"]["verses"], [])


class TestEntries(UnitTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.entries = strongs.read_entries()

	def test_a_greek_entry_says_what_the_files_say(self):
		with zipfile.ZipFile(strongs.TEXTS / "StrongsGreekDictionaryXML_1.4.zip") as archive:
			source = archive.read("strongsgreek.xml").decode()
		with (strongs.TEXTS / "dodson.csv").open(encoding="utf-8", newline="") as file:
			short = {f"G{int(row[0])}": row[4] for row in list(csv.reader(file, delimiter="\t"))[1:]}
		found = re.findall(r'<entry strongs="(\d+)">(.*?)</entry>', source, re.S)
		self.assertEqual((len(found), len(short)), (5624, 5408))

		with_short_meaning = 0
		for number, body in ((f"G{int(number)}", body) for number, body in found):
			if "Not Used" in body:
				self.assertNotIn(number, self.entries)
				continue

			entry = self.entries[number]
			word = re.search(r'<greek BETA="([^"]*)" unicode="([^"]*)" translit="([^"]*)"/>', body)
			sound = re.search(r'<pronunciation strongs="([^"]*)"/>', body)
			self.assertEqual(
				(entry["word"], entry["transliteration"], entry["pronunciation"], entry["lang"]),
				(word[2], word[3], sound[1], "grc"),
			)

			meaning = "".join(re.findall(r"<strongs_def>(.*?)</strongs_def>", body, re.S))
			origin = "".join(re.findall(r"<strongs_derivation>(.*?)</strongs_derivation>", body, re.S))
			usage = "".join(re.findall(r"<kjv_def>:?--(.*)", re.sub(r"<see [^>]*>", "", body), re.S))
			expected = read_signs(html.escape(short.get(number, ""))) + read_greek_source(meaning)
			self.assertEqual(read_signs("".join(entry["meanings"])), expected, number)
			self.assertEqual(read_signs(entry["usage"]), read_greek_source(usage), number)
			self.assertEqual(read_signs(entry["origin"]), read_greek_source(origin).removesuffix(";"), number)
			with_short_meaning += number in short
		self.assertEqual(with_short_meaning, 5408)

	def test_a_hebrew_entry_says_what_the_file_says(self):
		source = (strongs.TEXTS / "HebrewStrong.xml").read_text(encoding="utf-8")
		found = re.findall(r'<entry id="(H\d+)">(.*?)</entry>', source, re.S)
		self.assertEqual(len(found), 8674)
		for number, body in found:
			entry = self.entries[number]
			word = re.search(
				r'<w pos="[^"]*" pron="([^"]*)" xlit="([^"]*)" xml:lang="([^"]*)">([^<]*)</w>', body
			)
			self.assertEqual(
				(entry["pronunciation"], entry["transliteration"], entry["word"]),
				(word[1], word[2], word[4]),
			)
			self.assertEqual(entry["lang"], "arc" if word[3] == "arc" else "he")
			for name, ours in (
				("meaning", "".join(entry["meanings"])),
				("usage", entry["usage"]),
				("source", entry["origin"]),
			):
				texts = re.findall(rf"<{name}>(.*?)</{name}>", body, re.S)
				expected = read_hebrew_source("".join(texts))
				if name == "source":
					expected = expected.removesuffix(";")
				self.assertEqual(read_signs(ours), expected, (number, name))

	def test_the_html_is_ours_and_each_link_opens_an_entry(self):
		for number, entry in self.entries.items():
			self.assertRegex(number, r"^[GH][1-9]\d*$")
			for text in (*entry["meanings"], entry["usage"], entry["origin"]):
				self.assertEqual(text, " ".join(text.split()))
				for tag in re.findall(r"<[^>]*>?", text):
					match = TAG.fullmatch(tag)
					self.assertTrue(match, (number, tag))
					self.assertTrue(match[1] is None or match[1] in self.entries, (number, tag))
				HTMLReader(text)

	def test_no_greek_is_written_with_latin_letters(self):
		with zipfile.ZipFile(strongs.TEXTS / "StrongsGreekDictionaryXML_1.4.zip") as archive:
			source = archive.read("strongsgreek.xml").decode()
		written = {
			word for word in re.findall(r'BETA="([^"]*)"', source) if re.search(r"\w[/\\=|(){}+]", word)
		}
		with (strongs.TEXTS / "dodson.csv").open(encoding="utf-8", newline="") as file:
			written |= {row["Greek Word"].split(",")[0] for row in csv.DictReader(file, delimiter="\t")}
		written = {word.upper() for word in written if re.search(r"\w[/\\=|]", word)}
		self.assertGreater(len(written), 5000)
		shown = {
			word.strip(",;.").upper()
			for entry in self.entries.values()
			for text in (*entry["meanings"], entry["usage"], entry["origin"])
			for word in re.sub(r"<[^>]*>", "", text).split()
		}
		self.assertEqual(shown & written, set())

	def test_some_entries(self):
		self.assertEqual(
			self.entries["G25"],
			{
				"word": "ἀγαπ\u1f71ω",
				"lang": "grc",
				"transliteration": "agapáō",
				"pronunciation": "ag-ap-ah'-o",
				"meanings": [
					"I love, wish well to, take pleasure in, long for; denotes the love of reason, esteem.",
					"to love (in a social or moral sense)",
				],
				"usage": '(be-)love(-ed). Compare <a data-article="G5368">G5368</a>.',
				"origin": 'perhaps from <span lang="grc">ἄγαν</span> ágan (much) (or compare G5689)',
				"verses": [],
			},
		)
		self.assertEqual(
			self.entries["H6635"]["origin"],
			'or (feminine) <span lang="he" dir="rtl">צְבָאָה</span> tsᵉbâ\u02bcâh (tsebaw-aw\'); '
			'from <a data-article="H6633">H6633</a>',
		)
		# An Aramaic word, and Dodson has nothing about the second one.
		self.assertEqual((self.entries["H2"]["lang"], self.entries["H2"]["meanings"]), ("arc", []))
		self.assertEqual(self.entries["G4483"]["meanings"], ["to utter, i.e. speak or say"])


class TestConvert(UnitTestCase):
	def test_a_word_that_leads_nowhere_is_left_out(self):
		numbers = ["H0430", "H430", "H9999", "H0430,H0001", "430", "", "G2717"]
		words = " ".join(f'\\w God|strong="{number}"\\w*' for number in numbers)
		book = convert(f"\\id GEN\n\\c 1\n\\p\n\\v 1 {words} \\w God|x\\w* \\w God\\w*\n\\v 2 none")
		chapters, entries, counts = strongs.convert([book])
		self.assertEqual(json.loads(chapters["GEN.1"]), {"1": [[0, "God", "H430"], [4, "God", "H430"]]})
		self.assertEqual(entries["H430"]["verses"], [["GEN.1.1", (0, "God"), (4, "God")]])
		self.assertEqual((counts["words"], counts["left out"]), (2, 4))


class TestSite(ReadTestCase):
	def load(self) -> str:
		[row] = [row for row in get_catalog() if row["kind"] == "Words"]
		work = frappe.new_doc("Bit Work", **row).insert(set_name=row["code"])
		with patch.object(frappe.db, "commit"):
			importer.store(work, importer.READERS["Words"](get_file(row["source_id"])))
		return row["code"]

	def test_everyone_gets_them_with_their_bible(self):
		with self.set_user("Administrator"):
			add_bible("one", JOHN)
			self.assertIsNone(get_boot()["words"])
			words = self.load()
			# The Bible that has these numbers is not here yet.
			self.assertIsNone(get_boot()["words"])
			frappe.db.set_value("Bit Work", "one", "source_id", "eng-kjv2006")
			self.assertEqual(
				frappe.db.get_value("Bit Work", words, "report"),
				"Words with a number: 348,884, entries: 14,197, left out: 0",
			)

		with self.set_user("Guest"):
			boot = get_boot()
			self.assertEqual(
				{**boot["words"], "credit": ""}, {"name": words, "credit": "", "version": 1, "bible": "one"}
			)
			self.assertEqual(([bible["name"] for bible in boot["bibles"]], boot["studies"]), (["one"], []))

			chapter = json.loads(get_chapters(words, "JHN.3")["chapters"]["JHN.3"])
			self.assertIn([11, "loved", "G25"], chapter["16"])
			[(name, entry)] = get_chapters(words, "article.G25")["chapters"].items()
			entry = json.loads(entry)
			self.assertEqual((name, entry["word"], len(entry["verses"])), ("article.G25", "ἀγαπ\u1f71ω", 109))
			self.assertIn(["JHN.3.16", [11, "loved"]], entry["verses"])
			self.assertRaises(frappe.DoesNotExistError, get_chapters, words, "article.G2717")

			# They have no verses of a Bible, and no search finds them.
			self.assertEqual((get_passages(words, "JHN.3.16"), find_articles("G25")), ({}, []))
			self.assertRaises(frappe.DoesNotExistError, search, words, "love")

			frappe.db.set_value("Bit Work", words, "version", 0)
			self.assertIsNone(get_boot()["words"])

	def test_the_credit_has_what_the_license_asks_for(self):
		"""The name, the address of the work, the one of the license, and that something changed. The app makes links
		of both addresses, so a space or a period and a space stand behind each."""
		[credit] = [row["credit"] for row in get_catalog() if row["kind"] == "Words"]
		self.assertIn(
			"Open Scriptures Hebrew Bible Project, from https://github.com/openscriptures/HebrewLexicon. ",
			credit,
		)
		self.assertIn("Bibleit changed", credit)
		self.assertIn("CC BY 4.0, https://creativecommons.org/licenses/by/4.0/. ", credit)
