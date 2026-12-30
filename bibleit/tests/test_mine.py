# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""Notes and highlights, and what a phone asks for to keep a copy of them."""

import json
import uuid
import zlib
from unittest.mock import patch

import frappe
from frappe.api import v1

from bibleit.api import member, mine
from bibleit.bibleit.doctype.bit_mark.bit_mark import LONGEST_NOTE, MOST_VERSIONS, write_time
from bibleit.tests.test_privacy import START, PrivacyTestCase, call_rest, insert_mark


def get_page(modified: str = "2000-01-01", name: str = "") -> dict:
	return mine.get_changes(json.dumps({"Bit Mark": [modified, name]}))["Bit Mark"]


class TestMarks(PrivacyTestCase):
	def setUp(self):
		super().setUp()
		self.enterContext(self.set_user(self.ruth))

	def test_a_note_comes_back_as_it_was_written(self):
		"""Another phone would take a note that Frappe had cleaned for the note of somebody else."""
		for note in (
			'<p style="text-align: center;">See <a target="_blank" rel="noopener noreferrer" href="https://example.org">'
			'<mark style="background-color: var(--prose-highlight-yellow);">this</mark></a>&nbsp;1 &lt; 2</p>',
			"1 < 2 > 0 <b>",
			"  two spaces\n\n\tand a tab \n",
			"<script>alert(1)</script>",
			"Jesús 📖",
		):
			with self.subTest(note):
				self.assertEqual(insert_mark(note=note).reload().note, note)

	def test_a_mark_that_is_not_right_is_refused(self):
		for fault in (
			{"passage": ""},
			{"passage": "JHN.3"},
			{"passage": "ACT.7.54-8.3"},
			{"passage": "John 3:16"},
			{"bible": "KJV!"},
			{"color": "Purple"},
			{"color": "Yellow Purple"},
			{"note": "x" * (LONGEST_NOTE + 1)},
		):
			with self.subTest(str(fault)[:40]), self.assertRaises(frappe.ValidationError):
				insert_mark(**fault)
		insert_mark(note="x" * LONGEST_NOTE)

	def test_a_mark_has_one_color_or_more(self):
		for color in ("", "Yellow", "Yellow Blue", "Yellow Green Blue Pink"):
			self.assertEqual(insert_mark(color=color).reload().color, color)

	def test_a_second_try_with_the_same_name_makes_no_second_note(self):
		name = str(uuid.uuid4())
		insert_mark(name=name)
		with self.assertRaises(frappe.DuplicateEntryError):
			insert_mark(name=name)

	def test_a_change_names_the_version_that_it_changes(self):
		mark = insert_mark()
		first = write_time(mark.modified)
		call_rest(v1.update_doc, "Bit Mark", mark.name, color="Blue", modified=first)
		mark.reload()
		self.assertEqual((mark.color, mark.note, mark.earlier), ("Blue", "Pray for Tomasz", first))

		with self.assertRaises(frappe.TimestampMismatchError):
			call_rest(v1.update_doc, "Bit Mark", mark.name, note="Late", modified=first)

	def test_a_mark_names_its_last_versions_and_nobody_writes_them(self):
		mark = insert_mark(earlier="2001-01-01T00:00:00.000000")
		self.assertFalse(mark.earlier)
		versions = []
		for number in range(MOST_VERSIONS + 3):
			versions.append(write_time(mark.modified))
			mark.update({"note": str(number), "earlier": "mine"}).save()
		self.assertEqual(mark.earlier.split("\n"), versions[-MOST_VERSIONS:])

	def test_a_mark_that_is_taken_away_keeps_no_words(self):
		mark = insert_mark(color="Pink")
		mark.update({"removed": 1}).save()
		mark.reload()
		self.assertFalse(mark.passage or mark.bible or mark.color or mark.note)
		self.assertTrue(mark.earlier)


class TestChanges(PrivacyTestCase):
	def setUp(self):
		super().setUp()
		frappe.db.delete("Bit Mark")
		with self.set_user(self.daniel):
			insert_mark(note="Daniel's own")
		self.enterContext(self.set_user(self.ruth))

	def test_it_gives_own_rows_with_removed_ones_and_a_checksum(self):
		kept, gone = insert_mark(), insert_mark()
		gone.update({"removed": 1}).save()
		page = get_page()
		self.assertEqual([row.name for row in page["rows"]], [kept.name, gone.name])
		self.assertEqual(page["rows"][0].modified, write_time(kept.modified))
		names = mine.get_names("Bit Mark")
		self.assertEqual(set(names), {kept.name, gone.name})
		self.assertEqual(
			page["checksum"], sum(zlib.crc32(f"{name} {names[name]}".encode()) for name in names)
		)

		last = page["rows"][-1]
		self.assertEqual(get_page(last.modified, last.name), {"rows": [], "checksum": page["checksum"]})

	def test_many_rows_of_one_moment_come_page_by_page(self):
		names = {insert_mark().name for _number in range(7)}
		frappe.db.set_value(
			"Bit Mark", {"owner": self.ruth}, "modified", "2026-12-24 10:00:00", update_modified=False
		)

		seen, after = [], ("2000-01-01", "")
		with patch.object(mine, "PAGE", 3):
			while True:
				page = get_page(*after)
				seen.extend(row.name for row in page["rows"])
				if page["checksum"] is not None:
					break
				after = (page["rows"][-1].modified, page["rows"][-1].name)
		self.assertEqual((len(seen), set(seen)), (7, names))
		self.assertEqual(page["rows"][0].modified, "2026-12-24T10:00:00.000000")

	def test_only_our_kinds(self):
		for call in (
			lambda: mine.get_names("User"),
			lambda: mine.get_changes(START.replace("Bit Mark", "User")),
		):
			with self.assertRaises(frappe.ValidationError):
				call()


class TestSession(PrivacyTestCase):
	def test_a_person_gets_their_own_token_and_a_guest_gets_none(self):
		with self.set_user(self.ruth):
			session = member.get_session()
			self.assertEqual(session["user"], self.ruth)
			self.assertEqual(session["csrf_token"], frappe.session.data.csrf_token)

		with self.set_user("Guest"), self.assertRaises(frappe.PermissionError):
			frappe.is_whitelisted(member.get_session)
