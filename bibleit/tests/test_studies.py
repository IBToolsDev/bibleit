# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The study notes and the dictionary: read from their files, loaded, and given to everyone."""

import html
import json
import re
import zipfile
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import frappe
from frappe.tests import UnitTestCase
from frappe.utils import set_request

from bibleit.api.boot import get_boot
from bibleit.api.library import find_articles, get_chapters, get_helps, get_passages, search
from bibleit.library import dictionary, importer, study_notes
from bibleit.library.catalog import get_catalog, get_file
from bibleit.library.search import fold
from bibleit.library.study import HTMLReader, list_chapters
from bibleit.passages import BOOKS, EXTRA_BOOKS, read_passage
from bibleit.tests.test_read import JOHN, ReadTestCase, add_bible

PLAIN_TAG = re.compile(
	r"</?(?:p|h2|h3|ul|ol|li|em|strong|sup|sub|table|tbody|tr|th|td|blockquote)>|<br>|</a>"
	r'|<ol start="\d+">|<(?:span|em) class="nd">|</span>|<a href="/read/([^"]+)">|<a data-article="([^"]+)">'
)
ITEM = '<item name="{}"><title>{}</title><refs>{}</refs><body>{}</body></item>'


def read_signs(source: str) -> str:
	"""Every letter and sign of a text, without its tags and spaces. It shares no code with the readers."""
	return "".join(html.unescape(re.sub(r"<[^>]*>", "", source)).split())


def read_entries(chapters: dict[str, str]) -> dict[str, list[dict]]:
	return {name: json.loads(part) for name, part in chapters.items()}


class StudyTestCase(UnitTestCase):
	"""What is true of both files."""

	def assert_entries_stand_in_their_chapters(self, chapters: dict[str, list[dict]]):
		places = {}
		for name, entries in chapters.items():
			for entry in entries:
				places.setdefault(json.dumps(entry), []).append(name)
		for entry, names in places.items():
			passage = read_passage(json.loads(entry)["passage"])
			expected = [
				f"{passage.book}.{number}" for number in range(passage.chapter, passage.last_chapter + 1)
			]
			self.assertEqual(names, expected, entry)

	def assert_short_passages_come_first(self, chapters: dict[str, list[dict]]):
		for name, entries in chapters.items():
			passages = [read_passage(entry["passage"]) for entry in entries]
			lengths = [
				passage.last_verse - passage.verse
				for passage in passages
				if passage.chapter == passage.last_chapter
			]
			self.assertEqual(lengths, sorted(lengths), name)

	def assert_html_is_ours(self, texts: list[str], articles: dict[str, dict]):
		for text in texts:
			for tag in re.findall(r"<[^>]*>?", text):
				match = PLAIN_TAG.fullmatch(tag)
				self.assertTrue(match, tag)
				self.assertTrue(match[1] is None or read_passage(match[1]), tag)
				self.assertTrue(match[2] is None or match[2] in articles, tag)
			HTMLReader(text)

	def assert_names_differ(self, articles: dict[str, dict]):
		"""MariaDB takes small and capital letters, and letters with and without an accent, for the same."""
		self.assertEqual([name for name in articles if not re.fullmatch(r"[A-Za-z0-9-]{1,100}", name)], [])
		self.assertEqual([name for name, times in Counter(map(str.upper, articles)).items() if times > 1], [])


class TestTyndaleNotes(StudyTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		path = get_file("tyndale_open-studynotes")
		chapters, cls.articles, cls.counts = study_notes.convert(path)
		cls.chapters = read_entries(chapters)
		cls.notes = {
			(entry["passage"], entry["html"]): None
			for entries in cls.chapters.values()
			for entry in entries
			if "html" in entry
		}
		with zipfile.ZipFile(path) as file:
			cls.sources = {
				name: re.findall(
					r'<item name="([^"]+)".*?<body>(.*?)</body>',
					file.read(f"Tyndale Open Study Notes/{name}.xml").decode(),
					re.DOTALL,
				)
				for name in ("StudyNotes", "ThemeNotes", "Profiles", "BookIntros")
			}

	def test_every_note_and_article_is_there(self):
		self.assertEqual(self.counts, {"notes": 16_923, "articles": 299 + 124 + 66, "left out": 1188})
		# Eight notes are printed for two passages.
		self.assertEqual((len(self.notes), len(self.articles)), (16_923 + 8, 489))
		self.assertEqual(len(self.chapters), 1189)

		listed = {
			entry["article"] for entries in self.chapters.values() for entry in entries if "article" in entry
		}
		self.assertEqual(listed, set(self.articles) - set(BOOKS))
		self.assert_entries_stand_in_their_chapters(self.chapters)

	def test_no_word_is_lost(self):
		references = re.compile(
			r'^\s*<p[^>]*>(?:<span class="sn-ref">.*?</span>|<a [^>]*><span class="sn-ref">.*?</a>)'
			r'(?: <span class="ital">//</span> <span class="sn-ref">.*?</span>)?'
		)
		expected = Counter()
		for _name, source in self.sources["StudyNotes"]:
			printed = references.match(source)[0]
			expected[read_signs(source.removeprefix(printed))] += printed.count("<a ")
		self.assertEqual(Counter(read_signs(text) for _passage, text in self.notes), expected)

		for name, source in self.sources["ThemeNotes"] + self.sources["Profiles"]:
			article = self.articles[name]
			self.assertEqual(read_signs(article["title"] + article["html"]), read_signs(source), name)
		introductions = [article["html"] for name, article in self.articles.items() if name in BOOKS]
		self.assertEqual(
			[read_signs(text) for text in introductions],
			[read_signs(source) for _name, source in self.sources["BookIntros"]],
		)

	def test_the_html_is_ours(self):
		texts = [text for _passage, text in self.notes] + [
			article["html"] for article in self.articles.values()
		]
		self.assert_html_is_ours(texts, self.articles)

	def test_only_an_introduction_has_the_code_of_a_book(self):
		self.assert_names_differ(self.articles)
		names = [name for name in self.articles if name.upper() in BOOKS + EXTRA_BOOKS]
		self.assertEqual(names, BOOKS)
		titles = [self.articles[name]["title"] for name in ("JHN", "1SA", "2CO", "SNG")]
		self.assertEqual(
			titles,
			[
				"About the book of John",
				"About the book of 1 Samuel",
				"About the book of 2 Corinthians",
				"About the Song of Songs",
			],
		)

	def test_the_order(self):
		self.assert_short_passages_come_first(self.chapters)

	def test_one_note(self):
		[note] = [entry for entry in self.chapters["JHN.3"] if entry["passage"] == "JHN.3.16"]
		self.assertTrue(note["html"].startswith("<p>The truth that <em>God loved the world</em> is basic to"))
		self.assertIn('(<a href="/read/1JN.4.9-10">1\N{NO-BREAK SPACE}Jn 4:9-10</a>)', note["html"])
		self.assertIn('“<a data-article="TheWorld">The World</a>” Theme Note', note["html"])

	def test_the_name_of_god_differs_from_the_title_lord(self):
		[text] = [entry["html"] for entry in self.chapters["PSA.8"] if entry["passage"] == "PSA.8.1"]
		self.assertIn('The <em class="nd">Lord</em> (Hebrew <em>Yahweh</em>), the covenant', text)
		self.assertIn("holds the title of <em>Lord</em> (Hebrew", text)
		texts = [text for passage, text in self.notes if passage == "GEN.18.3"]
		self.assertIn('Yahweh (the <span class="nd">Lord</span>) was in the text', "".join(texts))

		sources = [source for items in self.sources.values() for _name, source in items]
		texts = [text for _passage, text in self.notes] + [one["html"] for one in self.articles.values()]
		# Two more stand in the titles of articles, which are plain words.
		self.assertEqual("".join(texts).count('class="nd"') + 2, "".join(sources).count("divine-name"))

	def test_a_note_has_the_passage_that_is_printed_with_it(self):
		"""The place where the file puts this note is Genesis 37:2 alone."""
		self.assertIn("GEN.37.2-50.26", [entry["passage"] for entry in self.chapters["GEN.45"]])

	def test_a_note_that_is_printed_for_two_passages_stands_with_both(self):
		for first, second, start in (
			("PRO.6.10-11", "PRO.24.33-34", "<p>The result of laziness is <em>poverty</em>."),
			("PSA.35.21", "PSA.35.25", "<p><em>Aha! "),
		):
			for passage in (first, second):
				with self.subTest(passage):
					entries = self.chapters[passage.rpartition(".")[0]]
					notes = [entry["html"] for entry in entries if entry["passage"] == passage]
					self.assertEqual([note.startswith(start) for note in notes].count(True), 1)


class TestAquiferDictionary(StudyTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		path = get_file("aquifer-open-bible-dictionary")
		chapters, cls.articles, cls.counts = dictionary.convert(path)
		cls.chapters = read_entries(chapters)
		with zipfile.ZipFile(path) as file:
			names = [name for name in file.namelist() if name.endswith(".content.json")]
			cls.rows = [row for name in names for row in json.loads(file.read(name))]

	def test_every_article_and_passage_is_there(self):
		self.assertEqual(self.counts, {"articles": 6130, "passages": 42_742, "left out": 762})
		self.assertEqual(len(self.articles), 6130)
		entries = {(entry["article"], entry["passage"]) for part in self.chapters.values() for entry in part}
		self.assertEqual(len(entries), 42_742)
		self.assert_entries_stand_in_their_chapters(self.chapters)

	def test_no_word_is_lost(self):
		"""The heading of an article can go, but only when it has the words of the title."""
		for row in self.rows:
			article = self.articles[row["content_id"]]
			self.assertEqual(article["title"], row["title"])
			source, ours = read_signs(row["content"]), read_signs(article["html"])
			if source != ours:
				heading = re.match(r"<(h[123])>(.*?)</\1>", row["content"])
				self.assertEqual(source, read_signs(heading[2]) + ours, row["title"])
				words = fold(html.unescape(re.sub(r"<[^>]*>", "", heading[2]))).split()
				self.assertEqual(sorted(words), sorted(fold(row["title"]).split()))

	def test_the_html_is_ours(self):
		self.assert_html_is_ours([article["html"] for article in self.articles.values()], self.articles)

	def test_the_names(self):
		self.assert_names_differ(self.articles)
		self.assertEqual([name for name in self.articles if not name.isdigit()], [])

	def test_the_order(self):
		self.assert_short_passages_come_first(self.chapters)
		passages = Counter(
			entry
			for entry in {
				(entry["article"], entry["passage"]) for part in self.chapters.values() for entry in part
			}
		)
		times = Counter(article for article, _passage in passages)
		of_the_verse = [
			entry["article"] for entry in self.chapters["JHN.3"] if entry["passage"] == "JHN.3.16"
		]
		self.assertGreater(len(of_the_verse), 5)
		counts = [times[article] for article in of_the_verse]
		self.assertEqual(counts, sorted(counts))


class TestReaders(UnitTestCase):
	"""What the two files do not have, or hardly."""

	def convert(self, module, files: dict[str, str]) -> tuple:
		with TemporaryDirectory() as folder:
			path = Path(folder) / "test.zip"
			with zipfile.ZipFile(path, "w") as file:
				for name, content in files.items():
					file.writestr(name, content)
			return module.convert(path)

	def convert_notes(self, *notes: str, start: str = "", **files) -> tuple:
		texts = {"StudyNotes": notes, "ThemeNotes": (), "Profiles": (), "BookIntros": (), **files}
		return self.convert(
			study_notes,
			{
				f"Tyndale Open Study Notes/{name}.xml": f"{start}<items>{''.join(items)}</items>"
				for name, items in texts.items()
			},
		)

	def convert_article(self, content: str, title: str = "Ab", passages=()) -> tuple:
		row = {"content_id": "7", "title": title, "content": content}
		row["associations"] = {"passage": [{"start_ref": first, "end_ref": last} for first, last in passages]}
		return self.convert(dictionary, {"json/001.content.json": json.dumps([row])})

	def test_a_file_cannot_bring_code_or_addresses_of_others(self):
		content = (
			'<h2 style="color: red" onclick="run()">A &lt;b&gt;</h2><script>run()</script><img src="x" onerror="run()">'
			'<p class="x"><a href="https://example.com">there</a> <iframe src="https://example.com"></iframe>'
			'<data class="resource-ref" data-content-id="8&quot; onclick=&quot;run()">none</data> '
			'<data class="bible-ref" data-start-ref="43003016" data-end-ref="43003016">John 3:16</data></p>'
		)
		_chapters, articles, counts = self.convert_article(content)
		self.assertEqual(
			articles["7"]["html"],
			'<h2>A &lt;b&gt;</h2>run()<p>there none <a href="/read/JHN.3.16">John 3:16</a></p>',
		)
		self.assertEqual(counts["left out"], 2)

	def test_xml_brings_nothing_from_outside(self):
		for declaration in ('<!DOCTYPE x [<!ENTITY a "b">]>', '<!DOCTYPE x SYSTEM "file:///etc/hostname">'):
			with self.subTest(declaration), self.assertRaises(ValueError):
				self.convert_notes(start=declaration)

	def test_a_fraction_stays_a_fraction(self):
		body = (
			'<p><span class="sn-ref"><a href="?bref=Ezek.45.5">45:5</a></span> 8<span class="sup">1</span>/'
			'<span class="sub">3</span> miles</p>'
		)
		chapters, _articles, _counts = self.convert_notes(ITEM.format("a", "", "Ezek.45.5", body))
		[note] = json.loads(chapters["EZK.45"])
		self.assertEqual(note["html"], "<p>8<sup>1</sup>/<sub>3</sub> miles</p>")

	def test_the_forms_of_a_link(self):
		for address, expected in {
			"?bref=Ps.1.1-2.12": '<a href="/read/PSA.1.1-2.12">here</a>',
			"?bref=2Macc.2.4": "here",
			"?bref=1Sam.1.1-2Kgs.25.30": "here",
			"?bref=Gen.1.3-2": "here",
			"?item=Lot_Profile_Filament": '<a data-article="Lot">here</a>',
			"?item=Exod_BookIntro_Filament": '<a data-article="EXO">here</a>',
			"?item=ExodIntro_BookIntro_Filament": '<a data-article="EXO">here</a>',
			"?item=Nobody_Profile_Filament": "here",
			"?item=Gen.1.2_StudyNote_Filament": "here",
			"https://example.com": "here",
		}.items():
			with self.subTest(address):
				link = f'<p class="intro-body"><a href="{address}">here</a></p>'
				_chapters, articles, counts = self.convert_notes(
					Profiles=[ITEM.format("Lot", "Lot", "Gen.11.27", '<p class="profile-title">Lot</p>')],
					BookIntros=[ITEM.format("ExodIntro", "Exodus", "Exod.1.1-40.38", link)],
				)
				self.assertEqual(articles["EXO"]["html"], f"<p>{expected}</p>")
				self.assertEqual(counts["left out"], int(expected == "here"))

	def test_the_headings_and_links_of_an_article(self):
		link = '<data class="bible-ref" data-start-ref="01020001" data-end-ref="01020018">{}</data>'
		for content, expected in {
			"<h1>AB*</h1><p>A month</p>": "<p>A month</p>",
			"<h1>AB, Month</h1><p></p><h3>Name</h3>": "<h2>AB, Month</h2><h2>Name</h2>",
			"<h1>Ab</h1><h3>Name</h3><p>A month</p>": "<h2>Name</h2><p>A month</p>",
			"<h1>Ab</h1><h2>Name</h2><h3>Old</h3>": "<h2>Name</h2><h3>Old</h3>",
			'<ol start="4"><li><p>Four<br>4</p></li></ol>': '<ol start="4"><li><p>Four<br>4</p></li></ol>',
			f"<p>{link.format('Genesis 20:1')}<span>\u2013</span>{link.format('18')}</p>": (
				'<p><a href="/read/GEN.20.1-18">Genesis 20:1\u201318</a></p>'
			),
		}.items():
			with self.subTest(content):
				self.assertEqual(self.convert_article(content)[1]["7"]["html"], expected)

	def test_passages_that_no_bible_of_ours_has(self):
		passages = [("43003016", "43003018"), ("68001001", "68001001"), ("09031001", "10001027")]
		passages += [("01000001", "01000001"), ("01002003", "01002001"), ("99001001", "99001001")]
		chapters, _articles, counts = self.convert_article("<p>A month</p>", passages=passages)
		entry = {"passage": "JHN.3.16-18", "title": "Ab", "article": "7"}
		self.assertEqual(read_entries(chapters), {"JHN.3": [entry]})
		self.assertEqual(counts, {"articles": 1, "passages": 1, "left out": 5})

	def test_the_shortest_passage_comes_first(self):
		passages = ["JHN.3.1-36", "JHN.3.35-4.1", "JHN.2.1-4.54", "JHN.3.16", "JHN.3.1"]
		chapters = read_entries(list_chapters([{"passage": passage} for passage in passages]))
		self.assertEqual(list(chapters), ["JHN.2", "JHN.3", "JHN.4"])
		self.assertEqual(
			[entry["passage"] for entry in chapters["JHN.3"]],
			["JHN.3.16", "JHN.3.1", "JHN.3.35-4.1", "JHN.3.1-36", "JHN.2.1-4.54"],
		)

	def test_a_credit_has_what_the_license_asks_for(self):
		"""The copyright, the address of the work and the one of the license. The app makes links of both."""
		credits = [row["credit"] for row in get_catalog() if row["license"] == "CC BY-SA"]
		self.assertEqual(len(credits), 2)
		for credit in credits:
			with self.subTest(credit[:40]):
				self.assertRegex(credit, r"© \d{4}")
				self.assertRegex(credit, r"https://.* https://creativecommons\.org/licenses/by-sa/4\.0/\.$")
				self.assertNotIn("http://", credit)


class TestSite(ReadTestCase):
	def load(self, kind: str) -> str:
		[row] = [row for row in get_catalog() if row["kind"] == kind]
		if not frappe.db.exists("Bit Work", row["code"]):
			frappe.new_doc("Bit Work", **row).insert(set_name=row["code"])
		work = frappe.get_doc("Bit Work", row["code"])
		with patch.object(frappe.db, "commit"):
			importer.store(work, importer.READERS[kind](get_file(row["source_id"])))
		return row["code"]

	def get_parts(self, work: str) -> list:
		fields = ["name", "position", "content", "search_text"]
		return frappe.get_all("Bit Part", {"work": work}, fields, order_by="position", as_list=True)

	def test_everyone_gets_them_once_they_are_loaded(self):
		with self.set_user("Administrator"):
			add_bible("one", JOHN)
			self.assertEqual(get_boot()["studies"], [])
			self.assertEqual(find_articles("abim"), [])
			notes, articles = self.load("Study notes"), self.load("Dictionary")
			self.assertEqual(
				frappe.get_all(
					"Bit Work", {"name": ["in", [notes, articles]]}, pluck="report", order_by="name"
				),
				[
					"Articles: 6,130, passages: 42,742, passages and links left out: 762",
					"Notes: 16,923, articles: 489, links left out: 1,188",
				],
			)

		with self.set_user("Guest"):
			boot = get_boot()
			self.assertEqual([bible["name"] for bible in boot["bibles"]], ["one"])
			self.assertEqual(
				[(study["name"], study["kind"], study["version"]) for study in boot["studies"]],
				[(notes, "Study notes", 1), (articles, "Dictionary", 1)],
			)
			self.assertEqual(set(boot["studies"][0]), {"name", "title", "kind", "credit", "version"})

			chapter = get_chapters(notes, "JHN.3")
			self.assertEqual((chapter["version"], list(chapter["chapters"])), (1, ["JHN.3"]))
			book = get_chapters(notes, "JHN")["chapters"]
			self.assertEqual(list(book), [f"JHN.{number}" for number in range(1, 22)] + ["article.JHN"])
			self.assertEqual(book["JHN.3"], chapter["chapters"]["JHN.3"])
			self.assertEqual(
				get_chapters(notes, "article.JHN")["chapters"]["article.JHN"], book["article.JHN"]
			)
			self.assertEqual(json.loads(book["article.JHN"])["title"], "About the book of John")
			self.assertRaises(frappe.DoesNotExistError, get_chapters, notes, "article.Nobody")

			# They have no verses of a Bible, and no search finds them.
			self.assertEqual(get_passages(notes, "JHN.3.16"), {})
			self.assertRaises(frappe.DoesNotExistError, search, articles, "king")

			self.assertEqual(
				get_helps(f"{notes} two {articles}", "JHN"),
				{work: get_chapters(work, "JHN") for work in (notes, articles)},
			)
			self.check_find_articles(articles)

			frappe.db.set_value("Bit Work", {"name": ["in", [notes, articles]]}, "version", 0)
			self.assertEqual((find_articles("abimel"), get_boot()["studies"]), ([], []))
			self.assertEqual(get_helps(notes, "JHN"), {})
			self.assertRaises(frappe.DoesNotExistError, get_chapters, notes, "JHN.3")

	def check_find_articles(self, work: str):
		abimelech = {"work": work, "article": "3305", "title": "Abimelech"}
		for question in ("abimel", " ÁBIMEL-", "Abimelech"):
			with self.subTest(question):
				self.assertEqual(find_articles(question), [abimelech])
		for question in ("", "a", "%", "%%", "__", "a%m", "xyz", "imelech"):
			with self.subTest(question):
				self.assertEqual(find_articles(question), [])

		titles = [article["title"] for article in find_articles("ab")]
		self.assertEqual(len(titles), 8)
		self.assertEqual(titles, sorted(titles, key=fold))

	def test_a_second_load_gives_the_same_rows(self):
		with self.set_user("Administrator"):
			for kind in ("Study notes", "Dictionary"):
				with self.subTest(kind):
					work = self.load(kind)
					first = self.get_parts(work)
					self.load(kind)
					self.assertEqual(self.get_parts(work), first)
					self.assertEqual(frappe.db.get_value("Bit Work", work, "version"), 2)

	def start_counting(self, function: str):
		set_request(path="/", method="GET")
		frappe.cache.delete(frappe.cache.make_key(f"rl:bibleit.api.library.{function}:192.0.2.1") + b":60")

	def test_the_helps_do_not_use_up_the_chapters_of_the_bible(self):
		with self.set_user("Administrator"):
			add_bible("one", JOHN)
		self.start_counting("get_helps")
		self.start_counting("get_chapters")
		for _number in range(1200):
			get_helps("", "JHN")
		with self.assertRaises(frappe.RateLimitExceededError):
			get_helps("", "JHN")
		self.assertIn("JHN.3", get_chapters("one", "JHN.3")["chapters"])

	def test_the_601st_question_in_a_minute_waits(self):
		self.start_counting("find_articles")
		for _number in range(600):
			find_articles("a")
		with self.assertRaises(frappe.RateLimitExceededError):
			find_articles("a")
