# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

import frappe

from bibleit.private import PrivateDocument


class BitPlanProgress(PrivateDocument):
	"""How far one person is in a plan. Only `api/plans.py` writes it, so that no tick is lost."""


def on_doctype_update():
	frappe.db.add_index("Bit Plan Progress", ["owner", "plan"])
