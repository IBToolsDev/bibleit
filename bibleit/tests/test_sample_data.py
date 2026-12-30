# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The sample data: made-up people, made once, and gone again without a trace."""

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import nowdate

from bibleit.api import groups, memory
from bibleit.setup import sample_data
from bibleit.tests.test_read import JOHN, add_bible

SAVEPOINT = "bit_sample_data_test"
DOCTYPES = (
	*("User", "Contact", "Notification Settings", "DefaultValue", "Deleted Document"),
	*("Bit Group", "Bit Group Member", "Bit Group Verse"),
	*("Bit Mark", "Bit Memory Verse", "Bit Plan", "Bit Plan Progress"),
)


def count_rows() -> dict[str, int]:
	return {doctype: frappe.db.count(doctype) for doctype in DOCTYPES}


class TestSampleData(IntegrationTestCase):
	def setUp(self):
		super().setUp()
		# Frappe commits when it deletes a signed-in user, so the test must not touch sample people that somebody uses.
		if sample_data.get_users():
			self.skipTest("This site already has the sample data.")

		# A new user ends the old sessions of that name, with a commit.
		frappe.db.delete("Sessions", {"user": ("in", sample_data.get_emails())})
		frappe.db.savepoint(SAVEPOINT)
		self.addCleanup(frappe.db.rollback, save_point=SAVEPOINT)

	def test_it_is_made_once_and_goes_away_again(self):
		before = count_rows()
		sample_data.create_sample_data()
		made = count_rows()
		sample_data.create_sample_data()
		self.assertEqual(count_rows(), made)
		self.assertEqual(frappe.session.user, "Administrator")

		sample_data.delete_sample_data()
		self.assertEqual(count_rows(), before)

	def test_there_is_something_to_see_for_the_reader(self):
		sample_data.create_sample_data()
		reader = frappe.db.get_value("User", {"email": sample_data.get_email(sample_data.READER)})
		with self.set_user(reader):
			family, sunday_class = groups.get_groups()
			due = [verse["passage"] for verse in memory.get_mine() if verse["due_on"] <= nowdate()]

		self.assertEqual((len(family["members"]), len(sunday_class["members"])), (5, 12))
		self.assertTrue(family["is_leader"] and sunday_class["is_leader"])
		self.assertEqual(
			{row["step"]: row["names"] for row in family["finished"]},
			{8: ["Daniel", "Ruth", "Levi"], 9: ["Daniel", "Ruth"], 10: ["Daniel"], 11: []},
		)
		coming = [verse for verse in sunday_class["verses"] if verse["learn_by"] >= nowdate()]
		self.assertEqual((len(sunday_class["verses"]), len(coming)), (12, 7))
		self.assertEqual(due, ["JHN.14.6", "EPH.2.8-9", "PRO.3.5-6"])

	def test_the_verses_are_in_a_bible_of_the_site(self):
		frappe.db.delete("Bit Work")
		add_bible("one", JOHN)
		sample_data.create_sample_data()
		people = {"owner": ("in", sample_data.get_users())}
		for doctype in ("Bit Mark", "Bit Memory Verse", "Bit Group Verse"):
			with self.subTest(doctype):
				self.assertEqual(set(frappe.get_all(doctype, people, pluck="bible")), {"one"})

	def test_no_sample_person_can_sign_in_or_get_an_email(self):
		sample_data.create_sample_data()
		for user in sample_data.get_users():
			doc = frappe.get_doc("User", user)
			self.assertTrue(doc.email.endswith("@example.com"))
			self.assertEqual((doc.user_type, doc.roles), ("Website User", []))
			self.assertFalse(frappe.db.exists("__Auth", {"doctype": "User", "name": user}))
