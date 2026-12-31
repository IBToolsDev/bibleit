# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The records that hold the Bibles, and who may read them."""

import frappe
from frappe.tests import IntegrationTestCase

from bibleit.library import can_read
from bibleit.tests.users import make_user

DOCTYPES = ("Bit Work", "Bit Part")


def make_work(code: str, **values) -> str:
	work = {"doctype": "Bit Work", "title": code.title(), "short_title": code, "language": "en", "version": 1}
	work |= {"source": "eBible.org", "who_can_read": "Everyone"}
	return frappe.get_doc(work | values).insert(set_name=code).name


def make_part(work: str, passage: str) -> str:
	part = {"doctype": "Bit Part", "work": work, "content": "<p>In the beginning</p>"}
	return frappe.get_doc(part).insert(set_name=f"{work}/{passage}").name


class LibraryTestCase(IntegrationTestCase):
	def setUp(self):
		super().setUp()
		self.addCleanup(frappe.db.rollback)


class TestWork(LibraryTestCase):
	def test_a_code_has_only_letters_that_an_address_can_carry(self):
		self.assertEqual(make_work("test_ps-110"), "test_ps-110")
		for code in ("Test", "test bible", "test/two", "tést", "test."):
			with self.subTest(code=code), self.assertRaises(frappe.ValidationError):
				make_work(code)

	def test_a_code_has_no_other_meaning_in_an_address(self):
		for code in ("today", "words", "jhn", "tob"):
			with self.subTest(code=code), self.assertRaises(frappe.ValidationError):
				make_work(code)

	def test_a_code_never_changes(self):
		work, other = make_work("test-one"), make_work("test-two")
		for new, merge in (("test-new", False), (other, True)):
			with self.subTest(merge=merge), self.assertRaises(frappe.ValidationError):
				frappe.rename_doc("Bit Work", work, new, merge=merge, force=True)

		self.assertTrue(frappe.db.exists("Bit Work", work))

	def test_a_deleted_bible_takes_its_chapters_and_the_setting_with_it(self):
		work, other = make_work("test-one"), make_work("test-two")
		make_part(work, "GEN.1")
		kept = make_part(other, "GEN.1")
		for starting_bible, expected in ((other, other), (work, None)):
			frappe.db.set_single_value("Bit Settings", "starting_bible", starting_bible)
			frappe.delete_doc("Bit Work", work)

			self.assertEqual(
				frappe.get_all("Bit Part", {"work": ("in", (work, other))}, pluck="name"), [kept]
			)
			found = frappe.db.get_single_value("Bit Settings", "starting_bible")
			self.assertEqual(found or None, expected)
			work = make_work("test-one")


class TestCanRead(LibraryTestCase):
	def test_a_bible_is_free_to_all_once_its_text_was_loaded(self):
		waiting, loaded = make_work("test-waiting", version=0), make_work("test-loaded", status="Getting")
		for user in ("Guest", make_user("bit-website-user@example.com", "Ruth"), "Administrator"):
			with self.subTest(user=user):
				self.assertFalse(can_read(waiting, user))
				self.assertFalse(can_read("test-none", user))
				self.assertTrue(can_read(loaded, user))

	def test_only_a_system_manager_reaches_the_records(self):
		make_part(make_work("test-loaded"), "GEN.1")
		website_user = make_user("bit-website-user@example.com", "Ruth")
		editor = make_user("bit-desk-user-2@example.com", "Mark", "Website Manager")
		manager = make_user("bit-desk-user@example.com", "Grace", "System Manager")
		for doctype in DOCTYPES:
			for user in ("Guest", website_user, editor):
				with self.subTest(doctype=doctype, user=user), self.set_user(user):
					self.assertRaises(frappe.PermissionError, frappe.get_list, doctype)

			with self.set_user(manager):
				self.assertTrue(frappe.get_list(doctype))

	def test_nobody_changes_a_chapter_by_hand(self):
		make_part(make_work("test-loaded"), "GEN.1")
		manager = make_user("bit-desk-user@example.com", "Grace", "System Manager")
		for right in ("write", "create", "delete", "export", "share"):
			self.assertFalse(frappe.has_permission("Bit Part", right, user=manager), right)

	def test_the_table_of_the_chapters_is_compressed(self):
		"""Frappe reads the row format only when it makes the table, and a Bible is half as big with it."""
		status = frappe.db.sql("show table status like 'tabBit Part'", as_dict=True)
		self.assertEqual(status[0].Row_format, "Compressed")
