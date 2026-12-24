# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The Bibles of the site."""

import frappe


def can_read(work: str, user: str) -> bool:
	"""Whether *user* may read the Bible *work*. Every Bible is free to all once its text was loaded, and stays
	so while a newer text is on its way."""
	return bool(frappe.db.get_value("Bit Work", work, "version"))
