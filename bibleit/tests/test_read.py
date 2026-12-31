# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The page /read, through Frappe's own page renderer, as a guest sees it."""

import re
from unittest.mock import patch
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import nowdate, set_request
from frappe.website.serve import get_response

from bibleit.api import groups, member
from bibleit.library import importer
from bibleit.library.usfm import convert
from bibleit.passages import OUR_WORDS
from bibleit.tests.users import make_user

JOHN = "\\id JHN\n\\h John\n\\toc3 Jhn\n" + "".join(
	f"\\c {chapter}\n\\p\n" + "".join(f"\\v {verse} Word {chapter}:{verse}\n" for verse in range(1, 21))
	for chapter in (1, 2, 3)
)
PSALMS = "\\id PSA\n\\h Psalms\n\\c 1\n\\q1\n\\v 1-2 Blessed\\f + \\ft Or, happy\\f*\n\\q2 is <the> man\n\\v 3 like a tree"
FIRST_JOHN = "\\id 1JN\n\\h 1 John\n\\c 1\n\\p\n\\v 1 From the beginning"


def add_bible(code: str, *books: str):
	bible = frappe.new_doc("Bit Work", title=f"{code} & more", short_title=code.upper(), language="en")
	bible.update({"source": "eBible.org", "who_can_read": "Everyone"})
	bible.insert(set_name=code)
	# Without its commit, so that the test can roll back.
	with patch.object(frappe.db, "commit"):
		importer.store(bible, importer.get_text([convert(book) for book in books]))


class ReadTestCase(IntegrationTestCase):
	def setUp(self):
		super().setUp()
		self.addCleanup(frappe.db.rollback)
		for work in frappe.get_all("Bit Work", pluck="name"):
			frappe.db.delete("Bit Work", {"name": work})
		frappe.db.set_single_value("Bit Settings", {"starting_bible": None, "list_in_search_engines": 0})
		self.enterContext(self.set_user("Guest"))
		# The counters of rate_limit need an address.
		self.enterContext(patch.object(frappe.local, "request_ip", "192.0.2.1"))

	def get(self, path: str):
		"""The answer to a request for the address."""
		set_request(path=f"/{path}")
		frappe.local.form_dict = frappe._dict()
		return get_response(path)

	def assert_shows(self, path: str, title: str, status: int = 200) -> str:
		answer = self.get(path)
		page = answer.get_data(as_text=True)
		self.assertEqual(answer.status_code, status, path)
		self.assertIn(f"<h1>{title}</h1>", page, path)
		return page


class TestAddresses(ReadTestCase):
	def setUp(self):
		super().setUp()
		with self.set_user("Administrator"):
			add_bible("one", PSALMS, JOHN, FIRST_JOHN)

	def test_each_form_of_an_address(self):
		for path, title in {
			"read": "John 1",
			"read/": "John 1",
			"read/JHN": "John 1",
			"read/JHN.3": "John 3",
			"read/one/JHN.2-3": "John 2",
			"read/one/JHN.3.16-18": "John 3",
			"read/one/PSA": "Psalm 1",
			"read/one": "one &amp; more",
		}.items():
			with self.subTest(path=path):
				self.assert_shows(path, title)

	def test_a_typed_passage_leads_to_its_own_address(self):
		for path, target in {
			"read/john 3:16": "/read/JHN.3.16",
			"read/jn 3 16": "/read/JHN.3.16",
			"read/one/John 3:16-18": "/read/one/JHN.3.16-18",
			"read/jhn.3": "/read/JHN.3",
			"read/1 jn 1": "/read/1JN.1",
			"read/psalm 1": "/read/PSA.1",
			"read/JOHN": "/read/JHN",
		}.items():
			with self.subTest(path=path):
				answer = self.get(path)
				self.assertEqual((answer.status_code, answer.headers.get("Location")), (302, target))

	def test_a_fault_in_an_address_is_said_and_never_hidden(self):
		unreadable, no_passage = "We could not read this address.", "The ONE has no such passage."
		for path, message in {
			"read/one/xyz": unreadable,
			"read/<script>alert(1)</script>": unreadable,
			"read/JHN.3.18-16": unreadable,
			"read/john 3:0": unreadable,
			"read/" + "1 " * 2000: unreadable,
			"read/one/JHN.3/JHN.4": unreadable,
			"read/JHN.4": no_passage,
			"read/JHN.3.21": no_passage,
			"read/GEN.1": no_passage,
			"read/two/JHN.3": "This link is for the TWO. This site does not have it, or you need to sign in to read it.",
		}.items():
			with self.subTest(path=path[:40]):
				page = self.assert_shows(path, "John 1", 404)
				self.assertIn(message, page)
				self.assertNotIn("<script>alert", page)

		self.assertIn('<a href="/read/one/JHN.3">Open it in the ONE</a>', page)

	def test_a_word_of_ours_is_no_bible_and_no_book(self):
		for word in (
			word for word in OUR_WORDS if word not in ("search", "notes", "today", "learn", "plan", "join")
		):
			with self.subTest(word=word):
				self.assert_shows(f"read/{word}", "John 1", 404)

	def test_a_bible_without_a_text_is_not_there(self):
		frappe.db.set_value("Bit Work", "one", "version", 0)
		for path in ("read", "read/one/JHN.3"):
			page = self.assert_shows(path, "This site has no Bible for guests yet")
			self.assertIn('href="/login?redirect-to=/read"', page)

		with self.set_user(make_user("bit-website-user@example.com", "Ruth")):
			self.assert_shows("read", "This site has no Bible yet")


class TestSeveralBibles(ReadTestCase):
	def setUp(self):
		super().setUp()
		with self.set_user("Administrator"):
			add_bible("one", JOHN)
			add_bible("two", FIRST_JOHN)

	def test_a_new_reader_chooses(self):
		page = self.assert_shows("read", "Which Bible do you read?")
		self.assertEqual(re.findall(r'<li><a href="([^"]+)"', page), ["/read/one/JHN.1", "/read/two/JHN.1"])
		# The app asks at once when the page did (frontend/src/data/place.ts).
		self.assertIn('id="which-bible"', page)

	def test_the_bible_for_new_readers_opens(self):
		frappe.db.set_single_value("Bit Settings", "starting_bible", "two")
		self.assert_shows("read", "1 John 1")
		self.assert_shows("read/1JN.1", "1 John 1")

	def test_the_bible_that_a_person_chose_opens(self):
		frappe.db.set_single_value("Bit Settings", {"starting_bible": "one", "list_in_search_engines": 1})
		noindex = '<meta name="robots" content="noindex">'
		with self.set_user("Administrator"):
			ruth = make_user("bit-website-user@example.com", "Ruth")

		with self.set_user(ruth):
			self.assert_shows("read", "John 1")
			member.save_bible("two")
			self.assert_shows("read", "1 John 1")
			self.assert_shows("read/1JN.1", "1 John 1")
			self.assert_shows("read/one/JHN.2", "John 2")
			# What search engines may list does not change with the person who looks.
			self.assertIn(noindex, self.get("read/two/1JN.1").get_data(as_text=True))
			self.assertNotIn(noindex, self.get("read/one/JHN.2").get_data(as_text=True))
		self.assert_shows("read", "John 1")

		with self.set_user(ruth):
			frappe.db.set_value("Bit Work", "two", "version", 0)
			self.assert_shows("read", "John 1")

	def test_whoever_never_chose_reads_on_in_the_bible_where_they_stopped(self):
		with self.set_user("Administrator"):
			ruth = make_user("bit-website-user@example.com", "Ruth")
		with self.set_user(ruth):
			member.save_place("two", "1JN.1.1")
			self.assert_shows("read", "1 John 1")
			member.save_bible("one")
			self.assert_shows("read", "John 1")

	def test_a_person_whose_bible_has_left_the_site_chooses_again(self):
		with self.set_user("Administrator"):
			add_bible("three", JOHN)
			ruth = make_user("bit-website-user@example.com", "Ruth")
		with self.set_user(ruth):
			member.save_bible("three")
			self.assert_shows("read", "John 1")
			frappe.delete_doc("Bit Work", "three", ignore_permissions=True)
			self.assert_shows("read", "Which Bible do you read?")


class TestChapter(ReadTestCase):
	def setUp(self):
		super().setUp()
		with self.set_user("Administrator"):
			add_bible("one", PSALMS, JOHN)

	def test_the_verses_of_the_passage_are_marked(self):
		for passage, marked in {
			"JHN.3.16-18": ["16", "17", "18"],
			"JHN.2.19-3.2": ["19", "20"],
			"JHN.3.20-25": ["20"],
			"PSA.1.2": ["1-2", "1-2"],
			"JHN.3": [],
		}.items():
			with self.subTest(passage=passage):
				page = self.get(f"read/one/{passage}").get_data(as_text=True)
				self.assertEqual(re.findall(r'<span class="is-passage"[^>]* data-v="([^"]+)"', page), marked)
				self.assertEqual(page.count('id="passage"'), bool(marked))

	def test_the_preview_has_the_reference_and_the_words(self):
		page = self.get("read/one/JHN.3.16-18").get_data(as_text=True)
		self.assertIn('<meta property="og:title" content="John 3:16-18, ONE">', page)
		self.assertIn('<meta name="description" content="Word 3:16 Word 3:17 Word 3:18">', page)
		self.assertIn(
			"<title>John 2:19-3:2, ONE</title>", self.get("read/JHN.2.19-3.2").get_data(as_text=True)
		)

		page = self.get("read/one/PSA.1").get_data(as_text=True)
		self.assertIn('content="Blessed is &lt;the&gt; man like a tree"', page)

	def test_the_preview_has_no_sign_of_the_printed_page(self):
		with self.set_user("Administrator"):
			add_bible("two", "\\id JHN\n\\h John\n\\c 1\n\\p\n\\v 1 \u00b6 In the beginning")
		page = self.get("read/two/JHN.1").get_data(as_text=True)
		self.assertIn('<meta name="description" content="In the beginning">', page)

	def test_a_verse_that_the_bible_leaves_out(self):
		with self.set_user("Administrator"):
			add_bible("two", "\\id JHN\n\\h John\n\\c 5\n\\p\n\\v 3 Many lay here\n\\v 5 One man")
		message = "The TWO has no such passage."
		page = self.assert_shows("read/two/JHN.5.4", "John 5")
		self.assertIn(message, page)
		self.assertNotIn('is-passage"', page)
		self.assertNotIn('#passage"', page)
		self.assertIn('<meta name="description" content="Many lay here One man">', page)

		page = self.assert_shows("read/two/JHN.5.4-5", "John 5")
		self.assertNotIn(message, page)
		self.assertIn('<meta name="description" content="One man">', page)

	def test_the_app_gets_the_chapter_from_the_page(self):
		page = self.get("read/one/JHN.3.16").get_data(as_text=True)
		self.assertRegex(page, '<div class="scripture"[^>]* data-chapter="one/JHN.3" data-version="1">')
		self.assertRegex(page, '<script type="module"[^>]* src="/assets/bibleit/frontend/')

	def test_the_links_lead_through_the_whole_bible(self):
		page = self.get("read/one/JHN.1").get_data(as_text=True)
		self.assertIn('<a href="/read/one/PSA.1" rel="prev">Psalm 1</a>', page)
		self.assertIn('<a href="/read/one/JHN.2" rel="next">John 2</a>', page)
		self.assertNotIn('rel="next"', self.get("read/one/JHN.3").get_data(as_text=True))

		books = self.get("read/one").get_data(as_text=True)
		self.assertEqual(len(re.findall(r'href="/read/one/\w+\.\d+"', books)), 4)

	def test_search_engines_list_only_what_the_site_lets_them(self):
		noindex, canonical = '<meta name="robots" content="noindex">', '/read/one/JHN.3">'
		self.assertIn(noindex, self.get("read/one/JHN.3").get_data(as_text=True))

		frappe.db.set_single_value("Bit Settings", "list_in_search_engines", 1)
		page = self.get("read/one/JHN.3.16").get_data(as_text=True)
		self.assertNotIn(noindex, page)
		self.assertRegex(page, f'<link rel="canonical" href="http[^"]+{canonical}')
		for path in ("read/one", "read/one/JHN.9", "read/xyz"):
			with self.subTest(path=path):
				self.assertIn(noindex, self.get(path).get_data(as_text=True))


class TestPlan(ReadTestCase):
	def setUp(self):
		super().setUp()
		with self.set_user("Administrator"):
			add_bible("one", PSALMS, JOHN)

	def add_plan(self, readings: str, **values) -> str:
		with self.set_user("Administrator"):
			plan = frappe.new_doc("Bit Plan", title="Three days", readings=readings, **values)
			return plan.insert(set_name=str(uuid4())).name

	def test_each_reading_is_a_link_with_its_name(self):
		name = self.add_plan("JHN.3 PSA.1\nJHN.1-2\nPSA.103.8-14 TOB.2", about="Read with a friend.")
		page = self.assert_shows(f"read/plan/{name}", "Three days")
		self.assertIn('<p class="about">Read with a friend.</p>', page)
		self.assertEqual(re.findall(r"<span>(Day \d+)</span>", page), ["Day 1", "Day 2", "Day 3"])
		self.assertEqual(
			re.findall(r'<a href="/read/([^"]+)">([^<]+)</a>', page),
			[
				("JHN.3", "John 3"),
				("PSA.1", "Psalm 1"),
				("JHN.1-2", "John 1-2"),
				("PSA.103.8-14", "Psalm 103:8-14"),
				("TOB.2", "TOB 2"),
			],
		)
		self.assertIn('<meta name="robots" content="noindex">', page)
		self.assertIn('<meta property="og:title" content="Three days">', page)
		self.assertIn('<meta property="og:description" content="Read with a friend.">', page)

	def test_a_plan_by_weeks(self):
		page = self.get(f"read/plan/{self.add_plan('JHN.1', pace='Week')}").get_data(as_text=True)
		self.assertIn("<span>Week 1</span>", page)
		self.assertNotIn('class="about"', page)

	def test_a_plan_that_its_maker_removed_still_shows(self):
		self.assert_shows(f"read/plan/{self.add_plan('JHN.1', removed=1)}", "Three days")

	def test_what_a_person_typed_is_text(self):
		name = self.add_plan("JHN.1")
		typed = '"></title><script>alert(1)</script>'
		# Past the cleaning that Frappe does on save.
		frappe.db.set_value("Bit Plan", name, {"title": typed, "about": typed})

		page = self.get(f"read/plan/{name}").get_data(as_text=True)
		self.assertNotIn("<script>alert", page)
		escaped = "&#34;&gt;&lt;/title&gt;&lt;script&gt;alert(1)&lt;/script&gt;"
		for part in (
			f"<h1>{escaped}</h1>",
			f"<title>{escaped}</title>",
			f'<p class="about">{escaped}</p>',
			f'<meta property="og:title" content="{escaped}">',
			f'<meta property="og:description" content="{escaped}">',
		):
			self.assertIn(part, page)

	def test_a_plan_that_is_not_there(self):
		for path in (f"read/plan/{uuid4()}", "read/plan/JHN.3", "read/plan/<script>alert(1)</script>"):
			with self.subTest(path=path):
				page = self.assert_shows(path, "This plan is no longer here", 404)
				self.assertNotIn("<script>alert", page)
				self.assertNotIn('class="scripture"', page)


class TestInvitation(ReadTestCase):
	def setUp(self):
		super().setUp()
		with self.set_user("Administrator"):
			add_bible("one", PSALMS, JOHN)
			verse = {"passage": "JHN.3.16", "bible": "one", "learn_by": nowdate()}
			readings = [f"{nowdate()} JHN.1-2 PSA.1"]
			self.group = groups.save(str(uuid4()), title="Tuesday group", readings=readings, verses=[verse])

	def test_an_invitation_shows_what_the_group_reads(self):
		page = self.assert_shows(f"read/join/{self.group['join_key']}", "Tuesday group")
		self.assertIn('<p class="about">Leader: Administrator</p>', page)
		self.assertEqual(
			re.findall(r'<a href="/read/([^"]+)">([^<]+)</a>', page),
			[("JHN.1-2", "John 1-2"), ("PSA.1", "Psalm 1"), ("JHN.3.16", "John 3:16")],
		)
		self.assertIn('<meta property="og:title" content="Tuesday group">', page)
		self.assertIn('<meta name="robots" content="noindex">', page)

	def test_what_a_leader_typed_is_text(self):
		typed = '"></title><script>alert(1)</script>'
		frappe.db.set_value("Bit Group", self.group["name"], "title", typed)
		frappe.db.set_value("Bit Group Member", {"parent": self.group["name"]}, "first_name", typed)
		page = self.get(f"read/join/{self.group['join_key']}").get_data(as_text=True)
		self.assertNotIn("<script>alert", page)
		self.assertEqual(page.count("&lt;script&gt;alert(1)"), 4)

	def test_an_invitation_that_no_longer_works(self):
		for key in ("", self.group["name"], "<script>alert(1)</script>"):
			with self.subTest(key):
				page = self.assert_shows(
					f"read/join/{key}", "This invitation no longer works. Ask for a new link.", 404
				)
				self.assertNotIn("Tuesday group", page)
				self.assertNotIn("<script>alert", page)


class TestAppFiles(ReadTestCase):
	def test_the_page_that_a_phone_keeps_has_no_words(self):
		with self.set_user("Administrator"):
			add_bible("one", JOHN)
		set_request(path="/read", query_string="shell")
		frappe.local.form_dict = frappe._dict(shell="")
		page = get_response("read").get_data(as_text=True)
		self.assertIn("<title>Bibleit</title>", page)
		self.assertIn('class="opening"', page)
		self.assertNotIn("Word 1:1", page)

	def test_other_servers_do_not_learn_from_which_site_a_request_comes(self):
		with self.set_user("Administrator"):
			add_bible("one", JOHN)
		for path in ("read/one/JHN.3", "read/plans"):
			self.assertIn(
				'<meta name="referrer" content="same-origin">', self.get(path).get_data(as_text=True)
			)

	def test_the_addresses_that_only_the_app_knows_open_it(self):
		with self.set_user("Administrator"):
			add_bible("one", JOHN)
		for path in ("read/search", "read/notes", "read/today", "read/plan", "read/plan/", "read/group/1"):
			with self.subTest(path):
				answer = self.get(path)
				self.assertEqual(answer.status_code, 200)
				self.assertIn('class="opening"', answer.get_data(as_text=True))

	def test_the_worker_keeps_the_files_of_the_build_and_gets_no_cookies(self):
		answer = self.get("read-sw.js")
		worker = answer.get_data(as_text=True)
		self.assertIn("javascript", answer.headers["Content-Type"])
		self.assertIn("public", frappe.local.response_headers["Cache-Control"])
		self.assertNotIn('const VERSION = "dev"', worker)
		self.assertRegex(worker, r'"/assets/bibleit/frontend/assets/index-[^"]+\.js"')
