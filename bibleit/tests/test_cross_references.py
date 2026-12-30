# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The cross-references: read from their file, loaded, and given to everyone."""

import json
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import frappe
from frappe.tests import UnitTestCase

from bibleit.api.boot import get_boot
from bibleit.api.library import get_chapters, get_passages
from bibleit.library import cross_references, importer
from bibleit.library.catalog import get_catalog, get_file
from bibleit.passages import read_passage
from bibleit.tests.test_read import FIRST_JOHN, JOHN, ReadTestCase, add_bible

ROWS = (
	("John.3.16", "Rom.5.8", 90),
	("John.3.16", "1John.4.9-1John.4.10", 200),
	("John.3.16", "Acts.7.54-Acts.8.3", 90),
	("John.3.16", "Mal.4.6-Matt.1.1", 500),
	("John.3.16", "Gen.1.1", 0),
	("Gen.1.1", "John.1.1", 1),
)


class TestFile(UnitTestCase):
	def convert(self, rows) -> tuple:
		with TemporaryDirectory() as folder:
			path = Path(folder) / "test.zip"
			with zipfile.ZipFile(path, "w") as file:
				lines = [("From Verse", "To Verse", "Votes", "#credit"), *rows]
				file.writestr("test.txt", "".join("\t".join(map(str, line)) + "\n" for line in lines))
			return cross_references.convert(path)

	def test_the_best_passage_comes_first(self):
		chapters, counts = self.convert(ROWS)
		self.assertEqual(list(chapters), ["GEN.1", "JHN.3"])
		self.assertEqual(json.loads(chapters["JHN.3"]), {"16": "1JN.4.9-10 ROM.5.8 ACT.7.54-8.3"})
		self.assertEqual(counts, {"kept": 4, "left out": 2})

	def test_a_verse_has_at_most_twenty(self):
		chapters, _counts = self.convert([("John.3.16", f"Ps.119.{verse}", verse) for verse in range(1, 41)])
		passages = json.loads(chapters["JHN.3"])["16"].split()
		self.assertEqual((len(passages), passages[0]), (20, "PSA.119.40"))

	def test_the_file_that_comes_with_the_app(self):
		chapters, counts = cross_references.convert(get_file("cross-references"))
		self.assertEqual(len(chapters), 1189)
		self.assertEqual(sum(counts.values()), 344_799)
		self.assertTrue(json.loads(chapters["JHN.3"])["16"].startswith("ROM.5.8 "))

		passages = {
			one for part in chapters.values() for verse in json.loads(part).values() for one in verse.split()
		}
		self.assertEqual([passage for passage in passages if not read_passage(passage)], [])


class TestSite(ReadTestCase):
	def load(self):
		[row] = [dict(row) for row in get_catalog() if row["kind"] == "Cross-references"]
		work = frappe.new_doc("Bit Work", **row)
		with (
			patch.object(cross_references, "read_pairs", return_value=ROWS),
			patch.object(frappe.db, "commit"),
		):
			work.insert(set_name=row["code"])
			importer.store(work, importer.read_cross_references(Path()))
		return work

	def test_everyone_gets_them_and_they_are_no_bible(self):
		with self.set_user("Administrator"):
			add_bible("one", JOHN)
			self.assertIsNone(get_boot()["cross_references"])
			work = self.load()
		self.assertEqual(work.report, "Related passages: 4, left out: 2")

		with self.set_user("Guest"):
			boot = get_boot()
			self.assertEqual([bible["name"] for bible in boot["bibles"]], ["one"])
			self.assertEqual(boot["cross_references"]["version"], 1)
			answer = get_chapters(boot["cross_references"]["name"], "JHN")
			self.assertEqual(json.loads(answer["chapters"]["JHN.3"])["16"].split()[0], "1JN.4.9-10")

	def test_the_words_of_passages(self):
		with self.set_user("Administrator"):
			add_bible("one", JOHN, FIRST_JOHN)
		with self.set_user("Guest"):
			answer = get_passages("one", "JHN.3.16 JHN.1.20-2.1 1JN.1.1-9 ROM.5.8 JHN.9.1 JHN.3 nonsense")
			self.assertEqual(
				answer,
				{
					"JHN.3.16": "Word 3:16",
					"JHN.1.20-2.1": "Word 1:20 Word 2:1",
					"1JN.1.1-9": "From the beginning",
				},
			)
			many = " ".join(f"JHN.{chapter}.{verse}" for chapter in (1, 2) for verse in range(1, 21))
			self.assertEqual(len(get_passages("one", many)), 20)
			self.assertRaises(frappe.DoesNotExistError, get_passages, "two", "JHN.3.16")
