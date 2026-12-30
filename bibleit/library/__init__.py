# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The Bibles of the site, and its cross-references."""

import frappe


def can_read(work: str, user: str) -> bool:
	"""Whether *user* may read *work*, a Bible or the cross-references. Every one is free to all once its text was
	loaded, and stays so while a newer text is on its way."""
	return bool(frappe.db.get_value("Bit Work", work, "version"))


def get_bibles(user: str) -> list[dict]:
	"""The Bibles that *user* may read, the first one added first."""
	fields = [
		"name",
		"title",
		"short_title",
		"language",
		"direction",
		"license",
		"credit",
		"source",
		"version",
		"books",
	]
	bibles = frappe.get_all("Bit Work", {"kind": "Bible"}, fields, order_by="creation, name")
	return [
		{**bible, "books": frappe.parse_json(bible.books)} for bible in bibles if can_read(bible.name, user)
	]


def get_cross_references(user: str) -> dict | None:
	"""The cross-references of the site, when it has them."""
	works = frappe.get_all("Bit Work", {"kind": "Cross-references"}, ["name", "credit", "version"], limit=1)
	return next((work for work in works if can_read(work.name, user)), None)
