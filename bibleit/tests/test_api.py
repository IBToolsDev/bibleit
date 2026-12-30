# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""What the app at /read asks the server for, as a guest and as a signed-in person."""

from unittest.mock import patch

import frappe
from frappe.utils import set_request

from bibleit.api.boot import get_boot
from bibleit.api.library import get_chapters, search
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
						"cross_references",
						"starting_bible",
						"can_add_bibles",
						"can_sign_up",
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


class TestSearch(ReadTestCase):
	def setUp(self):
		super().setUp()
		with self.set_user("Administrator"):
			add_bible("one", JOHN, FIRST_JOHN)
		set_request(path="/", method="GET")
		frappe.cache.delete(frappe.cache.make_key("rl:bibleit.api.library.search:192.0.2.1") + b":60")

	def test_one_answer_holds_the_counts_and_the_next_50_verses(self):
		found = search("one", "Word")
		self.assertEqual((found["together"], found["counts"]), (True, {"together": 60, "all": 60}))
		self.assertEqual(found["books"], [("JHN", 60)])
		self.assertEqual((len(found["verses"]), found["verses"][0]), (50, ["JHN.1.1", "Word 1:1"]))
		self.assertEqual([verse[0] for verse in search("one", "word", offset=59)["verses"]], ["JHN.3.20"])
		self.assertEqual(search("one", "word", book="1JN")["verses"], [])

	def test_words_that_stand_apart_are_found_too(self):
		found = search("one", "beginning the")
		self.assertEqual((found["together"], found["counts"]), (False, {"together": 0, "all": 1}))
		self.assertEqual(found["verses"], [["1JN.1.1", "From the beginning"]])
		self.assertEqual(search("one", "beginning the", together=True)["verses"], [])
		self.assertEqual(search("one", "...")["counts"], {"together": 0, "all": 0})

	def test_a_bible_that_nobody_may_read_is_not_searched(self):
		frappe.db.set_value("Bit Work", "one", "version", 0)
		for work in ("one", "two"):
			with self.subTest(work=work), self.assertRaises(frappe.DoesNotExistError):
				search(work, "word")

	def test_the_121st_search_in_a_minute_waits(self):
		with patch("bibleit.api.library.search_bible"):
			for _number in range(120):
				search("one", "word")
			with self.assertRaises(frappe.RateLimitExceededError):
				search("one", "word")
