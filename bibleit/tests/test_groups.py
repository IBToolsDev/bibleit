# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""Groups: who gets what, what a leader can change, and what goes when people go."""

import json
import uuid
from pathlib import Path
from unittest.mock import patch

import frappe
import frappe.client
from frappe.api import v1
from frappe.desk.reportview import export_query
from frappe.desk.search import search_link
from frappe.utils import add_days, nowdate
from frappe.website.doctype.personal_data_download_request.personal_data_download_request import get_user_data

from bibleit.api import groups, plans
from bibleit.groups import GROUP_DOCTYPES, get_group_names, get_place
from bibleit.tests.test_library import make_work
from bibleit.tests.test_privacy import PrivacyTestCase, call_with_form
from bibleit.tests.users import make_user

CASES = json.loads((Path(__file__).parent / "cases" / "groups.json").read_text(encoding="utf-8"))
TITLE = "Tuesday study group"


def get_day(days: int) -> str:
	return add_days(nowdate(), days)


def get_readings(*days: int) -> list[str]:
	return [f"{get_day(day)} MRK.{number}" for number, day in enumerate(days, 1)]


def get_verse(passage: str, days: int) -> dict:
	return {"passage": passage, "bible": "kjv", "learn_by": get_day(days)}


class GroupsTestCase(PrivacyTestCase):
	"""Ruth leads a group, and Daniel can join."""

	def setUp(self):
		super().setUp()
		for doctype in (*GROUP_DOCTYPES, "Bit Plan Progress"):
			frappe.db.delete(doctype)
		self.enterContext(self.set_user(self.ruth))
		self.group = groups.save(str(uuid.uuid4()), title=TITLE)
		self.name = self.group["name"]

	def change(self, **values) -> dict:
		self.group = groups.save(self.name, version=self.group["version"], **values)
		return self.group

	def join(self, user: str, shows_reading: bool = False) -> dict:
		with self.set_user(user):
			return groups.join(self.group["join_key"], shows_reading)

	def finish(self, user: str, *steps: int) -> None:
		with self.set_user(user):
			plans.save_progress(self.group["progress_key"], " ".join(f"{step}.1" for step in steps))

	def get_member(self, first_name: str) -> str:
		[group] = groups.get_groups()
		return next(member["name"] for member in group["members"] if member["first_name"] == first_name)


class TestGroup(GroupsTestCase):
	def test_the_place_of_a_group(self):
		for case in CASES:
			with self.subTest(case["why"]):
				place = get_place("\n".join(case["readings"]), case["read_together"], case["today"])
				self.assertEqual(place, case["place"])

	def test_whoever_makes_a_group_leads_it(self):
		self.assertEqual(groups.get_groups(), [self.group])
		self.assertEqual((self.group["leaders"], self.group["is_leader"]), (["Ruth"], True))
		self.assertFalse(self.group["shows_reading"])
		self.assertEqual(groups.save(self.name, title=TITLE), self.group)

	def test_readings_and_verses(self):
		verses = [get_verse("JHN.3.17", 7), get_verse("JHN.3.16", 0)]
		self.change(title="Wednesday", readings=get_readings(0, 7), verses=verses)
		self.assertEqual(self.group["title"], "Wednesday")
		self.assertEqual(self.group["readings"], get_readings(0, 7))
		self.assertEqual(self.group["verses"], verses[::-1])

		self.change(verses=[])
		self.assertEqual((self.group["verses"], self.group["readings"]), ([], get_readings(0, 7)))

	def test_what_cannot_be_read_is_refused(self):
		self.change(readings=get_readings(0, 7))
		for values in (
			{"title": " "},
			{"title": "a" * 101},
			{"readings": get_readings(0)},
			{"readings": get_readings(7, 0)},
			{"readings": [get_day(0), get_day(7)]},
			{"readings": ["2027-13-05 MRK.1", "2028-01-01 MRK.2"]},
			{"readings": [f"{get_day(0)} Mark 1", *get_readings(7)]},
			{"verses": [get_verse("PSA.1-2", 0)]},
			{"verses": [{**get_verse("PSA.1", 0), "bible": "K J V"}]},
			{"verses": [{**get_verse("PSA.1", 0), "learn_by": ""}]},
			{"verses": [{**get_verse("PSA.1", 0), "learn_by": "0000-00-00"}]},
			{"verses": [{**get_verse("PSA.1", 0), "learn_by": "2027-02-31"}]},
			{"verses": [{**get_verse("PSA.1", 0), "learn_by": "soon"}]},
		):
			with self.subTest(values), self.assertRaises(frappe.ValidationError):
				groups.save(self.name, version=self.group["version"], **values)

	def test_two_leaders_do_not_write_over_each_other(self):
		seen = self.group["version"]
		first = groups.save(self.name, version=seen, readings=get_readings(0))
		# The answer was lost, and the phone sends it once more.
		self.assertEqual(groups.save(self.name, version=seen, readings=get_readings(0)), first)
		with self.assertRaises(frappe.ValidationError):
			groups.save(self.name, version=seen, readings=get_readings(7))

	def test_a_new_list_begins_with_no_ticks(self):
		self.change(readings=get_readings(0, 7))
		self.join(self.daniel)
		self.finish(self.daniel, 1)
		old = self.group["progress_key"]
		groups.save_together(self.name, old, 1)

		self.change(readings=get_readings(1), is_new_list=True)
		self.assertNotEqual(self.group["progress_key"], old)
		self.assertEqual(self.group["read_together"], 0)
		self.assertFalse(frappe.db.count("Bit Plan Progress"))
		with self.set_user(self.daniel), self.assertRaises(frappe.DoesNotExistError):
			plans.save_progress(old, "1.1")

	def test_the_same_list_can_begin_once_more(self):
		self.change(readings=get_readings(0, 1))
		groups.save_together(self.name, self.group["progress_key"], 2)
		old = self.group
		self.change(readings=get_readings(0, 1), is_new_list=True)
		self.assertNotEqual(self.group["progress_key"], old["progress_key"])
		self.assertEqual(self.group["read_together"], 0)

		# The answer was lost, and the phone sends it once more.
		again = groups.save(self.name, old["version"], readings=get_readings(0, 1), is_new_list=True)
		self.assertEqual(again, self.group)

	def test_what_the_group_read_together_stays_read_when_it_goes_by_its_days(self):
		self.change(readings=get_readings(-3, -2, -1, 0))
		key = self.group["progress_key"]
		groups.save_together(self.name, key, 3)
		for _again in range(2):
			answer = groups.go_by_days(self.name)
			self.assertEqual((answer["read_together"], answer["read_before"]), (0, 3))
		self.assertEqual([row["step"] for row in answer["finished"]], [4])
		self.assertEqual(groups.save_together(self.name, key, 4)["read_before"], 3)
		self.assertEqual(self.change(readings=get_readings(0), is_new_list=True)["read_before"], 0)

	def test_the_group_reads_together(self):
		self.change(readings=get_readings(-3, -2, -1))
		key = self.group["progress_key"]
		for step, instead_of, expected in (
			(1, None, 1),
			(3, None, 3),
			(2, None, 3),
			(1, 2, 3),
			(1, 3, 1),
			(1, 3, 1),
			(2, 1, 1),
			(0, 1, 0),
			(0, 1, 0),
			(2, None, 2),
		):
			with self.subTest(step=step, instead_of=instead_of):
				answer = groups.save_together(self.name, key, step, instead_of, nowdate())
				self.assertEqual(answer["read_together"], expected)
		for one, step, instead_of in (("old", 3, None), (key, 4, None), (key, 0, None), (key, -1, 2)):
			self.assertEqual(groups.save_together(self.name, one, step, instead_of)["read_together"], 2)


class TestPeople(GroupsTestCase):
	def test_an_invitation_shows_no_names_but_those_of_the_leaders(self):
		with self.set_user("Administrator"):
			verse = {**get_verse("JHN.3.17", 6), "bible": make_work("invited")}
		self.change(readings=get_readings(-1, 3), verses=[get_verse("JHN.3.16", -1), verse])
		self.join(self.daniel)
		with self.set_user("Guest"):
			invitation = groups.get_invitation(self.group["join_key"])
		self.assertEqual(
			invitation,
			{
				"title": TITLE,
				"leaders": ["Ruth"],
				"reading": "MRK.2",
				"verse": verse,
				"name": "",
			},
		)
		self.assertEqual(groups.get_invitation(self.group["join_key"])["name"], self.name)

	def test_a_closed_or_old_invitation_no_longer_works(self):
		old = self.group["join_key"]
		new = groups.save_invitation(self.name, True)["join_key"]
		self.assertNotIn(new, ("", old))
		self.assertEqual(groups.save_invitation(self.name, False)["join_key"], "")
		other = groups.save(str(uuid.uuid4()), title="Another")
		groups.save_invitation(other["name"], False)

		for key in (old, new, "", "None"):
			with self.subTest(key), self.set_user(self.daniel):
				for call in (lambda: groups.get_invitation(key), lambda: groups.join(key, False)):
					with self.assertRaises(frappe.DoesNotExistError):
						call()

	def test_a_person_joins_once(self):
		first = self.join(self.daniel, shows_reading=True)
		self.assertEqual(self.join(self.daniel), first)
		self.assertTrue(first["shows_reading"])
		self.assertEqual(
			[member["first_name"] for member in groups.get_groups()[0]["members"]], ["Ruth", "Daniel"]
		)

	def test_the_name_in_a_group(self):
		for number, (first_name, last_name) in enumerate(
			(("Ann Marie", "Meyer"), ("Ann", "O'Brien"), ("Ann", ""), ("Seán", ""), ("eve@example.com", ""))
		):
			user = make_user(f"bit-name-{number}@example.com", first_name)
			frappe.db.set_value("User", user, "last_name", last_name)
			frappe.clear_document_cache("User", user)
			self.join(user)
		names = [member["first_name"] for member in groups.get_groups()[0]["members"]]
		self.assertEqual(names, ["Ruth", "Ann", "Ann O.", "Ann", "Seán", "eve"])

	def test_only_a_leader_changes_a_group_and_gets_the_names(self):
		mine = self.join(self.daniel)
		for key in ("members", "join_key", "finished"):
			self.assertNotIn(key, mine)
		self.assertNotIn(self.ruth, json.dumps(groups.get_groups()))

		key, member = self.group["progress_key"], self.get_member("Daniel")
		calls = (
			lambda: groups.save(self.name, version=1, title="Mine"),
			lambda: groups.save_member(self.name, member, is_leader=True),
			lambda: groups.save_invitation(self.name, True),
			lambda: groups.save_together(self.name, key, 1),
			lambda: groups.delete(self.name),
		)
		more = (lambda: groups.leave(self.name), lambda: groups.save_shows_reading(self.name, True))
		for place, call in enumerate(calls):
			with self.subTest(place), self.set_user(self.daniel), self.assertRaises(frappe.PermissionError):
				call()
		for place, call in enumerate((*calls, *more)):
			with (
				self.subTest(place),
				self.set_user(self.manager),
				self.assertRaises(frappe.DoesNotExistError),
			):
				call()

	def test_there_is_always_a_leader(self):
		self.join(self.daniel)
		me, daniel = self.get_member("Ruth"), self.get_member("Daniel")
		for call in (
			lambda: groups.leave(self.name),
			lambda: groups.save_member(self.name, me, is_leader=False),
			lambda: groups.save_member(self.name, me, removed=True),
		):
			with self.assertRaises(frappe.ValidationError):
				call()

		groups.save_member(self.name, daniel, is_leader=True)
		groups.leave(self.name)
		self.assertEqual(groups.get_groups(), [])
		with self.set_user(self.daniel):
			self.assertEqual(groups.get_groups()[0]["leaders"], ["Daniel"])
			groups.leave(self.name)
		self.assertFalse(frappe.db.exists("Bit Group", self.name))


class TestFinished(GroupsTestCase):
	def setUp(self):
		super().setUp()
		self.change(readings=get_readings(-7, 0, 7))
		self.clara = make_user("bit-clara@example.com", "Clara")
		self.join(self.daniel, shows_reading=True)
		self.join(self.clara)

	def get_finished(self) -> dict:
		return {row["step"]: (row["names"], row["others"]) for row in groups.get_groups()[0]["finished"]}

	def test_the_leader_sees_who_finished_and_shows_it(self):
		nobody = {1: ([], 2), 2: ([], 2), 3: ([], 2)}
		self.assertEqual(self.get_finished(), nobody)
		self.finish(self.daniel, 1, 2)
		expected = {1: (["Daniel"], 1), 2: (["Daniel"], 1), 3: ([], 2)}
		self.assertEqual(self.get_finished(), expected)

		# Nothing says whether somebody has read who does not show it.
		self.finish(self.clara, 1, 2, 3)
		self.finish(self.ruth, 1, 2, 3)
		self.assertEqual(self.get_finished(), expected)

		with self.set_user(self.daniel):
			groups.save_shows_reading(self.name, False)
		self.assertEqual(self.get_finished(), nobody)

	def test_a_group_that_reads_together_shows_nobody(self):
		self.finish(self.daniel, 1)
		groups.save_together(self.name, self.group["progress_key"], 1)
		self.assertEqual(self.get_finished(), {})


class TestPrivacyOfGroups(GroupsTestCase):
	def test_frappe_gives_a_group_to_nobody(self):
		self.change(verses=[get_verse("JHN.3.16", 0)])
		self.join(self.daniel)
		for user in (self.ruth, *self.others):
			for doctype in GROUP_DOCTYPES:
				[name, *_others] = frappe.get_all(doctype, pluck="name")
				for way, call in {
					"get_list": lambda: frappe.client.get_list(doctype, parent="Bit Group"),
					"get_count": lambda: frappe.client.get_count(doctype),
					"get": lambda: frappe.client.get(doctype, name, parent="Bit Group"),
					"REST": lambda: v1.read_doc(doctype, name),
					"search_link": lambda: search_link(doctype, ""),
				}.items():
					with self.subTest(way, doctype=doctype, user=user), self.set_user(user):
						try:
							self.assertFalse(call())
						except frappe.PermissionError:
							pass

	def test_not_even_a_wider_permission_opens_it(self):
		with self.set_user("Administrator"):
			frappe.permissions.add_permission("Bit Group", "System Manager", 0)
		self.addCleanup(frappe.clear_cache, doctype="Bit Group")
		with self.set_user(self.manager):
			self.assertEqual(frappe.get_list("Bit Group"), [])
			self.assertEqual(frappe.get_list("Bit Group Member", parent_doctype="Bit Group"), [])
			self.assertFalse(frappe.has_permission("Bit Group", doc=self.name))

	def test_a_manager_exports_nothing_and_finds_nothing(self):
		for doctype in GROUP_DOCTYPES:
			with self.subTest(doctype):
				meta = frappe.get_meta(doctype)
				self.assertLessEqual({row.role for row in meta.permissions}, {"Administrator"})
				for flag in ("track_changes", "track_seen", "track_views", "allow_import", "email_append_to"):
					self.assertFalse(meta.get(flag), flag)
				self.assertFalse([field.fieldname for field in meta.fields if field.in_global_search])
				fields = json.dumps([f"`tab{doctype}`.`name`"])
				form = {"doctype": doctype, "fields": fields, "file_format_type": "CSV"}
				with self.set_user(self.manager), self.assertRaises(frappe.PermissionError):
					call_with_form(export_query, **form)

	def test_an_error_log_names_nobody(self):
		self.join(self.daniel)
		frappe.local.form_dict = frappe._dict(title="Ruth and Daniel")
		with self.assertRaises(frappe.ValidationError):
			groups.save(self.name, version=99, title="Ruth and Daniel")
		self.assertNotIn("title", frappe.local.form_dict)

	def test_a_deleted_group_leaves_nothing(self):
		self.change(readings=get_readings(0))
		self.join(self.daniel)
		self.finish(self.daniel, 1)
		groups.delete(self.name)
		for doctype in (*GROUP_DOCTYPES, "Bit Plan Progress"):
			self.assertFalse(frappe.db.count(doctype), doctype)
		self.assertFalse(frappe.db.exists("Deleted Document", {"deleted_name": self.name}))

	def test_a_person_who_goes_from_the_site_goes_from_their_groups(self):
		clara = make_user("bit-clara@example.com", "Clara")
		self.join(clara)
		with self.set_user(clara):
			self.assertIn('"Clara"', get_user_data(clara))
			own = groups.save(str(uuid.uuid4()), title="Clara alone")["name"]
		with patch.object(frappe.local, "login_manager", None, create=True):
			frappe.delete_doc("User", clara, ignore_permissions=True)

		self.assertEqual(groups.get_groups()[0]["members"], self.group["members"])
		self.assertFalse(frappe.db.exists("Bit Group", own))

	def test_a_member_does_not_get_the_address_of_another_one(self):
		self.join(self.daniel)
		clara = make_user("bit-clara@example.com", "Clara")
		self.join(clara)
		with self.set_user(clara):
			groups.save_shows_reading(self.name, True)
		[row] = json.loads(get_user_data(self.daniel))["Bit Group Member"]
		self.assertEqual((row["owner"], row["modified_by"]), (self.daniel, self.daniel))
		self.assertNotIn(clara, json.dumps(row))

	def test_two_accounts_of_a_person_become_one_member(self):
		clara = make_user("bit-clara@example.com", "Clara")
		self.join(clara)
		self.join(self.daniel)
		groups.save_member(self.name, self.get_member("Daniel"), is_leader=True)
		with self.set_user("Administrator"):
			frappe.rename_doc("User", self.daniel, clara, merge=True, force=True)
		with self.set_user(clara):
			[group] = groups.get_groups()
		self.assertTrue(group["is_leader"])
		self.assertEqual([member["first_name"] for member in group["members"]], ["Ruth", "Clara"])

	def test_a_person_whose_data_is_deleted_goes_from_their_groups(self):
		clara = make_user("bit-clara@example.com", "Clara")
		self.join(clara)
		with self.set_user("Administrator"):
			frappe.rename_doc("User", clara, "bit-clara-new@example.com", force=True)
			self.assertEqual(get_group_names("bit-clara-new@example.com"), [self.name])
			frappe.rename_doc("User", "bit-clara-new@example.com", "deleted-user-1@example.com", force=True)
		self.assertEqual(groups.get_groups()[0]["members"], self.group["members"])
