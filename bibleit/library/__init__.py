# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The Bibles of the site, and what helps to study them."""

import frappe

from bibleit.library.catalog import get_catalog


def can_read(work: str, user: str) -> bool:
	"""Whether *user* may read *work*, a Bible or a help such as the cross-references, once its text was loaded, and
	also while a newer text is on its way."""
	found = frappe.db.get_value("Bit Work", work, ["version", "who_can_read"], as_dict=True)
	return bool(found and found.version and (found.who_can_read == "Everyone" or user != "Guest"))


def get_bibles(user: str) -> list[dict]:
	"""The Bibles that *user* may read, the first one added first, each with who reads it aloud. A phone deletes one
	that is not for everyone when its person signs out."""
	fields = [
		"name",
		"title",
		"short_title",
		"language",
		"direction",
		"license",
		"credit",
		"source",
		"who_can_read",
		"version",
		"books",
	]
	bibles = frappe.get_all("Bit Work", {"kind": "Bible"}, fields, order_by="creation, name")
	recordings = {work["code"]: work.get("recordings", []) for work in get_catalog()}
	return [
		{**bible, "books": frappe.parse_json(bible.books), "recordings": recordings.get(bible.name, [])}
		for bible in bibles
		if can_read(bible.name, user)
	]


def get_studies(user: str) -> list[dict]:
	"""The study notes and the dictionaries that *user* may read."""
	kinds = ["in", ["Study notes", "Dictionary"]]
	fields = ["name", "title", "kind", "credit", "version"]
	works = frappe.get_all("Bit Work", {"kind": kinds}, fields, order_by="creation, name")
	return [work for work in works if can_read(work.name, user)]


def get_only_work(kind: str, user: str) -> dict | None:
	"""The cross-references or the topics of the site, when it has them."""
	works = frappe.get_all("Bit Work", {"kind": kind}, ["name", "credit", "version"], limit=1)
	return next((work for work in works if can_read(work.name, user)), None)


def get_original_words(user: str) -> dict | None:
	"""The Hebrew and Greek words of the site, with the code of the `bible` that they stand behind. Without that Bible
	nobody can use them, so then there are none."""
	fields = ["name", "credit", "version", "source_id"]
	work = frappe.db.get_value("Bit Work", {"kind": "Words"}, fields, as_dict=True)
	if not work or not can_read(work.name, user):
		return None

	bible = frappe.db.get_value("Bit Work", {"kind": "Bible", "source_id": work.pop("source_id")}, "name")
	return {**work, "bible": bible} if bible and can_read(bible, user) else None


def get_interlinear(user: str) -> list[dict]:
	"""The Hebrew Old Testament and the Greek New Testament, word by word, as far as the site has them."""
	fields = ["name", "language", "credit", "version"]
	works = frappe.get_all("Bit Work", {"kind": "Word by word"}, fields, order_by="creation, name")
	return [work for work in works if can_read(work.name, user)]
