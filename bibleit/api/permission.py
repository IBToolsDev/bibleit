# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

from frappe.utils.user import is_website_user


def has_app_permission() -> bool:
	"""The tile on the Apps screen is for desk users. Everyone else has Bibleit in the portal menu.

	After sign-in, Frappe sends a website user who has exactly one tile to that tile. So a tile here would take
	the people of a church away from the page that their website opens for them.
	"""
	return not is_website_user()
