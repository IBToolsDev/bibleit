# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The topics: read from their file, loaded, and found by everyone."""

import json
import re
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import frappe
from frappe.tests import UnitTestCase

from bibleit.api.boot import get_boot
from bibleit.api.library import find_articles, get_chapters, get_helps, get_passages, search
from bibleit.library import importer, topics
from bibleit.library.catalog import get_catalog, get_file
from bibleit.library.names import find_passage
from bibleit.passages import read_passage
from bibleit.tests.test_names import KJV
from bibleit.tests.test_read import JOHN, ReadTestCase, add_bible

LINE = re.compile(r"(.+)\t(\w+)\.(\d+)\.(\d+)(?:-\2\.(\d+)\.(\d+))?\t(\d+)")
WORK = "openbible-topics"


def read_file() -> dict[str, list[str]]:
	"""The passages of each topic in the order of the file. It shares no code with the reader."""
	with zipfile.ZipFile(get_file("topic-scores")) as file:
		lines = file.read("topic-scores.txt").decode().splitlines()[1:]

	rows = [LINE.fullmatch(line).groups() for line in lines]
	codes = {book: find_passage(book, KJV, "en") for book in {row[1] for row in rows}}

	found = {}
	for name, book, chapter, verse, last_chapter, last_verse, _score in rows:
		passage = f"{codes[book]}.{chapter}.{verse}"
		if last_verse:
			passage += f"-{last_verse}" if last_chapter == chapter else f"-{last_chapter}.{last_verse}"
		found.setdefault(name, []).append(passage)
	return found


class TestFile(UnitTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.topics, cls.counts = topics.convert(get_file("topic-scores"))
		cls.source = read_file()

	def test_every_topic_and_passage_is_there(self):
		self.assertEqual(len(self.source), 6715)
		left_out = topics.read_left_out()
		self.assertEqual(len(left_out), 70)
		self.assertEqual([name for name in left_out if name not in self.source], [])

		# Twelve topics are there twice, such as "self control" and "self-control".
		expected, doubles = {}, 0
		for name in self.source.keys() - left_out:
			words = tuple(re.findall(r"[^\s-]+", name))
			doubles += words in expected
			expected[words] = max(expected.get(words, []), self.source[name], key=len)
		self.assertEqual(doubles, 12)

		found = {
			tuple(topic["title"].lower().replace("-", " ").split()): topic["passages"].split()
			for topic in self.topics.values()
		}
		self.assertEqual(found, expected)
		self.assertEqual(
			self.counts,
			{"topics": 6633, "passages": sum(map(len, expected.values())), "left out": 70 + 12},
		)

	def test_the_passages(self):
		passages = [topic["passages"].split() for topic in self.topics.values()]
		self.assertEqual([one for one in passages if len(set(one)) < len(one)], [])
		self.assertEqual(max(map(len, passages)), 44)
		self.assertEqual({text for one in passages for text in one if not read_passage(text)}, set())

		anger = self.topics["anger"]["passages"].split()
		self.assertEqual((len(anger), anger[0]), (16, "PRO.14.29"))

	def test_the_names(self):
		self.assertEqual([name for name in self.topics if not re.fullmatch(r"[a-z0-9-]{1,100}", name)], [])
		for name, title in {
			"anger": "Anger",
			"the-fruits-of-the-spirit": "The Fruits of the Spirit",
			"moving-on": "Moving On",
			"4th-of-july": "4th of July",
			"same-sex-marriage": "Same-Sex Marriage",
			"hiv-aids": "HIV AIDS",
			"casting-crowns": "Casting Crowns",
		}.items():
			with self.subTest(name):
				self.assertEqual(self.topics[name]["title"], title)

	def test_a_broad_topic_comes_first(self):
		sizes = [
			(len(topic["title"].replace("-", " ").split()), -len(topic["passages"].split()))
			for topic in self.topics.values()
		]
		self.assertEqual(sizes, sorted(sizes))


class TestReader(UnitTestCase):
	"""What the file does not have."""

	def convert(self, *rows: tuple) -> tuple:
		with TemporaryDirectory() as folder:
			path = Path(folder) / "test.zip"
			with zipfile.ZipFile(path, "w") as file:
				lines = [("Topic", "OSIS", "Score", "#credit"), *rows]
				file.writestr("test.txt", "".join("\t".join(map(str, line)) + "\n" for line in lines))
			return topics.convert(path)

	def test_names_with_signs(self):
		names = {
			"  100% _sure_ ": ("100-sure", "100% _sure_"),
			"he/she": ("he-she", "He/she"),
			"NOÉ": ("noe", "NOÉ"),
			"God's love": ("god's-love", "God's Love"),
			"a b" * 30: ("a-b" + "a-b" * 29, "A " + "Ba " * 29 + "B"),
		}
		found, counts = self.convert(*((name, "John.3.16", 5) for name in names))
		self.assertEqual(
			{name: found[name]["title"] for name, _title in names.values()}, dict(names.values())
		)
		self.assertEqual(counts, {"topics": 5, "passages": 5})

	def test_what_stays_out(self):
		found, counts = self.convert(
			("hope", "Rom.15.13", 5),
			("hope", "Mal.4.6-Matt.1.1", 5),
			("%_/", "Rom.15.13", 5),
			("Hope", "John.3.16", 9),
			("facebook", "John.3.16", 9),
		)
		self.assertEqual(found, {"hope": {"title": "Hope", "passages": "ROM.15.13"}})
		self.assertEqual(counts, {"topics": 1, "passages": 1, "left out": 4})

	def test_the_best_passage_comes_first(self):
		found, _counts = self.convert(
			("hope", "Rom.5.8", 2), ("hope", "Acts.7.54-Acts.8.3", 9), ("hope", "1John.4.9-1John.4.10", 2)
		)
		self.assertEqual(found["hope"]["passages"], "ACT.7.54-8.3 ROM.5.8 1JN.4.9-10")

	def test_the_credit_has_what_the_license_asks_for(self):
		[credit] = [row["credit"] for row in get_catalog() if row["code"] == WORK]
		self.assertIn("openbible.info", credit)
		self.assertIn("https://creativecommons.org/licenses/by/4.0/. ", credit)
		self.assertIn("left out", credit)


class TestSite(ReadTestCase):
	def load(self):
		[row] = [row for row in get_catalog() if row["code"] == WORK]
		if not frappe.db.exists("Bit Work", WORK):
			frappe.new_doc("Bit Work", **row).insert(set_name=WORK)
		work = frappe.get_doc("Bit Work", WORK)
		with patch.object(frappe.db, "commit"):
			importer.store(work, importer.read_topics(get_file(row["source_id"])))
		return work

	def find(self, question: str) -> list[str]:
		return [topic["title"] for topic in find_articles(question)]

	def test_everyone_finds_a_topic_and_opens_it(self):
		with self.set_user("Administrator"):
			add_bible("one", JOHN)
			self.assertEqual((get_boot()["topics"], find_articles("anger")), (None, []))
			work = self.load()
		self.assertEqual(work.report, "Topics: 6,633, passages: 70,708, topics and passages left out: 82")

		with self.set_user("Guest"):
			boot = get_boot()
			self.assertEqual(boot["topics"], {"name": WORK, "credit": work.credit, "version": 1})
			self.assertEqual([bible["name"] for bible in boot["bibles"]], ["one"])
			self.assertEqual((boot["studies"], boot["cross_references"]), ([], None))

			topic = find_articles("anger")[0]
			self.assertEqual(topic, {"work": WORK, "article": "anger", "title": "Anger"})
			[(name, content)] = get_chapters(WORK, "article.anger")["chapters"].items()
			self.assertEqual((name, json.loads(content)["title"]), ("article.anger", "Anger"))
			self.assertTrue(json.loads(content)["passages"].startswith("PRO.14.29 PSA.37.8 PRO.15.1 "))

			# It has no book and no verse of a Bible.
			self.assertEqual(get_helps(WORK, "PRO"), {WORK: {"version": 1, "chapters": {}}})
			self.assertEqual(get_passages(WORK, "PRO.14.29"), {})
			for passage in ("article.nobody", "article.facebook", "article.%", "article.", "anger"):
				with self.subTest(passage), self.assertRaises(frappe.DoesNotExistError):
					get_chapters(WORK, passage)
			self.assertRaises(frappe.DoesNotExistError, search, WORK, "anger")

			frappe.db.set_value("Bit Work", WORK, "version", 0)
			self.assertEqual((get_boot()["topics"], find_articles("anger")), (None, []))
			self.assertRaises(frappe.DoesNotExistError, get_chapters, WORK, "article.anger")

	def test_the_words_that_somebody_types(self):
		with self.set_user("Administrator"):
			self.load()

		self.assertEqual(
			self.find("anger"), ["Anger", "Anger Management", "Anger and Forgiveness", "Anger Self Control"]
		)
		self.assertEqual(self.find("ang"), ["Angry", "Anger", "Angels", "Angles", "Angel"])
		# Five others with one word have more passages, but this is what somebody typed.
		self.assertEqual(self.find("sin")[0], "Sin")
		for question, title in {
			" ÁNGER-": "Anger",
			"Self-Control": "Self Control",
			"God\u2019s love": "Gods Love",
			"god's love": "Gods Love",
			"2nd": "2nd Marriage",
			"hiv": "HIV",
			"how many children did adam and eve have": "How Many Children Did Adam and Eve Have",
		}.items():
			with self.subTest(question):
				self.assertEqual(self.find(question)[0], title)
		for question in (
			"",
			"a",
			"'",
			"''",
			"b'",
			"%",
			"%%",
			"__",
			"a%r",
			"nger",
			"facebook",
			"anger " * 500,
		):
			with self.subTest(question[:20]):
				self.assertEqual(self.find(question), [])

	def test_topics_and_articles_have_their_own_places(self):
		with self.set_user("Administrator"):
			self.load()
			[row] = [row for row in get_catalog() if row["kind"] == "Dictionary"]
			dictionary = frappe.new_doc("Bit Work", **row).insert(set_name=row["code"])
			articles = {str(number): {"title": f"Angel {number}", "html": ""} for number in range(10, 20)}
			with patch.object(frappe.db, "commit"):
				parts = importer.get_titled_parts(articles)
				importer.store(dictionary, importer.Text(parts, [], ""))

		works = [article["work"] for article in find_articles("ang")]
		self.assertEqual(works, [WORK] * 5 + [dictionary.name] * 8)

	def test_a_second_load_gives_the_same_rows(self):
		with self.set_user("Administrator"):
			rows = []
			for version in (1, 2):
				self.load()
				self.assertEqual(frappe.db.get_value("Bit Work", WORK, "version"), version)
				fields = ["name", "position", "content", "search_text"]
				rows.append(frappe.get_all("Bit Part", {"work": WORK}, fields, order_by="position"))
		self.assertEqual(len(rows[0]), 6633)
		self.assertEqual(rows[0], rows[1])
