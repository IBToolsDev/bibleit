# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""Install Bibleit on a site that does not have it, uninstall it, and name every table, row and setting that is
new or gone afterwards. Run it in the folder sites of a bench, on a test site:

    ../env/bin/python ../apps/bibleit/scripts/check_uninstall.py <site>
"""

import sys

import frappe
from frappe.installer import install_app, remove_app

# Frappe writes these for every app, and keeps them: its logs, and the list of installed apps, which it writes
# anew each time.
KEPT_BY_FRAPPE = {
	"tabDeleted Document",
	"tabError Log",
	"tabInstalled Application",
	"tabPatch Log",
	"tabVersion",
}
# A row is known by its name. These tables have none, or a new one each time that Frappe writes the same row.
KEYS = {
	"tabSingles": ("doctype", "field", "value"),
	"tabDefaultValue": ("parent", "defkey", "defvalue"),
	"tabSessions": ("sid",),
	"tabFlow Agent Skill": ("parent", "skill"),
	"tabFlow Agent Tool": ("parent", "tool"),
	"__Auth": ("doctype", "name", "fieldname"),
	"__global_search": ("doctype", "name"),
	"__UserSettings": ("user", "doctype"),
}


def read_records() -> set[tuple]:
	records = set()
	for table in frappe.db.get_tables(cached=False):
		if table in KEPT_BY_FRAPPE or not (table.startswith("tab") or table in KEYS):
			continue

		records.add((table,))
		rows = frappe.qb.from_(frappe.qb.Table(table)).select(*KEYS.get(table, ("name",))).run()
		# A setting that Frappe saved again has a new time, and the same values.
		records.update((table, *row) for row in rows if "modified" not in row)
	return records


def run(site: str, step=None) -> set[tuple]:
	"""The records of the site after the step."""
	with frappe.init_site(site):
		frappe.connect()
		if step:
			step()
			# As the command install-app does.
			frappe.db.commit()  # nosemgrep
		elif "bibleit" in frappe.get_installed_apps():
			sys.exit(f"{site} has Bibleit already, and this would delete it.")

		return read_records()


def check(site: str) -> int:
	before = run(site)
	run(site, lambda: install_app("bibleit"))
	after = run(site, lambda: remove_app("bibleit", yes=True, no_backup=True))

	for word, records in (("new", after - before), ("gone", before - after)):
		for record in sorted(records, key=str):
			print(word, *record)

	print(f"{len(before)} records before, {len(after)} after.")
	return int(before != after)


if __name__ == "__main__":
	sys.exit(check(sys.argv[1]))
