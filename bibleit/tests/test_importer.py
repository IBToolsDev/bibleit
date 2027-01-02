# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""Loading a Bible: in one step or not at all, and only for whoever may add one."""

import json
import zipfile
from contextlib import suppress
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier, BrokenBarrierError, Thread
from unittest.mock import patch
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from bibleit.api import library as api
from bibleit.library import can_read, importer
from bibleit.library.catalog import get_catalog, get_file
from bibleit.library.interlinear import FILES
from bibleit.passages import read_passage
from bibleit.tests.users import make_user

RUTH = r"""\id RUT
\h Ruth
\toc2 Ruth
\c 1
\p
\v 1 Now it came to pass
\v 2-3 in the days
\c 2
\p
\v 1 And Naomi had a kinsman
\v 3 And she went
"""


class ImporterTestCase(IntegrationTestCase):
	"""The importer makes its own commits. So each test has a Bible of its own, and deletes it at the end."""

	WORK = "test-import"

	def setUp(self):
		super().setUp()
		folder = TemporaryDirectory()
		self.addCleanup(folder.cleanup)
		self.file = Path(folder.name) / "test_usfm.zip"
		self.write_file(RUTH)
		self.enterContext(patch.object(importer, "get_file", return_value=self.file))

		self.add_work(self.WORK)

	def add_work(self, code: str):
		self.addCleanup(self.delete_work, code)
		bible = {"title": "Test", "short_title": "Test", "language": "en", "source": "eBible.org"}
		bible["who_can_read"] = "Everyone"
		frappe.new_doc("Bit Work", **bible).insert(set_name=code)

	def delete_work(self, code: str):
		frappe.db.rollback()
		frappe.delete_doc_if_exists("Bit Work", code)
		frappe.db.commit()

	def write_file(self, *books: str):
		with zipfile.ZipFile(self.file, "w") as file:
			for number, book in enumerate(books):
				file.writestr(f"{number:02}.usfm", book)

	def get_work(self):
		return frappe.get_doc("Bit Work", self.WORK)

	def get_parts(self) -> list:
		fields = ["name", "position", "content", "search_text"]
		return frappe.get_all("Bit Part", {"work": self.WORK}, fields, order_by="position", as_list=True)


class TestLoadWork(ImporterTestCase):
	def test_a_load_makes_a_part_for_each_chapter(self):
		importer.load_work(self.WORK)

		work = self.get_work()
		self.assertEqual((work.status, work.version, work.reason), ("Ready", 1, None))
		self.assertEqual(work.report, "Books: 1, chapters: 2, verses: 5")
		[book] = json.loads(work.books)
		self.assertEqual((book["code"], book["name"]), ("RUT", "Ruth"))
		self.assertEqual(book["last_verses"], {"1": 3, "2": 3})

		parts = self.get_parts()
		self.assertEqual([part[:2] for part in parts], [("test-import/RUT.1", 1), ("test-import/RUT.2", 2)])
		self.assertIn("in the days", parts[0][2])
		self.assertIn("in the days", parts[0][3])
		self.assertTrue(can_read(self.WORK, "Guest"))

	def test_a_second_load_gives_the_same_parts(self):
		importer.load_work(self.WORK)
		first = self.get_parts()
		importer.load_work(self.WORK)

		self.assertEqual(self.get_parts(), first)
		self.assertEqual(self.get_work().version, 2)

	def test_a_new_text_takes_the_place_of_the_old_one(self):
		importer.load_work(self.WORK)
		self.write_file(RUTH.split(r"\c 2")[0])
		importer.load_work(self.WORK)

		self.assertEqual([part[0] for part in self.get_parts()], ["test-import/RUT.1"])

	def test_a_load_that_fails_changes_no_chapter(self):
		importer.load_work(self.WORK)
		before = self.get_parts()

		def fail_in_the_middle(*args, **values):
			frappe.db.delete("Bit Part", {"work": self.WORK})
			raise frappe.db.OperationalError

		failures = {
			"no file": lambda: self.file.unlink(),
			"the database": lambda: self.enterContext(
				patch.object(frappe.db, "bulk_insert", side_effect=fail_in_the_middle)
			),
		}
		for name, break_it in failures.items():
			with self.subTest(name):
				self.write_file(RUTH)
				break_it()
				with patch.object(frappe, "log_error") as log_error:
					importer.load_work(self.WORK)

				work = self.get_work()
				self.assertEqual((work.status, work.version), ("Failed", 1))
				self.assertTrue(work.reason)
				log_error.assert_called_once()
				self.assertEqual(self.get_parts(), before)
				self.assertTrue(can_read(self.WORK, "Guest"))

	def test_two_bibles_can_load_at_once(self):
		# New codes each time: the rows that another test deleted could still keep the two apart.
		works, site = [f"test-{uuid4()}" for _number in range(2)], frappe.local.site
		for work in works:
			self.add_work(work)
		frappe.db.commit()
		at_once = Barrier(2)

		def load(work: str):
			with frappe.init_site(site):
				frappe.connect()
				delete = frappe.db.delete

				def delete_and_wait(*args, **values):
					"""For the other one, which comes only when nothing keeps it away."""
					delete(*args, **values)
					with suppress(BrokenBarrierError):
						at_once.wait(timeout=0.5)

				with patch.object(frappe.db, "delete", delete_and_wait):
					importer.load_work(work)

		threads = [Thread(target=load, args=(work,)) for work in works]
		for thread in threads:
			thread.start()
		for thread in threads:
			thread.join()

		frappe.db.rollback()
		for work in works:
			self.assertEqual(frappe.db.get_value("Bit Work", work, ["status", "version"]), ("Ready", 1), work)

	def test_a_bible_that_was_deleted_meanwhile_stays_away(self):
		importer.load_work("test-none")
		self.assertFalse(frappe.db.exists("Bit Work", "test-none"))

		bible, text = self.get_work(), importer.read_bible(self.file)
		frappe.delete_doc("Bit Work", self.WORK)
		importer.store(bible, text)
		self.assertFalse(self.get_parts())


class TestCatalog(IntegrationTestCase):
	def test_every_bible_has_its_file_and_a_free_license(self):
		for bible in get_catalog():
			with self.subTest(bible["code"]):
				if bible["source_id"] not in FILES:
					self.assertTrue(zipfile.is_zipfile(get_file(bible["source_id"])))
				self.assertIn(bible["license"], ("Public Domain", "CC BY", "CC BY-SA"))
				if bible["license"] == "CC BY-SA":
					self.assertIn("https://creativecommons.org/licenses/by-sa/4.0/", bible["credit"])

	def test_every_recording_says_who_reads_and_where_each_chapter_is(self):
		for bible in get_catalog():
			for recording in bible.get("recordings", []):
				with self.subTest(bible=bible["code"], reader=recording["reader"]):
					self.assertTrue(recording["credit"])
					address = recording["address"].format(number="43", book="Jhn", chapter="003")
					self.assertRegex(
						address, r"^https://openbible\.com/audio/\w+/[A-Z]{3}_43_Jhn_003\w*\.mp3$"
					)
					for chapter in recording.get("left_out", []):
						self.assertIsNone(read_passage(chapter).verse)


class TestApi(IntegrationTestCase):
	def setUp(self):
		super().setUp()
		self.addCleanup(frappe.db.rollback)
		frappe.db.delete("Bit Work")
		self.enqueue = self.enterContext(patch.object(frappe, "enqueue"))

	def get_here(self) -> list[str]:
		return [bible["code"] for bible in api.get_catalog() if bible["is_here"]]

	def test_a_bible_is_added_once(self):
		self.assertEqual(self.get_here(), [])
		api.add_works(["kjv"])
		# A browser sends a list as text.
		api.add_works('["kjv"]')

		work = frappe.get_doc("Bit Work", "kjv")
		self.assertEqual((work.short_title, work.status, work.version), ("KJV", "Waiting", 0))
		self.enqueue.assert_called_once()
		self.assertEqual(self.get_here(), ["kjv"])

	def test_only_a_bible_of_the_catalog_can_be_added(self):
		self.assertRaises(frappe.ValidationError, api.add_works, ["../kjv"])
		self.enqueue.assert_not_called()

	def test_only_who_may_add_a_bible_gets_an_answer(self):
		api.add_works(["kjv"])
		website_user = make_user("bit-website-user@example.com", "Ruth")
		editor = make_user("bit-desk-user-2@example.com", "Mark", "Website Manager")
		manager = make_user("bit-desk-user@example.com", "Grace", "System Manager")
		self.enqueue.reset_mock()
		for user in ("Guest", website_user, editor):
			for call in (api.get_catalog, lambda: api.add_works(["kjv"]), lambda: api.load_again("kjv")):
				with self.subTest(user=user), self.set_user(user):
					self.assertRaises(frappe.PermissionError, call)
		self.enqueue.assert_not_called()

		with self.set_user(manager):
			api.load_again("kjv")
		self.enqueue.assert_called_once()
