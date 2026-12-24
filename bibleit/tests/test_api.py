# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""What the app at /read asks the server for, as a guest and as a signed-in person."""

import frappe

from bibleit.api.boot import get_boot
from bibleit.api.library import get_chapters
from bibleit.tests.test_read import FIRST_JOHN, JOHN, ReadTestCase, add_bible
from bibleit.tests.users import make_user


class TestBoot(ReadTestCase):
	def setUp(self):
		super().setUp()
		with self.set_user("Administrator"):
			add_bible("one", JOHN)
			self.website_user = make_user("bit-website-user@example.com", "Ruth")
			self.manager = make_user("bit-desk-user@example.com", "Grace", "System Manager")

	def test_it_has_what_the_app_needs_and_nothing_of_the_person(self):
		for user, can_add in (("Guest", False), (self.website_user, False), (self.manager, True)):
			with self.subTest(user=user), self.set_user(user):
				boot = get_boot()
				self.assertEqual([bible["name"] for bible in boot["bibles"]], ["one"])
				self.assertEqual(boot["bibles"][0]["version"], 1)
				self.assertEqual(boot["can_add_bibles"], can_add)
				self.assertEqual(
					set(boot),
					{
						"bibles",
						"starting_bible",
						"can_add_bibles",
						"manual_url",
						"lang",
						"rtl",
						"translations",
					},
				)
				text = frappe.as_json(boot)
				for private in ("bit-website-user", "bit-desk-user", "csrf", "token"):
					self.assertNotIn(private, text)


class TestChapters(ReadTestCase):
	def setUp(self):
		super().setUp()
		with self.set_user("Administrator"):
			add_bible("one", JOHN, FIRST_JOHN)

	def test_a_chapter_or_a_whole_book(self):
		for passage, chapters in {
			"JHN.3": ["JHN.3"],
			"JHN": ["JHN.1", "JHN.2", "JHN.3"],
			"1JN": ["1JN.1"],
		}.items():
			with self.subTest(passage=passage):
				answer = get_chapters("one", passage)
				self.assertEqual(list(answer["chapters"]), chapters)
				self.assertEqual(answer["version"], 1)
		self.assertIn("Word 3:16", get_chapters("one", "JHN.3")["chapters"]["JHN.3"])

	def test_what_is_not_there(self):
		for work, passage in (
			("two", "JHN.3"),
			("one", "JHN.4"),
			("one", "GEN"),
			("one", "%"),
			("one", "JHN.%"),
			("%", "JHN.3"),
			("one", ""),
		):
			with self.subTest(work=work, passage=passage), self.assertRaises(frappe.DoesNotExistError):
				get_chapters(work, passage)

	def test_a_bible_without_a_text_is_not_there(self):
		frappe.db.set_value("Bit Work", "one", "version", 0)
		with self.assertRaises(frappe.DoesNotExistError):
			get_chapters("one", "JHN.3")
