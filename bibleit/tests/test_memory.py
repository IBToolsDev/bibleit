# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The verses that a person learns."""

import json
from pathlib import Path

import frappe
from frappe.utils import add_days, getdate, nowdate

from bibleit.api import memory
from bibleit.passages import BOOKS, read_passage
from bibleit.tests.test_privacy import PrivacyTestCase

STARTERS = json.loads((Path(frappe.get_app_path("bibleit")) / "library" / "memory_verses.json").read_text())


def save(passage: str = "JHN.3.16", bible: str = "kjv", **values) -> dict:
	values = {key: getdate(value) if key.endswith("_on") else value for key, value in values.items()}
	return memory.save_verse(passage, bible, **values)


def learn(**values) -> dict:
	return save(step=0, due_on=nowdate(), removed=False, **values)


class TestMemory(PrivacyTestCase):
	def setUp(self):
		super().setUp()
		frappe.db.delete("Bit Memory Verse")
		self.enterContext(self.set_user(self.ruth))

	def get_verse(self) -> tuple:
		[verse] = memory.get_mine()
		return verse["step"], verse["due_on"], verse["last_said_on"], verse["removed"]

	def test_a_verse_comes_back_as_it_was_saved(self):
		answer = learn()
		self.assertEqual(memory.get_mine(), [answer])
		self.assertEqual(self.get_verse(), (0, nowdate(), "", False))

		tomorrow = add_days(nowdate(), 1)
		answer = save(step=1, due_on=tomorrow, last_said_on=nowdate())
		self.assertEqual(memory.get_mine(), [answer])
		self.assertEqual(self.get_verse(), (1, tomorrow, nowdate(), False))

	def test_a_second_try_changes_nothing(self):
		first = save(step=1, due_on=add_days(nowdate(), 1), last_said_on=nowdate())
		self.assertEqual(save(step=1, due_on=add_days(nowdate(), 1), last_said_on=nowdate()), first)

	def test_two_phones_make_one_verse_and_two_people_make_two(self):
		learn()
		learn()
		self.assertEqual(len(memory.get_mine()), 1)
		with self.set_user(self.daniel):
			self.assertEqual(memory.get_mine(), [])
			learn()
		self.assertEqual(frappe.db.count("Bit Memory Verse"), 2)

		save("JHN.3.16", "rvr", step=0, due_on=nowdate())
		self.assertEqual(len(memory.get_mine()), 2)

	def test_an_answer_that_comes_late_does_not_count(self):
		due = add_days(nowdate(), 14)
		save(step=4, due_on=due, last_said_on=nowdate())
		save(step=1, due_on=add_days(nowdate(), -9), last_said_on=add_days(nowdate(), -10))
		self.assertEqual(self.get_verse(), (4, due, nowdate(), False))

		# On the same day, the verse that the person has forgotten comes first.
		save(step=3, due_on=add_days(nowdate(), 1), last_said_on=nowdate())
		self.assertEqual(self.get_verse()[0], 3)
		save(step=5, due_on=add_days(nowdate(), 30), last_said_on=nowdate())
		self.assertEqual(self.get_verse()[0], 3)

	def test_to_begin_with_a_known_verse_changes_nothing(self):
		known = save(step=6, due_on=add_days(nowdate(), 50), last_said_on=add_days(nowdate(), -10))
		self.assertEqual(learn(), known)

	def test_an_answer_can_be_taken_back(self):
		before = {"step": 4, "due_on": nowdate(), "last_said_on": add_days(nowdate(), -14)}
		save(**before)
		save(step=3, due_on=add_days(nowdate(), 1), last_said_on=nowdate())
		first = save(**before, instead_of=nowdate())
		self.assertEqual(self.get_verse(), (4, nowdate(), add_days(nowdate(), -14), False))
		self.assertEqual(save(**before, instead_of=nowdate()), first)

		# The right answer can come together with it.
		save(step=3, due_on=add_days(nowdate(), 1), last_said_on=nowdate())
		save(step=5, due_on=add_days(nowdate(), 30), last_said_on=nowdate(), instead_of=nowdate())
		self.assertEqual(self.get_verse()[0], 5)

	def test_the_first_answer_can_be_taken_back(self):
		learn()
		save(step=1, due_on=add_days(nowdate(), 1), last_said_on=nowdate())
		save(step=0, due_on=nowdate(), instead_of=nowdate())
		self.assertEqual(self.get_verse(), (0, nowdate(), "", False))

	def test_a_verse_that_was_taken_away_stays_away_until_the_person_learns_it_again(self):
		save(step=3, due_on=nowdate(), last_said_on=add_days(nowdate(), -7))
		save(removed=True)
		save(step=4, due_on=add_days(nowdate(), 14), last_said_on=nowdate())
		self.assertTrue(self.get_verse()[3])

		learn()
		self.assertEqual(self.get_verse(), (0, nowdate(), nowdate(), False))

	def test_a_phone_with_a_wrong_clock_does_not_shut_out_the_others(self):
		tomorrow = add_days(nowdate(), 1)
		save(step=2, due_on=add_days(nowdate(), 403), last_said_on=add_days(nowdate(), 400))
		self.assertEqual(self.get_verse(), (2, add_days(nowdate(), 4), tomorrow, False))
		save("PSA.23", step=0, due_on=add_days(nowdate(), 400))
		self.assertEqual(memory.get_mine()[1]["due_on"], tomorrow)

	def test_a_verse_that_is_not_right_is_refused(self):
		for fault in (
			{"passage": "John 3:16"},
			{"passage": "JHN.3.16-16"},
			{"passage": "ACT.7.54-8.3"},
			{"passage": "GEN.1-2"},
			{"bible": "K J V"},
			{"bible": ""},
			{"step": 8},
			{"step": -1},
			{"due_on": add_days(nowdate(), 122), "last_said_on": nowdate()},
		):
			with self.subTest(fault), self.assertRaises(frappe.ValidationError):
				save(**{"step": 0, "due_on": nowdate(), **fault})
		with self.assertRaises(frappe.ValidationError):
			save(removed=False)
		self.assertEqual(memory.get_mine(), [])

		save("PSA.23", step=7, due_on=add_days(nowdate(), 121), last_said_on=add_days(nowdate(), 1))

	def test_a_guest_keeps_their_verses_on_the_phone(self):
		with self.set_user("Guest"):
			for method in (memory.get_mine, memory.save_verse):
				with self.assertRaises(frappe.PermissionError):
					frappe.is_whitelisted(method)

	def test_the_verses_to_start_with_are_passages_of_one_chapter(self):
		self.assertEqual(len(set(STARTERS)), 52)
		for text in STARTERS:
			with self.subTest(text):
				passage = read_passage(text)
				self.assertTrue(passage and passage.verse and passage.book in BOOKS)
				self.assertEqual(passage.chapter, passage.last_chapter)
