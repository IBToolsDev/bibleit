# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The signed-in person's own records, for a phone that keeps a copy of them (frontend/src/data/phone.ts)."""

import zlib

import frappe
from frappe import _
from frappe.query_builder import DocType, Order
from frappe.utils import get_datetime

from bibleit.bibleit.doctype.bit_mark.bit_mark import write_time

# What a phone gets of each kind.
FIELDS = {"Bit Mark": ("passage", "bible", "color", "note", "removed", "earlier")}
PAGE = 500


@frappe.whitelist(methods=["GET"])
def get_changes(cursors: str | dict) -> dict[str, dict]:
	"""What changed after the cursor of each kind, which is [modified, name] of the last row that the phone has.

	Removed rows come too. With the last page comes a checksum over all rows of this kind."""
	return {kind: get_page(kind, *after) for kind, after in frappe.parse_json(cursors).items()}


def get_page(kind: str, modified: str, name: str) -> dict:
	table, after = get_table(kind), get_datetime(modified)
	rows = (
		frappe.qb.from_(table)
		.select(table.name, table.modified, *FIELDS[kind])
		.where(table.owner == frappe.session.user)
		.where((table.modified > after) | ((table.modified == after) & (table.name > name)))
		.orderby(table.modified, order=Order.asc)
		.orderby(table.name, order=Order.asc)
		.limit(PAGE + 1)
		.run(as_dict=True)
	)
	is_last = len(rows) <= PAGE
	for row in rows[:PAGE]:
		row.update({"name": str(row.name), "modified": write_time(row.modified)})
	return {"rows": rows[:PAGE], "checksum": get_checksum(get_names(kind)) if is_last else None}


def get_checksum(names: dict[str, str]) -> int:
	"""One number that differs when a phone and the server hold different versions."""
	return sum(zlib.crc32(f"{name} {modified}".encode()) for name, modified in names.items())


@frappe.whitelist(methods=["GET"])
def get_names(kind: str) -> dict[str, str]:
	"""Name and `modified` of each row, to find out what differs."""
	table = get_table(kind)
	rows = frappe.qb.from_(table).select(table.name, table.modified).where(table.owner == frappe.session.user)
	return {str(name): write_time(modified) for name, modified in rows.run()}


def get_table(kind: str) -> frappe.qb.Table:
	if kind not in FIELDS:
		frappe.throw(_("There is no such kind of record."))
	return DocType(kind)
