# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""Private records: only their owner gets them (AGENTS.md, "Private records").

Frappe gives a record to more people than its owner in many ways: permission rows, shares, assignments, comments,
tags, notifications, webhooks, automations, saved reports, live list updates and the Deleted Document. This module
closes each of them for the private doctypes.
"""

import frappe
from frappe import _
from frappe.cache_manager import clear_defaults_cache
from frappe.model import default_fields, optional_fields
from frappe.model.document import Document

from bibleit.groups import GROUP_DOCTYPES, leave_groups, merge_members

PRIVATE_DOCTYPES = ("Bit Mark", "Bit Plan Progress", "Bit Memory Verse")

# The field that names the target, for each doctype that can point to, show, copy or send records. A saved Report
# runs as any user that an Auto Email Report names. Customize Form makes Property Setters and Custom Fields: one
# could turn on versions or the global search, or add a field that the rules here do not cover.
REFERENCE_FIELDS = {
	"Assignment Rule": "document_type",
	"Automation Flow": "document_type",
	"Comment": "reference_doctype",
	"Communication": "reference_doctype",
	"Custom Field": "dt",
	"Dashboard Chart": "document_type",
	"DuckDB Sync": "doc_type",
	"File": "attached_to_doctype",
	"Flow Knowledge Source": "reference_doctype",
	"Milestone Tracker": "document_type",
	"Notification": "document_type",
	"Property Setter": "doc_type",
	"Report": "ref_doctype",
	"Tag Link": "document_type",
	"ToDo": "reference_type",
	"Webhook": "webhook_doctype",
}


CHART_METHOD = "frappe.desk.doctype.dashboard_chart.dashboard_chart.get"


class PrivateRecordError(frappe.ValidationError):
	pass


class PrivateDocument(Document):
	"""The base class of the private doctypes."""

	no_feed_on_delete = True

	def load_from_db(self):
		if self.flags.for_update:
			forget_form()
		return super().load_from_db()

	def check_if_latest(self):
		"""Every insert and every save begins here."""
		forget_form()
		super().check_if_latest()

	def notify_update(self):
		"""Send no live update: Frappe sends the record and its user to every open desk."""

	def validate_share(self, docshare):
		"""Refuse every share, also the one that an assignment makes."""
		frappe.throw(
			_("{0} records are private, so they cannot be shared.").format(_(self.doctype)),
			PrivateRecordError,
		)

	def after_delete(self):
		"""Blank every field, so that the Deleted Document that Frappe writes next holds no words."""
		for fieldname in self.meta.get_valid_columns():
			if fieldname not in default_fields:
				self.set(fieldname, None)

		for table in self.meta.get_table_fields():
			self.set(table.fieldname, [])

		for fieldname in optional_fields:
			self.set(fieldname, None)


def forget_form() -> None:
	"""When a request fails, Frappe writes its form into the Error Log. That form holds the note."""
	frappe.local.form_dict = frappe._dict()


def lock_own(doctype: str, **key) -> Document:
	"""The own record of the person with this key, or a new one.

	To look up a record that is not there with a lock also locks the place where others put theirs. So only one request
	at a time does that, and each one sees what the others made while it waited."""
	own = {"owner": frappe.session.user, **key}
	name = frappe.db.get_value(doctype, own, "name")
	if not name:
		frappe.db.get_value("DocType", doctype, "name", for_update=True)
		name = frappe.db.get_value(doctype, own, "name", for_update=True)

	return frappe.get_doc(doctype, name, for_update=True) if name else frappe.new_doc(doctype, **key)


def has_permission(doc, ptype=None, user=None) -> bool:
	"""Only the owner, whatever a permission row gives."""
	user = user or frappe.session.user
	return user == "Administrator" or doc.owner == user


def get_permission_query_conditions(user: str | None = None, doctype: str | None = None) -> str:
	"""Only the owner's rows in every list, whatever a permission row gives."""
	user = user or frappe.session.user
	return "" if user == "Administrator" else f"`tab{doctype}`.`owner` = {frappe.db.escape(user)}"


def refuse_private_reference(doc, method=None) -> None:
	"""Refuse a record that points to a private doctype, so that nothing shows, copies or sends its rows."""
	refuse_private(doc.get(REFERENCE_FIELDS[doc.doctype]), doc.doctype)


def refuse_private(target: str | None, doctype: str) -> None:
	if target in (*PRIVATE_DOCTYPES, *GROUP_DOCTYPES):
		frappe.throw(
			_("{0} records are private, so {1} records cannot use them.").format(_(target), _(doctype)),
			PrivateRecordError,
		)


@frappe.whitelist()
def get_chart(**values):
	"""Frappe's `dashboard_chart.get`, but for the private doctypes: since 16.60 a heatmap counts the records of
	everybody, and the browser can send one with any filter."""
	name = values.get("chart_name")
	chart = frappe.get_doc("Dashboard Chart", name) if name else frappe.parse_json(values.get("chart"))
	refuse_private((chart or {}).get("document_type"), "Dashboard Chart")

	# Another app on this site can replace the method too. The name comes from its hooks, never from the browser.
	own = f"{__name__}.{get_chart.__name__}"
	others = [
		method for method in frappe.get_hooks("override_whitelisted_methods")[CHART_METHOD] if method != own
	]
	method = others[-1] if others else CHART_METHOD
	return frappe.call(method, **values)  # nosemgrep: frappe-codeinjection-eval


def move_user_defaults(user, method, old: str, new: str, merge: bool = False) -> None:
	"""The place and the reminder go along when the address of a user changes. Frappe leaves them with the old one."""
	kept = {"parent": old, "defkey": ("like", r"bit\_%")}
	if merge:
		frappe.db.delete("DefaultValue", kept)
		merge_members(new)
	else:
		frappe.db.set_value("DefaultValue", kept, "parent", new, update_modified=False)
	for name in (old, new):
		clear_defaults_cache(name)

	# Frappe's data deletion request gives the user such a name.
	if new.startswith("deleted-user-"):
		frappe.db.delete("DefaultValue", {**kept, "parent": new})
		leave_groups(new)


def delete_user_records(user, method=None) -> None:
	"""The private rows of a deleted user go too, and no Deleted Document keeps a copy."""
	leave_groups(user.name)
	frappe.db.delete("DefaultValue", {"parent": user.name, "defkey": ("like", r"bit\_%")})
	for doctype in PRIVATE_DOCTYPES:
		frappe.db.delete(doctype, {"owner": user.name})
	delete_plans(user.name)


def delete_plans(user: str) -> None:
	"""The plans that a deleted user made go too, but one that others need stays with the site."""
	plans = {"owner": user}
	offered = frappe.get_all("Bit Plan", {**plans, "offered": 1}, pluck="name")
	made = frappe.get_all("Bit Plan", plans, pluck="name")
	followed = frappe.get_all("Bit Plan Progress", {"plan": ["in", made], "removed": 0}, pluck="plan")

	needed = {"name": ["in", [*offered, *followed]], **plans}
	site = {"owner": "Administrator", "modified_by": "Administrator"}
	frappe.db.set_value("Bit Plan", needed, site, update_modified=False)
	frappe.db.delete("Bit Plan", plans)
