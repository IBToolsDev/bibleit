# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""What the app at /read asks the server for, as a guest and as a signed-in person."""

from unittest.mock import patch

import frappe
from frappe.auth import CookieManager
from frappe.tests import IntegrationTestCase
from frappe.translate import get_user_lang
from frappe.utils import set_request

from bibleit.api import member
from bibleit.api.boot import get_boot
from bibleit.api.library import get_chapters, search
from bibleit.jobs.limits import end_stuck_counters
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
						"studies",
						"topics",
						"words",
						"interlinear",
						"starting_bible",
						"can_add_bibles",
						"can_sign_up",
						"manual_url",
						"lang",
						"languages",
						"rtl",
						"translations",
					},
				)
				text = frappe.as_json(boot)
				for private in ("bit-website-user", "bit-desk-user", "csrf", "token"):
					self.assertNotIn(private, text)

	def test_a_bible_of_the_catalog_says_who_reads_it_aloud(self):
		with self.set_user("Administrator"):
			add_bible("bsb", JOHN)
		with self.set_user("Guest"):
			bibles = {bible["name"]: bible for bible in get_boot()["bibles"]}

		self.assertEqual(bibles["bsb"]["recordings"][0]["reader"], "Bob Souer")
		self.assertEqual(bibles["one"]["recordings"], [])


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


class TestPlace(ReadTestCase):
	def setUp(self):
		super().setUp()
		with self.set_user("Administrator"):
			add_bible("one", JOHN)
			add_bible("two", JOHN)
			self.people = [make_user(f"bit-{name}@example.com", name.title()) for name in ("ruth", "daniel")]

	def test_a_person_finds_their_place_on_another_device(self):
		ruth, daniel = self.people
		with self.set_user(ruth):
			self.assertEqual(member.get_place(), {"bible": None})
			member.save_place("one", "JHN.1.4")
			time = member.save_place("one", "JHN.2.5")
			place = {"work": "one", "passage": "JHN.2.5", "time": time}
			self.assertEqual(member.get_place(), {**place, "bible": None})

			member.save_bible("two")
			self.assertEqual(member.get_place(), {**place, "bible": "two"})
		with self.set_user(daniel):
			self.assertEqual(member.get_place(), {"bible": None})
			member.save_bible("one")
			self.assertEqual(member.get_place(), {"bible": "one"})

	def test_a_bible_that_has_left_the_site_is_not_the_own_one(self):
		with self.set_user(self.people[0]):
			member.save_bible("two")
			frappe.db.set_value("Bit Work", "two", "version", 0)
			self.assertEqual(member.get_place(), {"bible": None})

	def test_only_a_verse_of_a_bible_of_the_site(self):
		with self.set_user("Administrator"):
			add_bible("lists", JOHN)
			frappe.db.set_value("Bit Work", "lists", "kind", "Cross-references")
		with self.set_user(self.people[0]):
			for work, passage in (("three", "JHN.1.4"), ("one", "JHN.1"), ("one", "<script>")):
				with self.subTest(passage), self.assertRaises(frappe.ValidationError):
					member.save_place(work, passage)
			for work in ("three", "lists", "", "%"):
				with self.subTest(work), self.assertRaises(frappe.ValidationError):
					member.save_bible(work)

	def test_a_guest_keeps_it_on_the_phone(self):
		for method in (member.save_place, member.save_bible, member.get_place):
			with self.set_user("Guest"), self.assertRaises(frappe.PermissionError):
				frappe.is_whitelisted(method)


class TestLanguage(ReadTestCase):
	def setUp(self):
		super().setUp()
		with self.set_user("Administrator"):
			self.ruth = make_user("bit-ruth@example.com", "Ruth")

	def test_the_languages_of_the_app_have_their_own_names(self):
		self.assertEqual(
			get_boot()["languages"],
			[{"name": "en", "title": "English"}, {"name": "es", "title": "Español"}],
		)

	def test_a_person_keeps_it_with_the_account(self):
		with self.set_user(self.ruth):
			member.save_language("es")
			self.assertEqual(get_user_lang(), "es")

	def test_a_guest_keeps_it_in_the_cookie_of_frappe(self):
		with self.set_user("Guest"):
			set_request(method="POST", path="/api/method/bibleit.api.member.save_language")
			frappe.local.cookie_manager = CookieManager()
			member.save_language("es")
			self.assertEqual(frappe.local.cookie_manager.cookies["preferred_language"]["value"], "es")
		self.assertNotEqual(frappe.db.get_value("User", "Guest", "language"), "es")

	def test_only_a_language_of_the_app(self):
		for user in (self.ruth, "Guest"):
			with self.subTest(user), self.set_user(user), self.assertRaises(frappe.ValidationError):
				member.save_language("de")


class TestLimits(IntegrationTestCase):
	def test_a_counter_of_requests_without_an_end_goes(self):
		stuck, ending = (frappe.cache.make_key(f"rl:bibleit.api.test:{address}") for address in "ab")
		self.addCleanup(frappe.cache.delete, stuck, ending)
		frappe.cache.incrby(stuck, 1200)
		frappe.cache.setex(ending, 60, 3)

		end_stuck_counters()
		self.assertIsNone(frappe.cache.get(stuck))
		self.assertEqual(int(frappe.cache.get(ending)), 3)
