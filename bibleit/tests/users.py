# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""Test users with invented names. A user with no desk role is a Website User, as the people of a church are."""

from importlib.util import find_spec

import frappe

# Frappe 17 took the menu out.
HAS_PORTAL_MENU = bool(find_spec("frappe.website.doctype.portal_settings"))


def make_user(email: str, first_name: str, *roles: str) -> str:
	"""Make the user, or give an existing one exactly these roles. The answer is the name of the User."""
	name = frappe.db.get_value("User", {"email": email})
	user = frappe.get_doc("User", name) if name else frappe.new_doc("User")
	user.update({"email": email, "first_name": first_name, "send_welcome_email": 0})
	user.set("roles", [{"role": role} for role in roles])
	user.save(ignore_permissions=True)
	return user.name
