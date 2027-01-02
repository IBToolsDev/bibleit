# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""What the app at /read needs to start, in one request. The phone keeps a copy for a start with no signal, so
nothing private is in it. The keys are a contract with frontend/src/data/boot.ts."""

from pathlib import Path

import frappe
from frappe.email.doctype.email_account.email_account import EmailAccount
from frappe.rate_limiter import rate_limit
from frappe.translate import get_translations_from_apps, get_user_translations
from frappe.utils.jinja_globals import is_rtl
from frappe.website.utils import is_signup_disabled

from bibleit import MANUAL_URL
from bibleit.library import (
	can_read,
	get_bibles,
	get_interlinear,
	get_only_work,
	get_original_words,
	get_studies,
)


@frappe.whitelist(allow_guest=True, methods=["GET"])  # nosemgrep: guest-whitelisted-method
@rate_limit(limit=1200, seconds=60)
def get_boot() -> dict:
	lang = frappe.local.lang or "en"
	starting_bible = frappe.db.get_single_value("Bit Settings", "starting_bible")
	return {
		"bibles": get_bibles(frappe.session.user),
		"cross_references": get_only_work("Cross-references", frappe.session.user),
		"topics": get_only_work("Topics", frappe.session.user),
		"studies": get_studies(frappe.session.user),
		"words": get_original_words(frappe.session.user),
		"interlinear": get_interlinear(frappe.session.user),
		"starting_bible": starting_bible if can_read(starting_bible, frappe.session.user) else None,
		"can_add_bibles": frappe.has_permission("Bit Work", "create"),
		"can_sign_up": not is_signup_disabled() and bool(EmailAccount.find_default_outgoing()),
		"manual_url": MANUAL_URL,
		"lang": lang,
		"languages": get_languages(),
		"rtl": bool(is_rtl()),
		"translations": get_translations(lang) if lang != "en" else {},
	}


def get_languages() -> list[dict[str, str]]:
	"""The languages that the app speaks, each with its own name."""
	codes = [
		"en",
		*(
			path.stem.replace("_", "-")
			for path in Path(frappe.get_app_path("bibleit", "locale")).glob("*.po")
		),
	]
	return frappe.get_all(
		"Language",
		{"name": ("in", codes), "enabled": 1},
		["name", "language_name as title"],
		order_by="language_name",
	)


def get_translations(lang: str) -> dict[str, str]:
	"""The words of this app and what the site itself translated: the app shows no other app's words."""
	return {**get_translations_from_apps(lang, ["bibleit"]), **get_user_translations(lang)}
