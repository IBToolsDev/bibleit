# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""A note reaches nobody but its writer."""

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
from frappe.model.document import Document
from frappe.share import add_docshare
from frappe.tests import IntegrationTestCase
from frappe.utils import set_request
from frappe.utils.error import get_error_metadata
from frappe.website.doctype.personal_data_download_request.personal_data_download_request import get_user_data

from bibleit.api import mine
from bibleit.private import (
	PRIVATE_DOCTYPES,
	REFERENCE_FIELDS,
	PrivateRecordError,
	refuse_private_reference,
)
from bibleit.tests.users import make_user

WORDS = "Pray for Tomasz"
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
		frappe.db.delete("Bit Mark")
		with self.set_user(self.ruth):
			self.mark = insert_mark().name

	def test_nobody_else_gets_a_note_in_any_way(self):
		ways = {
			"get_list": lambda: frappe.client.get_list("Bit Mark", fields=["name", "note"]),
			"get_count": lambda: frappe.client.get_count("Bit Mark"),
			"get_value": lambda: frappe.client.get_value("Bit Mark", "note", {"name": self.mark}),
			"get": lambda: frappe.client.get("Bit Mark", self.mark),
			"the form": lambda: getdoc("Bit Mark", self.mark),
			"REST": lambda: v1.read_doc("Bit Mark", self.mark),
			"search_link": lambda: search_link("Bit Mark", ""),
			"a list": lambda: call_with_form(get_report_view, doctype="Bit Mark", fields='["name"]'),
			"get_changes": lambda: mine.get_changes(START)["Bit Mark"]["rows"],
			"get_names": lambda: mine.get_names("Bit Mark"),
			"their data": lambda: json.loads(get_user_data(frappe.session.user)).get("Bit Mark"),
		}
		for user in self.others:
			for way, call in ways.items():
				with self.subTest(way, user=user), self.set_user(user):
					try:
						self.assertFalse(call())
					except frappe.PermissionError:
						pass

		with self.set_user(self.ruth):
			self.assertEqual(ways["get_list"]()[0].note, WORDS)
			self.assertEqual(ways["get_changes"]()[0].note, WORDS)
			self.assertIn(WORDS, get_user_data(self.ruth))

	def test_an_export_holds_no_note(self):
		fields = '["`tabBit Mark`.`name`", "`tabBit Mark`.`note`"]'
		for user in (self.ruth, *self.others):
			with self.subTest(user=user), self.set_user(user):
				try:
					file = call_with_form(
						export_query, doctype="Bit Mark", fields=fields, file_format_type="CSV"
					)
				except frappe.PermissionError:
					continue
				self.assertNotIn(WORDS, file)

	def test_nobody_else_can_change_a_note_and_nobody_can_delete_it(self):
		for user in self.others:
			with self.subTest(user=user), self.set_user(user), self.assertRaises(frappe.PermissionError):
				call_rest(v1.update_doc, "Bit Mark", self.mark, note="Mine now")

		for user in (self.ruth, *self.others):
			with self.subTest(user=user), self.set_user(user), self.assertRaises(frappe.PermissionError):
				v1.delete_doc("Bit Mark", self.mark)

	def test_a_note_cannot_be_shared_assigned_tagged_or_commented(self):
		flags = {"ignore_share_permission": True}
		ways = (
			lambda: add_docshare("Bit Mark", self.mark, self.daniel, flags=flags),
			lambda: assign_to.add({"assign_to": [self.daniel], "doctype": "Bit Mark", "name": self.mark}),
			lambda: add_tag("_test-bit", "Bit Mark", self.mark),
			lambda: add_comment("Bit Mark", self.mark, "A remark", self.ruth, "Ruth"),
			lambda: make_property_setter("Bit Mark", None, "track_changes", 1, "Check", for_doctype=True),
			lambda: create_custom_field("Bit Mark", {"fieldname": "phone", "fieldtype": "Data"}),
		)
		for place, way in enumerate(ways):
			with self.subTest(place), self.assertRaises(PrivateRecordError):
				way()

	def test_every_record_that_could_show_a_note_is_refused(self):
		events = frappe.get_doc_hooks()
		for doctype, field in REFERENCE_FIELDS.items():
			with self.subTest(doctype):
				self.assertIn("bibleit.private.refuse_private_reference", events[doctype]["validate"])
				with self.assertRaises(PrivateRecordError):
					refuse_private_reference(frappe._dict({"doctype": doctype, field: "Bit Mark"}))
				refuse_private_reference(frappe._dict({"doctype": doctype, field: "ToDo"}))

		report = {"doctype": "Report", "report_name": "_Test Bit", "ref_doctype": "Bit Mark"}
		with self.set_user(self.manager), self.assertRaises(PrivateRecordError):
			frappe.get_doc({**report, "report_type": "Report Builder", "is_standard": "No"}).insert()

	def test_a_saved_note_sends_no_live_update_and_leaves_no_version(self):
		with self.set_user(self.ruth), patch("frappe.realtime.publish_realtime") as publish:
			mark = insert_mark()
			mark.update({"note": "Changed"}).save()

		self.assertNotIn("Bit Mark", str(publish.call_args_list))
		self.assertFalse(frappe.db.exists("Version", {"docname": mark.name}))

	def test_a_save_that_fails_leaves_no_words_in_the_error_log(self):
		"""Frappe writes the form there. Both the row lock and the save itself can fail."""
		self.addCleanup(setattr, frappe.local, "request", None)
		seen = []

		def fail(*args, **options):
			seen.append(get_error_metadata())
			raise frappe.QueryTimeoutError

		requests = (
			(Document, "load_doc_before_save", v1.create_doc, ("Bit Mark",)),
			(Document, "load_doc_before_save", v1.update_doc, ("Bit Mark", self.mark)),
			(Document, "load_from_db", v1.update_doc, ("Bit Mark", self.mark)),
		)
		for owner, step, method, args in requests:
			with self.subTest(method.__name__, step=step), self.set_user(self.ruth):
				set_request(method="POST", path="/api/resource/Bit Mark")
				form = {"passage": "JHN.3.16", "bible": "kjv", "note": WORDS}
				with patch.object(owner, step, fail), self.assertRaises(frappe.QueryTimeoutError):
					call_rest(method, *args, **form)
				self.assertIn("/api/resource", seen[-1])
				self.assertNotIn(WORDS, seen[-1])

	def test_a_deleted_note_leaves_no_words(self):
		frappe.delete_doc("Bit Mark", self.mark)
		data = frappe.db.get_value("Deleted Document", {"deleted_name": self.mark}, "data")
		self.assertTrue(data)
		self.assertNotIn(WORDS, data)
		self.assertNotIn("JHN", data)

	def test_the_notes_go_with_the_user(self):
		user = make_user("bit-clara@example.com", "Clara")
		with self.set_user(user):
			insert_mark()
			frappe.defaults.set_user_default("bit_place", "{}")
		with patch.object(frappe.local, "login_manager", None, create=True):
			frappe.delete_doc("User", user)

		self.assertFalse(frappe.db.exists("Bit Mark", {"owner": user}))
		self.assertFalse(frappe.db.exists("DefaultValue", {"parent": user, "defkey": "bit_place"}))
		self.assertTrue(frappe.db.exists("Bit Mark", self.mark))

	def test_a_private_doctype_has_one_row_for_the_owner(self):
		for doctype in PRIVATE_DOCTYPES:
			with self.subTest(doctype):
				meta = frappe.get_meta(doctype)
				self.assertEqual([(row.role, row.if_owner) for row in meta.permissions], [("All", 1)])
				for flag in ("track_changes", "track_seen", "track_views", "allow_import", "email_append_to"):
					self.assertFalse(meta.get(flag), flag)
				self.assertFalse([field.fieldname for field in meta.fields if field.in_global_search])
				self.assertIn(doctype, [entry["doctype"] for entry in frappe.get_hooks("user_data_fields")])
