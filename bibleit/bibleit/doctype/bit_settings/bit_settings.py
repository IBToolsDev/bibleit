# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

import frappe
from frappe.email.doctype.email_account.email_account import EmailAccount
from frappe.model.document import Document
from frappe.utils.print_format_generator import get_qr_code
from frappe.website.utils import is_signup_disabled


class BitSettings(Document):
	"""The choices of the site manager for the whole site."""

	def onload(self):
		"""What the part "People's Accounts" shows."""
		address = frappe.utils.get_url("/read")
		people = {
			"can_sign_up": not is_signup_disabled(),
			"can_send_email": bool(EmailAccount.find_default_outgoing()),
			"address": address,
			"qr_code": get_qr_code(address),
		}
		self.set_onload("people", people)
