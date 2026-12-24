# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The Bibles of the site."""

import frappe


def can_read(work: str, user: str) -> bool:
	"""Whether *user* may read the Bible *work*. Every Bible is free to all once its text was loaded, and stays
	so while a newer text is on its way."""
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
