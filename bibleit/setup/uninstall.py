# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""What Frappe's uninstall leaves behind: the dock, the job, the user defaults, the portal menu item and the files."""

import frappe


def remove_leftovers() -> None:
	"""after_uninstall. A dry run calls this too, so nothing goes before the app is really gone."""
	if "bibleit" in frappe.get_installed_apps():
		return

	frappe.db.delete("DefaultValue", {"defkey": ("like", r"bit\_%")})

	# The app's own dock, and the arrangements of it that the site and its users saved.
	for dock in frappe.get_all("Dock", {"app": "bibleit"}, pluck="name"):
		frappe.delete_doc("Dock", dock, force=True, ignore_permissions=True, delete_permanently=True)

	# Frappe drops a job only at the next migrate. Until then every run of it would fail.
	for job in frappe.get_all("Scheduled Job Type", {"method": ("like", "bibleit.%")}, pluck="name"):
		frappe.delete_doc(
			"Scheduled Job Type", job, force=True, ignore_permissions=True, delete_permanently=True
		)

	# The zips of a church's own Bibles. Frappe would first look for the Bible of a file, which is gone by now.
	for file in frappe.get_all("File", {"attached_to_doctype": "Bit Work"}, pluck="name"):
		frappe.db.set_value("File", file, "attached_to_doctype", None)
		frappe.delete_doc("File", file, force=True, ignore_permissions=True, delete_permanently=True)

	if frappe.db.exists("DocType", "Portal Settings"):
		remove_menu_item()

	# The uninstall made its own commit before this.
	frappe.db.commit()  # nosemgrep


def remove_menu_item() -> None:
	"""Only Frappe 16 has a portal menu."""
	portal = frappe.get_single("Portal Settings")
	for item in portal.get_all_menu_items():
		if item.route == "/read":
			portal.remove(item)

	portal.save(ignore_permissions=True)
