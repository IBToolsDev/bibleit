# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

import frappe


def execute():
	"""All that a site has by now came from the catalog, and everyone could read it."""
	frappe.db.set_value("Bit Work", {"source": ("!=", "Own file")}, "who_can_read", "Everyone")
