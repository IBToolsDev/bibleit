# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The reading plans, who may change one, and how far a person is in each."""

import json
import uuid
from pathlib import Path
from unittest.mock import patch

import frappe
from frappe.model.document import Document
from frappe.utils import add_days, nowdate

from bibleit.api import plans
from bibleit.bibleit.doctype.bit_mark.bit_mark import write_time
from bibleit.bibleit.doctype.bit_plan.bit_plan import LONGEST_ABOUT, MOST_PASSAGES, MOST_STEPS
from bibleit.groups import GROUP_DOCTYPES
from bibleit.plans import get_next_reading
from bibleit.tests.test_privacy import PrivacyTestCase
from bibleit.tests.users import make_user

CASES = json.loads((Path(__file__).parent / "cases" / "plans.json").read_text(encoding="utf-8"))
READINGS = ["GEN.1 MAT.1", "GEN.2-3", "PSA.103.8-14"]


def save_plan(name: str | None = None, **values) -> str:
	"""Save a plan as a phone does. The answer is its name."""
	values = {"title": "With my children", "about": "", "pace": "Day", "readings": READINGS, **values}
	return plans.save_plan(name or str(uuid.uuid4()), **values)["name"]


def offer(name: str, **values) -> None:
	frappe.get_doc("Bit Plan", name).update({"offered": 1, **values}).save(ignore_permissions=True)


class PlansTestCase(PrivacyTestCase):
	def setUp(self):
		super().setUp()
		for doctype in ("Bit Plan Progress", "Bit Plan", *GROUP_DOCTYPES):
			frappe.db.delete(doctype)
		self.enterContext(self.set_user(self.ruth))


class TestNextReading(PrivacyTestCase):
	def test_the_answers_that_the_app_gives_too(self):
		for case in CASES:
			with self.subTest(case["why"]):
				self.assertEqual(get_next_reading(case["readings"], case["done"]), case["next"])


class TestPlan(PlansTestCase):
	def test_a_plan_comes_back_as_it_was_saved(self):
		answer = plans.save_plan(
			str(uuid.uuid4()),
			"Mornings",
			"Slowly",
			"Week",
			json.dumps([" GEN.1 MAT.1\r", "GEN.2-3", "", " "]),
		)
		self.assertEqual(
			answer,
			{
				"name": answer["name"],
				"title": "Mornings",
				"about": "Slowly",
				"pace": "Week",
				"readings": ["GEN.1 MAT.1", "GEN.2-3"],
				"removed": False,
				"modified": write_time(frappe.db.get_value("Bit Plan", answer["name"], "modified")),
			},
		)
		self.assertEqual(plans.get_plan(answer["name"]), answer)

	def test_a_plan_that_is_not_right_is_refused(self):
		for fault in (
			{"title": " "},
			{"title": "x" * 141},
			{"about": "x" * (LONGEST_ABOUT + 1)},
			{"pace": "Month"},
			{"readings": []},
			{"readings": ["", " "]},
			{"readings": ["GEN.1"] * (MOST_STEPS + 1)},
			{"readings": [" ".join(["GEN.1"] * (MOST_PASSAGES + 1))]},
			{"readings": [" ".join(["PSA.119.100-101"] * 10)] * 500},
			{"name": "my-plan"},
			{"name": str(uuid.uuid4()).upper()},
		):
			with self.subTest(str(fault)[:60]), self.assertRaises(frappe.ValidationError):
				save_plan(**fault)
		self.assertFalse(frappe.db.count("Bit Plan"))

		save_plan(title="x" * 140, about="x" * LONGEST_ABOUT, readings=["GEN.1"] * MOST_STEPS)
		save_plan(readings=[" ".join(["GEN.1"] * MOST_PASSAGES)])

	def test_a_reading_that_is_not_exact_is_named_by_its_number(self):
		for line in ("John 3", "jhn.3", "JHN.3  JHN.4", "JHN.3,JHN.4", "", "JHN.3.16-16", "<b>JHN.3</b>"):
			with self.subTest(line):
				with self.assertRaisesRegex(frappe.ValidationError, "Reading 2 cannot be read"):
					save_plan(readings=["JHN.1", line, "JHN.5"])

	def test_a_started_plan_loses_no_reading(self):
		name = save_plan()
		save_plan(name, readings=READINGS[:2])
		with self.set_user(self.daniel):
			plans.save_progress(name)

		with self.assertRaisesRegex(frappe.ValidationError, "Somebody has started this plan"):
			save_plan(name, readings=READINGS[:1])
		save_plan(name, readings=["MRK.1", "MRK.2", "MRK.3"])

	def test_only_its_maker_changes_a_plan(self):
		name = save_plan()
		for user in (self.daniel, self.manager):
			with self.subTest(user), self.set_user(user), self.assertRaises(frappe.PermissionError):
				save_plan(name, title="Mine now")
		self.assertEqual(plans.get_plan(name)["title"], "With my children")

	def test_a_plan_of_ours_is_nobodys_own(self):
		"""Also not Administrator's, whose name stands on it, and not when the site manager deleted it."""
		for user in (self.ruth, "Administrator"):
			with self.subTest(user), self.set_user(user), self.assertRaises(frappe.PermissionError):
				save_plan("john-21")

		with self.set_user("Administrator"):
			frappe.new_doc("Bit Plan", name="john-21", title="John", pace="Day", readings="JHN.1").insert()
			self.assertEqual(plans.get_mine()["plans"], [])
			with self.assertRaises(frappe.PermissionError):
				save_plan("john-21")
			plans.save_progress("john-21")
			self.assertIn("john-21", plans.get_mine()["followed"])

	def test_only_a_site_manager_opens_plans_in_the_desk_and_nobody_makes_one_there(self):
		name = save_plan()
		plan = frappe.get_doc("Bit Plan", name)
		for user, rights in (
			(self.manager, {"read", "write", "delete"}),
			(self.ruth, set()),
			("Guest", set()),
		):
			with self.subTest(user):
				given = {
					right
					for right in ("read", "write", "delete", "create", "share", "email", "print")
					if frappe.has_permission("Bit Plan", right, doc=plan, user=user)
				}
				self.assertEqual(given, rights)

	def test_signs_in_the_words_come_back_as_they_were_typed(self):
		for words in (
			"Mark 1 > 3 & more",
			'"Fear not" < all',
			"For <Ruth & Naomi>",
			"Reading&notes",
			"John <b>daily</b>",
		):
			with self.subTest(words):
				plan = plans.get_plan(save_plan(title=words, about=words))
				self.assertEqual((plan["title"], plan["about"]), (words, words))

	def test_a_change_never_touches_the_offer(self):
		name = save_plan()
		offer(name)
		save_plan(name, title="Evenings", removed=True)
		self.assertEqual(frappe.db.get_value("Bit Plan", name, ["title", "offered"]), ("Evenings", 1))

	def test_a_guest_gets_the_offered_plans_and_never_a_maker(self):
		old, new, hidden, removed = (save_plan(title=title) for title in ("Old", "New", "Hidden", "Removed"))
		for number, name in enumerate((new, old)):
			frappe.db.set_value("Bit Plan", name, "creation", f"2026-12-2{9 - number}", update_modified=False)
		offer(old, about="For a month")
		offer(new)
		offer(removed, removed=1)
		with self.set_user("Administrator"):
			for name in ("mcheyne", "few-verses"):
				values = {"title": name, "pace": "Day", "readings": "JHN.1\nJHN.2", "offered": 1}
				frappe.new_doc("Bit Plan", name=name, **values).insert()

		with self.set_user("Guest"):
			offered = plans.get_offered()
			self.assertEqual([plan["name"] for plan in offered], [new, old, "few-verses", "mcheyne"])
			self.assertEqual(
				offered[1],
				{"name": old, "title": "Old", "about": "For a month", "pace": "Day", "count": len(READINGS)},
			)
			answers = json.dumps([offered, plans.get_plan(hidden), plans.get_plan(removed)])

		self.assertNotIn(self.ruth, answers)
		self.assertNotIn(frappe.db.get_value("User", self.ruth, "email"), answers)

	def test_a_plan_that_is_not_here_is_not_found(self):
		for name in ("", "john-21", str(uuid.uuid4()), "%"):
			with self.subTest(name), self.assertRaisesRegex(frappe.DoesNotExistError, "no longer here"):
				plans.get_plan(name)

	def test_a_guest_only_reads(self):
		for name in ("get_mine", "save_progress", "save_plan"):
			self.assertNotIn(getattr(plans, name), frappe.guest_methods)


class TestMine(PlansTestCase):
	def test_it_gives_everything_that_is_ones_own(self):
		own, taken_off = save_plan(title="Own"), save_plan(title="Taken off")
		save_plan(taken_off, removed=True)
		with self.set_user(self.daniel):
			followed, stopped, _unused = (save_plan() for _number in range(3))
			plans.save_progress(followed)
		gone = str(uuid.uuid4())

		plans.save_progress(own, done="1.1")
		plans.save_progress(followed)
		plans.save_progress(stopped, removed=True)
		plans.save_progress(gone, removed=False)

		mine = plans.get_mine()
		self.assertEqual({row["plan"] for row in mine["progress"]}, {own, followed, stopped, gone})
		self.assertEqual(
			{plan["name"]: (plan["readings"], plan["removed"]) for plan in mine["plans"]},
			{own: (READINGS, False), taken_off: (READINGS, True)},
		)
		self.assertEqual(mine["followed"], {followed: plans.get_plan(followed)["modified"]})
		self.assertNotIn(self.daniel, json.dumps(mine))

	def test_a_person_with_nothing_gets_empty_lists(self):
		mine = plans.get_mine()
		self.assertEqual((mine["progress"], mine["plans"], mine["followed"]), ([], [], {}))


class TestProgress(PlansTestCase):
	def setUp(self):
		super().setUp()
		self.plan = save_plan()

	def test_it_makes_the_row_and_adds_ticks_in_order(self):
		self.assertEqual(plans.save_progress(self.plan)["done"], "")
		plans.save_progress(self.plan, done="3.1 1.2")
		answer = plans.save_progress(self.plan, done="1.1 1.2 1.2", on="2026-12-24")
		self.assertEqual(
			answer,
			{
				"plan": self.plan,
				"done": "1.1 1.2 3.1",
				"last_read_on": "2026-12-24",
				"removed": False,
				"modified": write_time(
					frappe.db.get_value("Bit Plan Progress", {"plan": self.plan}, "modified")
				),
			},
		)
		self.assertEqual(plans.get_mine()["progress"], [answer])

	def test_step_10_comes_after_step_9(self):
		plan = save_plan(readings=["PSA.1"] * 11)
		self.assertEqual(plans.save_progress(plan, done="10.1 9.1 2.1")["done"], "2.1 9.1 10.1")

	def test_a_second_try_changes_nothing(self):
		change = {"done": "1.1 2.1", "undone": "3.1", "on": "2026-12-24", "removed": False}
		first = plans.save_progress(self.plan, **change)
		with patch.object(Document, "save") as save:
			self.assertEqual(plans.save_progress(self.plan, **change), first)
		save.assert_not_called()
		self.assertEqual(frappe.db.count("Bit Plan Progress"), 1)

	def test_a_tick_can_be_taken_away(self):
		plans.save_progress(self.plan, done="1.1 1.2 2.1")
		self.assertEqual(plans.save_progress(self.plan, undone="1.2 3.1 9.9 x")["done"], "1.1 2.1")

	def test_a_tick_that_the_plan_does_not_have_counts_for_nothing(self):
		for tick in ("1.3", "2.2", "4.1", "0.1", "1.0", "01.1", "1", "1.1.1", "-1.1", "a.b", "\u0661.1"):
			with self.subTest(tick):
				self.assertEqual(plans.save_progress(self.plan, done=f"1.1 {tick}")["done"], "1.1")

	def test_a_plan_that_its_maker_changes_does_not_hold_up_a_reader(self):
		"""A phone without a signal sends the ticks of the older text."""
		save_plan(self.plan, readings=["GEN.1", *READINGS[1:]])
		plans.save_progress(self.plan, done="1.1 1.2")
		self.assertEqual(plans.save_progress(self.plan, done="1.2 2.1")["done"], "1.1 2.1")

	def test_the_day_moves_only_forward_and_at_most_to_tomorrow(self):
		tomorrow = str(add_days(nowdate(), 1))
		for on, last in (
			("2026-12-20", "2026-12-20"),
			("2026-12-10", "2026-12-20"),
			(None, "2026-12-20"),
			(nowdate(), nowdate()),
			(tomorrow, tomorrow),
			("2999-01-01", tomorrow),
			(nowdate(), tomorrow),
		):
			with self.subTest(on):
				self.assertEqual(plans.save_progress(self.plan, on=on)["last_read_on"], last)
		with self.assertRaises(frappe.exceptions.FrappeTypeError):
			plans.save_progress(self.plan, on="yesterday")

	def test_a_plan_can_be_stopped_and_taken_up_again(self):
		plans.save_progress(self.plan, done="1.1")
		self.assertTrue(plans.save_progress(self.plan, removed=True)["removed"])
		self.assertTrue(plans.save_progress(self.plan, done="1.2")["removed"])
		answer = plans.save_progress(self.plan, removed=False)
		self.assertEqual((answer["done"], answer["removed"]), ("1.1 1.2", False))

	def test_each_person_has_their_own_row(self):
		plans.save_progress(self.plan, done="1.1")
		with self.set_user(self.daniel):
			self.assertEqual(plans.save_progress(self.plan, done="2.1")["done"], "2.1")
		self.assertEqual(plans.save_progress(self.plan)["done"], "1.1")

	def test_a_plan_that_is_gone_can_only_be_stopped(self):
		plans.save_progress(self.plan, done="1.1 1.2")
		frappe.delete_doc("Bit Plan", self.plan, ignore_permissions=True)

		with self.assertRaisesRegex(frappe.DoesNotExistError, "no longer here"):
			plans.save_progress(self.plan, done="2.1")
		answer = plans.save_progress(self.plan, undone="1.2", removed=True)
		self.assertEqual((answer["done"], answer["removed"]), ("1.1", True))

		# A phone can have started and stopped it with no signal.
		self.assertTrue(plans.save_progress(str(uuid.uuid4()), removed=True)["removed"])
		for name in ("", "my-plan", "John-21"):
			with self.subTest(name), self.assertRaises(frappe.DoesNotExistError):
				plans.save_progress(name, removed=True)

	def test_a_row_keeps_the_ticks_of_a_reading_that_changed(self):
		"""They count for nothing, and they are right again when the maker puts the passage back."""
		plans.save_progress(self.plan, done="1.1 1.2")
		save_plan(self.plan, readings=["GEN.1", *READINGS[1:]])
		self.assertEqual(plans.save_progress(self.plan, done="2.1")["done"], "1.1 1.2 2.1")


class TestPlansOfADeletedUser(PlansTestCase):
	def test_what_others_need_stays_with_the_site(self):
		clara = make_user("bit-clara@example.com", "Clara")
		with self.set_user(clara):
			offered, followed, stopped, unused = (save_plan() for _number in range(4))
			plans.save_progress(unused)
		others = save_plan()
		offer(offered)
		plans.save_progress(followed)
		plans.save_progress(stopped, removed=True)
		modified = plans.get_plan(followed)["modified"]

		with patch.object(frappe.local, "login_manager", None, create=True), self.set_user("Administrator"):
			frappe.delete_doc("User", clara)

		owners = dict(frappe.get_all("Bit Plan", fields=["name", "owner"], as_list=True))
		self.assertEqual(owners, {offered: "Administrator", followed: "Administrator", others: self.ruth})
		self.assertFalse(frappe.db.exists("Bit Plan", {"modified_by": clara}))
		self.assertEqual(plans.get_plan(followed)["modified"], modified)
