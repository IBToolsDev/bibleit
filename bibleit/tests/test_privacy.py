# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""A note, and how far a person is in a plan, reach nobody else."""

import json
from unittest.mock import patch

import frappe
import frappe.client
from frappe.api import v1
from frappe.custom.doctype.custom_field.custom_field import create_custom_field
from frappe.custom.doctype.property_setter.property_setter import make_property_setter
from frappe.desk.doctype.tag.tag import add_tag
from frappe.desk.form import assign_to
from frappe.desk.form.load import getdoc
from frappe.desk.form.utils import add_comment
from frappe.desk.reportview import export_query
from frappe.desk.reportview import get as get_report_view
from frappe.desk.search import search_link
from frappe.handler import execute_cmd
from frappe.model.document import Document
from frappe.share import add_docshare
from frappe.tests import IntegrationTestCase
from frappe.utils import nowdate, set_request
from frappe.utils.error import get_error_metadata
from frappe.website.doctype.personal_data_download_request.personal_data_download_request import get_user_data

from bibleit.api import memory, mine, plans
from bibleit.groups import GROUP_DOCTYPES
from bibleit.private import (
	CHART_METHOD,
	PRIVATE_DOCTYPES,
	REFERENCE_FIELDS,
	PrivateRecordError,
	refuse_private_reference,
)
from bibleit.tests.users import make_user

WORDS = "Pray for Tomasz"
PLAN = "8d1f6c1e-2f0a-4b53-9a3c-5f1f0f3c7a10"
VERSE = "PSA.51.10"
# What nobody else may see of each kind: a field and its value.
SECRETS = {
	"Bit Mark": ("note", WORDS),
	"Bit Plan Progress": ("plan", PLAN),
	"Bit Memory Verse": ("passage", VERSE),
}
START = json.dumps({"Bit Mark": ["2000-01-01", ""]})


def call_with_form(method, *args, **form):
	"""Call a function that reads its arguments from the form of the request."""
	response, frappe.local.response = frappe.local.response, frappe._dict()
	frappe.local.form_dict = frappe._dict(form)
	try:
		return method(*args) or frappe.safe_decode(frappe.local.response.get("filecontent") or "")
	finally:
		frappe.local.form_dict, frappe.local.response = frappe._dict(), response


def call_rest(method, *args, **values):
	"""Send values as the phone does: Frappe's REST reads them from "data", or from the body itself."""
	return call_with_form(method, *args, data=json.dumps(values))


def insert_mark(**values) -> Document:
	return frappe.new_doc(
		"Bit Mark", **{"passage": "JHN.3.16", "bible": "kjv", "note": WORDS, **values}
	).insert()


def insert_progress(**values) -> Document:
	values = {"plan": PLAN, "done": "1.1", "last_read_on": "2026-12-24", **values}
	return frappe.new_doc("Bit Plan Progress", **values).insert(ignore_permissions=True)


def insert_verse(**values) -> Document:
	values = {"passage": VERSE, "bible": "kjv", "due_on": nowdate(), **values}
	return frappe.new_doc("Bit Memory Verse", **values).insert(ignore_permissions=True)


class PrivacyTestCase(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.ruth = make_user("bit-ruth@example.com", "Ruth")
		cls.daniel = make_user("bit-daniel@example.com", "Daniel")
		cls.manager = make_user("bit-desk-user@example.com", "Grace", "System Manager")
		cls.others = (cls.daniel, cls.manager, "Guest")


class TestPrivacy(PrivacyTestCase):
	def setUp(self):
		super().setUp()
		for doctype in PRIVATE_DOCTYPES:
			frappe.db.delete(doctype)
		with self.set_user(self.ruth):
			self.records = {
				"Bit Mark": insert_mark().name,
				"Bit Plan Progress": insert_progress().name,
				"Bit Memory Verse": insert_verse().name,
			}

	def test_every_private_doctype_is_tested_here(self):
		self.assertEqual(set(self.records), set(PRIVATE_DOCTYPES))
		self.assertEqual(set(SECRETS), set(PRIVATE_DOCTYPES))

	def get_ways(self, doctype: str) -> dict:
		"""Each way in which Frappe or the app gives records."""
		name, (field, _value) = self.records[doctype], SECRETS[doctype]
		ways = {
			"get_list": lambda: frappe.client.get_list(doctype, fields=["name", field]),
			"get_count": lambda: frappe.client.get_count(doctype),
			"get_value": lambda: frappe.client.get_value(doctype, field, {"name": name}),
			"get": lambda: frappe.client.get(doctype, name),
			"the form": lambda: getdoc(doctype, name),
			"REST": lambda: v1.read_doc(doctype, name),
			"search_link": lambda: search_link(doctype, ""),
			"a list": lambda: call_with_form(get_report_view, doctype=doctype, fields='["name"]'),
			"their data": lambda: json.loads(get_user_data(frappe.session.user)).get(doctype),
		}
		if doctype == "Bit Mark":
			ways["the app"] = lambda: mine.get_changes(START)["Bit Mark"]["rows"]
			ways["get_names"] = lambda: mine.get_names("Bit Mark")
		elif doctype == "Bit Plan Progress":
			ways["the app"] = lambda: plans.get_mine()["progress"]
		else:
			ways["the app"] = memory.get_mine
		return ways

	def test_nobody_else_gets_a_record_in_any_way(self):
		for doctype, (field, value) in SECRETS.items():
			ways = self.get_ways(doctype)
			for user in self.others:
				for way, call in ways.items():
					with self.subTest(way, doctype=doctype, user=user), self.set_user(user):
						try:
							self.assertFalse(call())
						except frappe.PermissionError:
							pass

			with self.subTest(doctype), self.set_user(self.ruth):
				self.assertEqual(ways["get_list"]()[0][field], value)
				self.assertEqual(ways["the app"]()[0][field], value)
				self.assertIn(value, get_user_data(self.ruth))

	def test_an_export_holds_no_record(self):
		for doctype, (field, value) in SECRETS.items():
			fields = json.dumps([f"`tab{doctype}`.`name`", f"`tab{doctype}`.`{field}`"])
			for user in (self.ruth, *self.others):
				with self.subTest(doctype, user=user), self.set_user(user):
					try:
						file = call_with_form(
							export_query, doctype=doctype, fields=fields, file_format_type="CSV"
						)
					except frappe.PermissionError:
						continue
					self.assertNotIn(value, file)

	def test_nobody_else_can_change_a_record_and_nobody_can_delete_it(self):
		for doctype, name in self.records.items():
			field, _value = SECRETS[doctype]
			for user in self.others:
				with self.subTest(doctype, user=user), self.set_user(user):
					with self.assertRaises(frappe.PermissionError):
						call_rest(v1.update_doc, doctype, name, **{field: "Mine now"})

			for user in (self.ruth, *self.others):
				with self.subTest(doctype, user=user), self.set_user(user):
					with self.assertRaises(frappe.PermissionError):
						v1.delete_doc(doctype, name)

	def test_a_person_changes_their_progress_and_verses_only_through_the_app(self):
		"""Else a phone could write over what another one sent."""
		with self.set_user(self.ruth):
			with self.assertRaises(frappe.PermissionError):
				call_rest(v1.update_doc, "Bit Plan Progress", self.records["Bit Plan Progress"], done="")
			with self.assertRaises(frappe.PermissionError):
				call_rest(v1.create_doc, "Bit Plan Progress", plan=PLAN)
			with self.assertRaises(frappe.PermissionError):
				call_rest(v1.update_doc, "Bit Memory Verse", self.records["Bit Memory Verse"], step=7)
			with self.assertRaises(frappe.PermissionError):
				call_rest(v1.create_doc, "Bit Memory Verse", passage=VERSE, bible="kjv")

	def test_a_record_cannot_be_shared_assigned_tagged_or_commented(self):
		flags = {"ignore_share_permission": True}
		for doctype, name in self.records.items():
			assignment = {"assign_to": [self.daniel], "doctype": doctype, "name": name}
			ways = (
				lambda: add_docshare(doctype, name, self.daniel, flags=flags),
				lambda: assign_to.add(assignment),
				lambda: add_tag("_test-bit", doctype, name),
				lambda: add_comment(doctype, name, "A remark", self.ruth, "Ruth"),
				lambda: make_property_setter(doctype, None, "track_changes", 1, "Check", for_doctype=True),
				lambda: create_custom_field(doctype, {"fieldname": "phone", "fieldtype": "Data"}),
			)
			for place, way in enumerate(ways):
				with self.subTest(doctype, place=place), self.assertRaises(PrivateRecordError):
					way()

	def test_every_record_that_could_show_a_private_one_is_refused(self):
		events = frappe.get_doc_hooks()
		for doctype, field in REFERENCE_FIELDS.items():
			with self.subTest(doctype):
				self.assertIn("bibleit.private.refuse_private_reference", events[doctype]["validate"])
				for private in (*PRIVATE_DOCTYPES, *GROUP_DOCTYPES):
					with self.assertRaises(PrivateRecordError):
						refuse_private_reference(frappe._dict({"doctype": doctype, field: private}))
				refuse_private_reference(frappe._dict({"doctype": doctype, field: "ToDo"}))

		report = {"doctype": "Report", "report_name": "_Test Bit", "ref_doctype": "Bit Mark"}
		with self.set_user(self.manager), self.assertRaises(PrivateRecordError):
			frappe.get_doc({**report, "report_type": "Report Builder", "is_standard": "No"}).insert()

	def test_no_chart_counts_private_records(self):
		"""Since 16.60, Frappe counts a heatmap with no look at the permissions."""
		set_request(method="POST", path="/api/method/chart")
		replaced = frappe.get_hooks("override_whitelisted_methods", app_name="bibleit")
		self.assertIn(CHART_METHOD, replaced)
		for method in replaced:
			for doctype in PRIVATE_DOCTYPES:
				chart = {
					"type": "Heatmap",
					"chart_type": "Count",
					"document_type": doctype,
					"based_on": "creation",
				}
				with self.subTest(method, doctype=doctype), self.set_user(self.daniel):
					with self.assertRaises(PrivateRecordError):
						call_with_form(execute_cmd, method, chart=json.dumps({**chart, "filters_json": "[]"}))
				with self.subTest(doctype), self.assertRaises(PrivateRecordError):
					frappe.new_doc("Dashboard Chart", chart_name="_Test Bit", **chart).insert()

	def test_every_other_chart_is_that_of_frappe(self):
		chart = {"type": "Line", "chart_type": "Count", "document_type": "ToDo", "based_on": "creation"}
		set_request(method="POST", path="/api/method/chart")
		chart |= {"filters_json": "[]", "timespan": "Last Month", "time_interval": "Weekly"}
		answer = call_with_form(execute_cmd, CHART_METHOD, chart=json.dumps(chart), no_cache=1)
		self.assertEqual(len(answer["labels"]), len(answer["datasets"][0]["values"]))
		self.assertTrue(answer["labels"])

	def test_a_save_sends_no_live_update_and_leaves_no_version(self):
		with self.set_user(self.ruth), patch("frappe.realtime.publish_realtime") as publish:
			mark, progress = insert_mark(), insert_progress(plan="mcheyne")
			mark.update({"note": "Changed"}).save()
			progress.update({"done": "1.1 1.2"}).save(ignore_permissions=True)

		for doc in (mark, progress):
			with self.subTest(doc.doctype):
				self.assertNotIn(doc.doctype, str(publish.call_args_list))
				self.assertFalse(frappe.db.exists("Version", {"docname": doc.name}))

	def test_a_save_that_fails_leaves_no_words_in_the_error_log(self):
		"""Frappe writes the form there. Both the row lock and the save itself can fail."""
		self.addCleanup(setattr, frappe.local, "request", None)
		seen = []

		def fail(*args, **options):
			seen.append(get_error_metadata())
			raise frappe.QueryTimeoutError

		def save_progress():
			return plans.save_progress(**frappe.local.form_dict)

		note = {"passage": "JHN.3.16", "bible": "kjv", "note": WORDS}
		requests = (
			(Document, "load_doc_before_save", v1.create_doc, ("Bit Mark",), note),
			(Document, "load_doc_before_save", v1.update_doc, ("Bit Mark", self.records["Bit Mark"]), note),
			(Document, "load_from_db", v1.update_doc, ("Bit Mark", self.records["Bit Mark"]), note),
			(plans, "lock_own", save_progress, (), None),
		)
		for owner, step, method, args, form in requests:
			with self.subTest(method.__name__, step=step), self.set_user(self.ruth):
				set_request(method="POST", path="/api/resource/Bit Mark")
				with patch.object(owner, step, fail), self.assertRaises(frappe.QueryTimeoutError):
					call_rest(method, *args, **form) if form else call_with_form(method, plan=PLAN)
				self.assertIn("/api/resource", seen[-1])
				self.assertNotIn(WORDS, seen[-1])
				self.assertNotIn(PLAN, seen[-1])

	def test_a_deleted_record_leaves_no_words(self):
		for doctype, name in self.records.items():
			with self.subTest(doctype):
				frappe.delete_doc(doctype, name)
				data = frappe.db.get_value("Deleted Document", {"deleted_name": name}, "data")
				self.assertTrue(data)
				for word in (WORDS, "JHN", PLAN, "1.1", "2026-12-24"):
					self.assertNotIn(word, data)

	def test_the_records_go_with_the_user(self):
		user = make_user("bit-clara@example.com", "Clara")
		with self.set_user(user):
			insert_mark()
			insert_progress()
			frappe.defaults.set_user_default("bit_place", "{}")
		with patch.object(frappe.local, "login_manager", None, create=True):
			frappe.delete_doc("User", user)

		self.assertFalse(frappe.db.exists("DefaultValue", {"parent": user, "defkey": "bit_place"}))
		for doctype, name in self.records.items():
			with self.subTest(doctype):
				self.assertFalse(frappe.db.exists(doctype, {"owner": user}))
				self.assertTrue(frappe.db.exists(doctype, name))

	def test_a_private_doctype_has_one_row_for_the_owner(self):
		for doctype in PRIVATE_DOCTYPES:
			with self.subTest(doctype):
				meta = frappe.get_meta(doctype)
				self.assertEqual([(row.role, row.if_owner) for row in meta.permissions], [("All", 1)])
				for flag in ("track_changes", "track_seen", "track_views", "allow_import", "email_append_to"):
					self.assertFalse(meta.get(flag), flag)
				self.assertFalse([field.fieldname for field in meta.fields if field.in_global_search])
				self.assertIn(doctype, [entry["doctype"] for entry in frappe.get_hooks("user_data_fields")])
