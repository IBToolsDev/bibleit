# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""A Bible that a church brings itself: from its file to those who may read it."""

import io
import zipfile
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import nowdate

from bibleit.api import groups
from bibleit.api import library as api
from bibleit.api.boot import get_boot
from bibleit.library import can_read, importer
from bibleit.patches.v1_0 import open_the_catalog_to_everyone
from bibleit.tests.test_read import ReadTestCase
from bibleit.tests.users import make_user

RUTH = "\\id RUT\n\\h Ruth\n\\c 1\n\\p\n" + "".join(f"\\v {verse} Ruth {verse}\n" for verse in range(1, 23))
JUDE = "\\id JUD\n\\toc1 The Letter of Jude\n\\c 1\n\\p\n\\v 1 Jude\n\\v 2-25 Mercy and <peace>"


def make_zip(files: dict[str, str | bytes], is_damaged: bool = False, has_password: bool = False) -> bytes:
	content = io.BytesIO()
	with zipfile.ZipFile(content, "w", zipfile.ZIP_DEFLATED) as file:
		for name, text in files.items():
			file.writestr(name, text)
	data = bytearray(content.getvalue())
	if is_damaged:
		# The first byte of the packed text, behind the header of 30 bytes and the name.
		data[30 + len(next(iter(files)))] = 0xFF
	if has_password:
		# The sign for it is in the list at the end of the zip.
		data[data.index(b"PK\x01\x02") + 8] |= 1
	return bytes(data)


def make_file(files: dict[str, str | bytes], is_private: int = 1) -> str:
	"""Upload a zip with these files, and give its address."""
	return upload(make_zip(files), is_private)


def upload(content: bytes, is_private: int = 1) -> str:
	file = {"doctype": "File", "file_name": "bible.zip", "is_private": is_private, "content": content}
	return frappe.get_doc(file).insert().file_url


class OwnBibleTestCase(IntegrationTestCase):
	def setUp(self):
		super().setUp()
		self.addCleanup(frappe.db.rollback)
		self.enterContext(patch.object(frappe.db, "commit"))
		self.enqueue = self.enterContext(patch.object(frappe, "enqueue"))
		self.log_error = self.enterContext(patch.object(frappe, "log_error"))

	def add(self, file: str, **values):
		bible = {"title": "Our Bible", "short_title": "Our Own", "language": "en", "credit": "© Our Church"}
		return frappe.new_doc("Bit Work", file=file, **bible | values).insert()

	def load(self, *files: str | bytes, names: tuple[str, ...] = ()):
		"""Add a Bible with these files, and load it."""
		names = names or [f"{number:02}.usfm" for number in range(len(files))]
		work = self.add(make_file(dict(zip(names, files, strict=True))))
		importer.load_work(work.name)
		return work.reload()


class TestFile(OwnBibleTestCase):
	def test_a_zip_becomes_a_bible(self):
		work = self.load(RUTH, JUDE)

		self.assertEqual((work.name, work.kind, work.source), ("our-own", "Bible", "Own file"))
		self.assertEqual((work.status, work.version, work.reason), ("Ready", 1, None))
		self.assertEqual(work.report, "Books: 2, chapters: 2, verses: 47")
		books = frappe.parse_json(work.books)
		self.assertEqual([book["name"] for book in books], ["Ruth", "The Letter of Jude"])
		self.assertIn("&lt;peace&gt;", frappe.db.get_value("Bit Part", "our-own/JUD.1", "content"))

	def test_what_programs_make_of_the_standard(self):
		foreword, notes = "\\id FRT\n\\p A word before", "\\id XXA\n\\c 1\n\\p\n\\v 1 Notes"
		mark = "\N{ZERO WIDTH NO-BREAK SPACE}"
		for case, files, order in (
			("numbers in the names", {"08JUD.SFM": JUDE, "66RUT.SFM": RUTH}, ["JUD", "RUT"]),
			("numbers of one digit", {"2.usfm": JUDE, "10.usfm": RUTH}, ["JUD", "RUT"]),
			("numbers in two folders", {"OT/8.usfm": RUTH, "NT/66.usfm": JUDE}, ["RUT", "JUD"]),
			("numbers for each folder", {"OT/1.usfm": RUTH, "NT/1.usfm": JUDE}, ["RUT", "JUD"]),
			("no numbers", {"text/JUD.usfm": JUDE, "text/RUT.usfm": RUTH}, ["RUT", "JUD"]),
			("one file", {"bible.usfm": f"{mark}{RUTH}{mark}{JUDE}"}, ["RUT", "JUD"]),
			("one file of an old Mac", {"bible.usfm": (RUTH + JUDE).replace("\n", "\r")}, ["RUT", "JUD"]),
			("more than the Bible", {"1.usfm": foreword, "2.usfm": RUTH, "3.usfm": notes}, ["RUT"]),
			("a Mac", {"__MACOSX/._1.usfm": b"\0\xff", "1.usfm": RUTH, "readme.txt": b"\xff"}, ["RUT"]),
		):
			with self.subTest(case):
				work = self.load(*files.values(), names=tuple(files))
				self.assertEqual(work.reason, None)
				self.assertEqual([book["code"] for book in frappe.parse_json(work.books)], order)

	def test_what_is_wrong_is_said_and_changes_nothing(self):
		work = self.load(RUTH)
		parts = frappe.get_all("Bit Part", {"work": work.name}, ["name", "content", "modified"])
		no_zip = "The file is no zip, or it is damaged or has a password."
		for file, reason in (
			(upload(b"Not a zip"), no_zip),
			(upload(make_zip({"1.usfm": RUTH}, is_damaged=True)), no_zip),
			(upload(make_zip({"1.usfm": RUTH}, has_password=True)), no_zip),
			(make_file({"1.txt": RUTH}), "No file in the zip has a chapter in USFM."),
			(
				make_file({"1.usfm": "\\id FRT\n\\p A word before"}),
				"No file in the zip has a chapter in USFM.",
			),
			(make_file({"1.usfm": RUTH, "2.usfm": RUTH}), "The zip has the book RUT twice."),
			(make_file({"1.usfm": RUTH + "\\c 2\n\\p Later"}), "Ruth 2 has no verses."),
			(make_file({"ruth.usfm": RUTH.encode("utf-16")}), "ruth.usfm is no book in USFM"),
			(make_file({"ruth.usfm": RUTH.replace("\\id RUT", "")}), "ruth.usfm is no book in USFM"),
		):
			with self.subTest(reason):
				work.update({"file": file}).save()
				importer.load_work(work.name)
				work.reload()

				self.assertEqual((work.status, work.version), ("Failed", 1))
				self.assertIn(reason, work.reason)
				found = frappe.get_all("Bit Part", {"work": work.name}, ["name", "content", "modified"])
				self.assertEqual(found, parts)
		self.log_error.assert_not_called()

	def test_a_zip_with_too_much_in_it_stays_out(self):
		with patch.object(importer, "MOST_BYTES", 100):
			self.assertIn("more than 100 MB", self.load(RUTH).reason)

	def test_a_bible_needs_the_verse_numbers_of_the_kjv(self):
		def make_psalms(number: int) -> str:
			"""The first psalms, each with one verse too many, as where the title counts as a verse."""
			chapters = (f"\\c {psalm}\n\\p\n\\v 1-200 Words\n" for psalm in range(1, number + 1))
			return "\\id PSA\n\\h Psalms\n" + "".join(chapters)

		work = self.load(RUTH, make_psalms(2))
		self.assertEqual(work.status, "Ready")
		self.assertIn("than in the King James Version: Psalms 1, Psalms 2", work.report)

		work = self.load(RUTH, make_psalms(11))
		self.assertEqual((work.status, work.version), ("Failed", 0))
		self.assertIn("for example in Psalms 1.", work.reason)


class TestRecord(OwnBibleTestCase):
	def test_the_code_comes_from_the_short_title(self):
		file = make_file({"1.usfm": RUTH})
		for short_title, code in (
			("RVR 1960", "rvr-1960"),
			("RVR (1960)", "rvr-1960-2"),
			# The first of these can still come from the catalog, and the others mean something else in an address.
			("BSB", "bsb-2"),
			("Today", "today-2"),
			("Mal", "mal-2"),
			("العربية", "bible"),
		):
			with self.subTest(short_title):
				self.assertEqual(self.add(file, short_title=short_title).name, code)

	def test_the_file_is_private(self):
		work = self.add(make_file({"1.usfm": RUTH}, is_private=0))

		self.assertTrue(work.file.startswith("/private/files/"))
		file = frappe.get_doc("File", {"file_url": work.file})
		self.assertEqual((file.is_private, file.attached_to_name), (1, work.name))
		self.assertTrue(Path(file.get_full_path()).exists())
		with self.set_user(make_user("bit-website-user@example.com", "Ruth")):
			self.assertFalse(file.has_permission("read"))

	def test_a_file_is_needed_and_each_new_one_is_loaded(self):
		for file in (None, "/private/files/none.zip", "https://example.com/bible.zip"):
			with self.subTest(file), self.assertRaises(frappe.ValidationError):
				self.add(file)
		self.enqueue.assert_not_called()

		work = self.add(make_file({"1.usfm": RUTH}))
		self.assertEqual(self.enqueue.call_count, 1)
		work.update({"title": "Another title"}).save()
		self.assertEqual(self.enqueue.call_count, 1)
		work.update({"file": make_file({"1.usfm": JUDE})}).save()
		self.assertEqual(self.enqueue.call_count, 2)

	def test_the_newest_file_counts(self):
		work = self.add(make_file({"1.usfm": RUTH}))
		old, text = work.reload(), importer.read_own_bible(work.file)
		new = frappe.get_doc("Bit Work", work.name)
		new.update({"file": make_file({"1.usfm": JUDE})}).save()
		importer.load_work(work.name)

		# The load of the first file took longer.
		importer.store(old, text)
		self.assertEqual(frappe.get_all("Bit Part", {"work": work.name}, pluck="name"), ["our-own/JUD.1"])

	def test_the_bibles_from_before_stay_open_to_everyone(self):
		own, old = self.add(make_file({"1.usfm": RUTH})).name, "test-old"
		bible = {"title": "Old", "short_title": "Old", "language": "en", "source": "eBible.org"}
		frappe.new_doc("Bit Work", **bible).insert(set_name=old)
		open_the_catalog_to_everyone.execute()

		found = frappe.get_all(
			"Bit Work", {"name": ["in", [own, old]]}, ["name", "who_can_read"], as_list=True
		)
		self.assertEqual(dict(found), {own: "Signed-in people", old: "Everyone"})


class TestWhoCanRead(ReadTestCase):
	"""A guest gets the text by no way, and nobody tells them that it is here."""

	def setUp(self):
		super().setUp()
		self.enterContext(patch.object(frappe.db, "commit"))
		self.enterContext(patch.object(frappe, "enqueue"))
		with self.set_user("Administrator"):
			file = make_file({"1.usfm": RUTH})
			own = {
				"title": "Our Bible",
				"short_title": "Own",
				"language": "en",
				"file": file,
				"credit": "© Us",
			}
			frappe.new_doc("Bit Work", **own).insert()
			importer.load_work("own")
		self.member = make_user("bit-website-user@example.com", "Ruth")

	def test_whoever_signs_in_reads_it(self):
		with self.set_user(self.member):
			self.assertTrue(can_read("own", self.member))
			self.assertEqual(
				[(bible["name"], bible["who_can_read"]) for bible in get_boot()["bibles"]],
				[("own", "Signed-in people")],
			)
			self.assertIn("Ruth 1", api.get_chapters("own", "RUT.1")["chapters"]["RUT.1"])
			self.assertIn("Ruth 1", self.assert_shows("read/own/RUT.1", "Ruth 1"))

	def test_a_guest_gets_it_nowhere(self):
		frappe.db.set_single_value("Bit Settings", "starting_bible", "own")
		self.assertFalse(can_read("own", "Guest"))
		boot = get_boot()
		self.assertEqual((boot["bibles"], boot["starting_bible"]), ([], None))
		for call in (
			lambda: api.get_chapters("own", "RUT.1"),
			lambda: api.get_passages("own", "RUT.1.1"),
			lambda: api.search("own", "Ruth"),
		):
			self.assertRaises(frappe.DoesNotExistError, call)
		self.assertEqual(api.get_helps("own", "RUT"), {})
		for path in ("read", "read/own", "read/own/RUT.1", "read/own/RUT.1.1", "read/RUT.1"):
			with self.subTest(path):
				page = self.assert_shows(path, "This site has no Bible for guests yet")
				self.assertNotIn("Ruth 1", page)
				self.assertNotIn("Our Bible", page)

	def test_an_invitation_does_not_name_it(self):
		verse = {"passage": "RUT.1.16", "bible": "own", "learn_by": nowdate()}
		with self.set_user(self.member):
			key = groups.save(str(uuid4()), title="Sunday class", verses=[verse])["join_key"]
			self.assertEqual(groups.get_invitation(key)["verse"], verse)

		self.assertEqual(groups.get_invitation(key)["verse"], {**verse, "bible": ""})
		# The app shows it, although a guest has no Bible here.
		page = self.get(f"read/join/{key}")
		self.assertEqual(page.status_code, 200)
		self.assertNotIn("no Bible", page.get_data(as_text=True))

	def test_it_can_be_for_everyone(self):
		frappe.db.set_value("Bit Work", "own", "who_can_read", "Everyone")
		self.assertIn("Ruth 1", self.assert_shows("read/own/RUT.1", "Ruth 1"))
