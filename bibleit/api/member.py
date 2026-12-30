# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The signed-in person."""

import frappe
from frappe.sessions import get_csrf_token


@frappe.whitelist(methods=["GET"])
def get_session() -> dict[str, str]:
	"""Whose session this is, and the token that Frappe wants with each change. The page has neither of them,
	because the phone keeps the page."""
	return {"user": frappe.session.user, "csrf_token": get_csrf_token()}
