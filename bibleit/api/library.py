# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The Bibles: their chapters for everyone who may read them, and new ones for whoever may add one."""

import frappe
from frappe import _

from bibleit.library import can_read, catalog
from bibleit.passages import BOOKS, EXTRA_BOOKS


@frappe.whitelist(allow_guest=True, methods=["GET"])  # nosemgrep: guest-whitelisted-method
def get_chapters(work: str, passage: str) -> dict:
	"""The HTML of one chapter ("JHN.3") or of each chapter of a book ("JHN"), and the version of the Bible."""
	if not can_read(work, frappe.session.user):
		frappe.throw(_("This Bible is not on this site."), frappe.DoesNotExistError)

	if passage in BOOKS or passage in EXTRA_BOOKS:
		names = ["like", f"{work}/{passage}.%"]
	else:
		names = f"{work}/{passage}"
	parts = frappe.get_all(
		"Bit Part", {"work": work, "name": names}, ["name", "content"], order_by="position"
	)
	if not parts:
		frappe.throw(_("This Bible has no such chapter."), frappe.DoesNotExistError)

	return {
		"version": frappe.db.get_value("Bit Work", work, "version"),
		"chapters": {part.name.partition("/")[2]: part.content for part in parts},
	}


@frappe.whitelist(methods=["GET"])
def get_catalog() -> list[dict]:
	"""Every Bible that the site can get, with `is_here` on those that it has."""
	frappe.has_permission("Bit Work", "create", throw=True)

	here = set(frappe.get_all("Bit Work", pluck="name"))
	return [{**bible, "is_here": bible["code"] in here} for bible in catalog.get_catalog()]


@frappe.whitelist(methods=["POST"])
def add_works(codes: str | list[str]) -> None:
	"""Add Bibles of the catalog. One that is here already stays as it is, so a second tap does nothing."""
	frappe.has_permission("Bit Work", "create", throw=True)

	bibles = {bible.pop("code"): bible for bible in catalog.get_catalog()}
	for code in frappe.parse_json(codes):
		if code not in bibles:
			frappe.throw(_("There is no Bible with the code {0} to add.").format(code))
		if not frappe.db.exists("Bit Work", code):
			frappe.new_doc("Bit Work", **bibles[code]).insert(set_name=code)
			queue_load(code)


@frappe.whitelist(methods=["POST"])
def load_again(work: str) -> None:
	"""Load the text once more, after it failed or when the first load never came to its end."""
	frappe.get_doc("Bit Work", work).check_permission("write")
	queue_load(work)


def queue_load(work: str) -> None:
	frappe.enqueue("bibleit.library.importer.load_work", queue="long", enqueue_after_commit=True, work=work)
