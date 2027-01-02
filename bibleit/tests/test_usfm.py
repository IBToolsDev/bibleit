# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

r"""The converter with invented USFM: each marker that it knows, and files that try to do harm."""

import re
import time

from frappe.tests import UnitTestCase

from bibleit.library import usfm
from bibleit.library.usfm import Book, convert
from bibleit.library.words import get_verses


def convert_chapter(source: str) -> tuple[Book, str]:
	book = convert("\\id GEN Invented\n\\c 1\n" + source)
	return book, book.chapters[1]


class TestConverter(UnitTestCase):
	def assert_html(self, source: str, expected: str):
		self.assertEqual(convert_chapter(source)[1], expected)

	def assert_verses(self, source: str, expected: dict[str, str]):
		book, chapter = convert_chapter(source)
		self.assertEqual(get_verses(chapter), expected)
		self.assertEqual(book.source_letters, book.result_letters)

	def test_names_of_a_book(self):
		book = convert(
			"\\id jhn - Invented\n\\h John\n\\toc1 The Gospel\n\\toc3 Jhn\n\\cl Part\n\\mt1 JOHN\n\\ip About it.\n\\c 2\n\\cl Two\n\\p\n\\v 1 A"
		)
		self.assertEqual(
			(book.code, book.name, book.short_name, book.chapter_label), ("JHN", "John", "Jhn", "Part")
		)
		self.assertEqual(list(book.chapters), [2])

	def test_front_matter_has_no_chapter(self):
		book = convert("\\id FRT\n\\ip Words about the book.")
		self.assertEqual((book.code, book.chapters, sum(book.source_letters.values())), ("FRT", {}, 0))

	def test_a_chapter_with_a_title_a_verse_and_a_note(self):
		self.assert_html(
			"\\d A Psalm.\n\\q1\n\\v 1 The \\nd Lord\\nd* \\add is\\add* good.\\f + \\fr 1:1 \\ft Or, \\fqa kind\\f*\n\\q2 Always.",
			'<h5 class="d">A Psalm.</h5>'
			'<p class="q1"><span data-v="1"><sup>1</sup>The <span class="nd">Lord</span> <i>is</i> good.'
			'<a class="n" href="#n1"><sup>a</sup></a></span></p>'
			'<p class="q2"><span data-v="1">Always.</span></p>'
			'<aside><p id="n1">Or, kind</p></aside>',
		)

	def test_verse_numbers(self):
		for number, expected in {
			"3": "3",
			"3a": "3",
			"29-30": "29-30",
			"29,30": "29-30",
			"1-2a": "1-2",
			"3\u200f-5": "3-5",
			"1,2,3": "1-3",
		}.items():
			with self.subTest(number=number):
				_book, chapter = convert_chapter(f"\\p\n\\v {number} words")
				self.assertEqual(get_verses(chapter), {expected: "words"})
				self.assertIn(f"<sup>{expected}</sup>words", chapter)

		self.assert_verses("\\p\n\\v 3 a man", {"3": "a man"})
		self.assert_verses("\\p\n\\v 4\n\\v 5 five", {"4": "", "5": "five"})

	def test_the_letter_of_a_verse_number_is_counted_as_missing(self):
		book, _chapter = convert_chapter("\\p\n\\v 3a words")
		self.assertEqual(book.source_letters - book.result_letters, {"a": 1})

	def test_a_verse_without_a_number_is_reported_and_keeps_its_words(self):
		book, chapter = convert_chapter("\\p\n\\v 1 one\n\\v words")
		self.assertEqual(book.unknown, {"v without a number": 1})
		self.assertEqual(get_verses(chapter), {"1": "one"})
		self.assertIn("words", chapter)

	def test_every_paragraph_goes_on_with_the_verse(self):
		numbered = {name: f"{name}1" for name in ("pi", "ph", "q", "qm", "li", "lim")}
		for name in sorted(usfm.PARAGRAPHS):
			with self.subTest(name=name):
				book, chapter = convert_chapter(f"\\p\n\\v 1 one\n\\{name} two")
				self.assertEqual(get_verses(chapter), {"1": "one two"})
				self.assertIn(
					f'<p class="{numbered.get(name, name)}"><span data-v="1">two</span></p>', chapter
				)
				self.assertFalse(book.unknown)

	def test_headings_are_no_part_of_a_verse(self):
		tags = {
			"ms": ("h2", "ms1"), "ms1": ("h2", "ms1"), "ms2": ("h3", "ms2"), "cl": ("h2", "cl"),
			"s": ("h3", "s1"), "s1": ("h3", "s1"), "s2": ("h4", "s2"), "s4": ("h4", "s4"),
			"qa": ("h4", "qa"), "d": ("h5", "d"), "r": ("h5", "r"), "mr": ("h5", "mr"),
			"sr": ("h5", "sr"), "sp": ("h5", "sp"), "cd": ("h5", "cd"),
		}  # fmt: skip
		self.assertEqual({name.rstrip("124") for name in tags}, set(usfm.HEADINGS))
		for name, (tag, kind) in tags.items():
			with self.subTest(name=name):
				source = f"\\p\n\\v 1 one\n\\{name} Title\n\\p two"
				self.assertIn(f'<{tag} class="{kind}">Title</{tag}>', convert_chapter(source)[1])
				_book, chapter = convert_chapter(source)
				self.assertEqual(get_verses(chapter), {"1": "one two"})

	def test_lines_about_the_text_are_left_out(self):
		for name in sorted(usfm.LINES_ABOUT_THE_TEXT):
			with self.subTest(name=name):
				book, chapter = convert_chapter(f"\\p\n\\v 1 one\n\\{name} about \\it it\\it*\n\\p two")
				self.assertEqual(get_verses(chapter), {"1": "one two"})
				self.assertNotIn("about", chapter)
				self.assertFalse(book.unknown)

	def test_styles(self):
		for name, tag in usfm.STYLES.items():
			with self.subTest(name=name):
				end = tag.split()[0]
				source = f"\\p\n\\v 1 a \\{name} b \\+{name} c\\+{name}*\\{name}* d"
				self.assertIn(f"a <{tag}>b <{tag}>c</{end}></{end}> d", convert_chapter(source)[1])
				self.assert_verses(source, {"1": "a b c d"})

	def test_a_style_without_its_end_ends_with_the_verse(self):
		self.assertIn("<i>one </i></span><span", convert_chapter("\\p\n\\v 1 \\add one\n\\v 2 two")[1])
		self.assert_html("\\p one\\add* two", '<p class="p">one two</p>')

	def test_no_space_stands_between_a_verse_number_and_its_words(self):
		self.assertIn("<sup>1</sup><i>one</i>", convert_chapter("\\p\n\\v 1 \\add  one\\add*")[1])
		self.assertIn(
			"a</sup></a> <i>two", convert_chapter("\\p\n\\v 1 one\\f + \\ft b\\f* \\add two\\add*")[1]
		)

	def test_plain_markers_keep_only_their_words(self):
		for name in sorted(usfm.PLAIN):
			with self.subTest(name=name):
				source = f'\\p\n\\v 1 a \\{name} word|strong="H1" x="y"\\{name}*, \\+{name} b\\+{name}*'
				self.assertIn("</sup>a word, b</span>", convert_chapter(source)[1])
				self.assertFalse(convert_chapter(source)[0].unknown)

	def test_what_a_reader_never_sees_goes_as_a_whole(self):
		for hidden in (
			"\\va 3\\va*",
			"\\vp 1 (a)\\vp*",
			"\\ca 4\\ca*",
			'\\fig A map|src="map.jpg" size="col"\\fig*',
			'\\qt-s |sid="q1" who="Paul"\\*',
			"\\qt-e\\*",
			"\\ts\\*",
		):
			with self.subTest(hidden=hidden):
				source = f"\\p\n\\v 1 before {hidden}after"
				self.assertIn("</sup>before after</span>", convert_chapter(source)[1])
				self.assertFalse(convert_chapter(source)[0].unknown)
				self.assert_verses(source, {"1": "before after"})

	def test_signs(self):
		self.assert_html(
			"\\p\n\\v 1 \u00b6 And", '<p class="p"><span data-v="1"><sup>1</sup>\u00b6 And</span></p>'
		)
		self.assert_html("\\p one//two~three\u00a0four", '<p class="p">one two\u00a0three\u00a0four</p>')

	def test_a_table_keeps_its_words_apart(self):
		self.assert_verses(
			"\\tr\\th1 Day\\thr2 Name\n\\tr\\tc1 \\v 1 one\\tcr2 two\\tc3-4 three\\tcc5 four",
			{"1": "one two three four"},
		)

	def test_each_kind_of_note(self):
		for name in ("f", "fe", "ef", "x", "ex"):
			with self.subTest(name=name):
				source = f"\\p\n\\v 1 one\\{name} - \\fr 1:1a \\xo 1:1b \\ft See \\fq it \\xt Gen 1:1|GEN 1:1\\fp More\\{name}* two"
				_book, chapter = convert_chapter(source)
				self.assertIn('one<a class="n" href="#n1"><sup>a</sup></a> two', chapter)
				self.assertTrue(
					chapter.endswith('<aside><p id="n1">See it Gen 1:1 More</p></aside>'), chapter
				)
				self.assert_verses(source, {"1": "one two"})

		_book, chapter = convert_chapter("\\p\n\\v 1 one \\rq Isa 7:14\\rq*")
		self.assertIn('<p id="n1">Isa 7:14</p>', chapter)
		self.assertEqual(get_verses(chapter), {"1": "one"})

	def test_note_letters_go_on_after_z(self):
		_book, chapter = convert_chapter("\\p\n\\v 1 " + "a\\f + \\ft b\\f* " * 28)
		self.assertEqual(re.findall(r"<sup>([a-z]+)</sup>", chapter)[-3:], ["z", "aa", "ab"])

	def test_a_note_without_its_end_stops_at_the_next_verse(self):
		for rest in ("\\v 2 two", ""):
			book, chapter = convert_chapter("\\p\n\\v 1 one\\f + \\ft lost\n" + rest)
			self.assertEqual(book.unknown, {"f without its end": 1})
			self.assertEqual(get_verses(chapter), {"1": "one", "2": "two"} if rest else {"1": "one"})
			self.assertIn('<p id="n1">lost</p>', chapter)

	def test_an_unknown_marker_keeps_its_words_and_is_reported(self):
		book, chapter = convert_chapter("\\p\n\\v 1 a \\zown b\\zown* c \\zown2 d")
		self.assertEqual(book.unknown, {"zown": 1, "zown2": 1})
		self.assertEqual(get_verses(chapter), {"1": "a b c d"})

	def test_a_chapter_that_comes_back_goes_on(self):
		book = convert("\\id GEN\\c 1\\p\\v 1 one\\c 2\\p\\v 1 other\\c 1\\p\\v 2 two")
		self.assertEqual(get_verses(book.chapters[1]), {"1": "one", "2": "two"})
		self.assertEqual(list(book.chapters), [1, 2])

	def test_words_without_a_paragraph_get_one(self):
		self.assert_html("\\v 1 one", '<p class="p"><span data-v="1"><sup>1</sup>one</span></p>')
		self.assert_html("\\add one\\add*", '<p class="p"><i>one</i></p>')

	def test_the_number_behind_a_word_is_handed_on_with_its_place(self):
		"""Start and length count the signs of the verse without spaces. A title and a note have no such words."""
		for source, expected in {
			'\\w In|strong="H1"\\w* the': {"1": [(0, 2, "H1")]},
			'\u00b6 And\\f + \\ft Or, \\w so|strong="H2"\\w*\\f* \\w a\nman\u2019s|strong="H1"\\w*': {
				"1": [(4, 6, "H1")]
			},
			'\\nd \\+w Lord|lemma="x" strong="H1,H2"\\+w*\\nd*': {"1": [(0, 4, "H1,H2")]},
			'a\n\\q2 b & \\w c|strong="G1"\\w*\n\\v 2-3 \\w d|strong="G2"\\w*': {
				"1": [(3, 1, "G1")],
				"2-3": [(0, 1, "G2")],
			},
			'a\n\\d \\w Song|strong="H1"\\w*\n\\p \\w b|strong="H2"\\w*': {"1": [(1, 1, "H2")]},
			'\\w a|x-strong="H1"\\w* \\w b|H1\\w* \\w c\\w* \\w |strong="H1"\\w* d': {},
		}.items():
			with self.subTest(source):
				book, chapter = convert_chapter(f"\\p\n\\v 1 {source}")
				self.assertEqual(book.tagged, {1: expected})
				self.assertNotIn("strong", chapter)


class TestUntrustedFile(UnitTestCase):
	def test_only_our_own_tags_are_in_the_html(self):
		harm = "<script>alert(1)</script> &lt;b&gt; \"x\" onload='y'"
		source = f"\\s1 {harm}\n\\p\n\\v 1 {harm}\\f + \\ft {harm}\\f*\n\\<b> {harm}"
		book, chapter = convert_chapter(source)
		self.assertNotIn("<script", chapter)
		self.assertNotIn("<b>", chapter)
		tags = set(re.findall(r"<[^>]*>", chapter))
		self.assertEqual(
			tags,
			{
				'<h3 class="s1">', "</h3>", '<p class="p">', "</p>", '<span data-v="1">', "</span>", "<sup>", "</sup>",
				'<a class="n" href="#n1">', "</a>", "<aside>", '<p id="n1">', "</aside>",
			},
		)  # fmt: skip
		self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt; &amp;lt;b&amp;gt;", chapter)
		self.assertEqual(get_verses(chapter)["1"], f"{harm} \\<b> {harm}")
		self.assertEqual(book.source_letters, book.result_letters)

	def test_files_that_are_no_usfm(self):
		for source, message in {
			b"\xff\xfe\\\x00i\x00d\x00": "UTF-8",
			"\\id GEN Fran\u00e7ais\\c 1".encode("latin-1"): "UTF-8",
			"\\c 1 \\p \\v 1 one": "which book",
			"\\id GEN\n\\c one\n\\p": "without a number",
		}.items():
			with self.subTest(source=source), self.assertRaisesRegex(ValueError, message):
				convert(source)

		for source in (b"", "", "PK\x03\x04", "words"):
			self.assertEqual(convert(source).chapters, {})

	def test_bytes_and_text_give_the_same(self):
		source = "\ufeff\\id GEN\n\\c 1\n\\p\n\\v 1 Señor"
		self.assertEqual(convert(source), convert(source.encode()))

	def test_a_broken_line_costs_no_time(self):
		"""A rule that reads the rest of the file again for each marker needs minutes for one of these."""
		for piece in (
			"\\f + ", "\\va 3 ", "\\fig ", "\\qt-s |", "\\", "\\add ", "\\add x\\add*", "\\zown ", "\\w a|", '\\w a|strong="', "\\rq x\\f*",
			"\\v 1-", "\\c 1 ", "\\p ", "word", "<", " ", "1-", "&lt;",
		):  # fmt: skip
			with self.subTest(piece=piece):
				start = time.monotonic()
				_book, chapter = convert_chapter("\\p\n\\v 1 " + piece * 50_000)
				get_verses(chapter)
				self.assertLess(time.monotonic() - start, 15)
