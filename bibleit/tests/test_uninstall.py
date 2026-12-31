# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""What Frappe's uninstall keeps goes with the app. scripts/check_uninstall.py compares a whole site before the
install and after a real uninstall, which no test can do: dropping a table ends the transaction."""

from os.path import exists
from unittest.mock import patch

import frappe
from frappe import installer
from frappe.tests import IntegrationTestCase

from bibleit.setup.uninstall import remove_leftovers
from bibleit.tests.users import HAS_PORTAL_MENU


class TestUninstall(IntegrationTestCase):
	def setUp(self):
		super().setUp()
		self.enterContext(patch.object(frappe.db, "commit"))
		self.enterContext(patch.object(installer, "_sync_installed_apps_to_site_config"))
		# Runs last: clear_cache itself can store the hooks again without the app that this test took away.
		self.addCleanup(frappe.client_cache.delete_value, "app_hooks")
		self.addCleanup(setattr, frappe.local, "doc_events_hooks", None)
		self.addCleanup(frappe.clear_cache)
		self.addCleanup(frappe.db.rollback)

		for key in ("bit_test", "bitten"):
			frappe.defaults.set_user_default(key, "1", "Administrator")

		dock = {"doctype": "Dock", "app": "bibleit", "user": "Administrator"}
		frappe.get_doc(dock).insert(ignore_permissions=True)

		file = frappe.get_doc(
			{"doctype": "File", "file_name": "bible.zip", "is_private": 1, "content": b"Ruth"}
		)
		file.insert().db_set({"attached_to_doctype": "Bit Work", "attached_to_name": "own"})
		self.file = file.get_full_path()

	def get_leftovers(self) -> tuple[int, bool, bool, int]:
		"""The docks of the app, its menu item, its user default and its jobs."""
		routes = []
		if HAS_PORTAL_MENU:
			routes = [item.route for item in frappe.get_single("Portal Settings").get_all_menu_items()]
		default = frappe.db.exists("DefaultValue", {"defkey": "bit_test"})
		jobs = frappe.db.count("Scheduled Job Type", {"method": ("like", "bibleit.%")})
		return frappe.db.count("Dock", {"app": "bibleit"}), "/read" in routes, bool(default), jobs

	def test_the_dock_the_jobs_the_menu_item_and_the_defaults_go(self):
		self.assertEqual(self.get_leftovers(), (2, HAS_PORTAL_MENU, True, 2))

		# Frappe has dropped the record types of the app by then.
		frappe.db.delete("DocType", {"name": "Bit Work"})
		frappe.clear_cache(doctype="Bit Work")
		installer.remove_from_installed_apps("bibleit")
		remove_leftovers()
		# Newer versions of Frappe delete a file from the disk only at the commit.
		frappe.db.after_commit.run()

		self.assertEqual(self.get_leftovers(), (0, False, False, 0))
		self.assertFalse(frappe.db.exists("File", {"attached_to_doctype": "Bit Work"}))
		self.assertFalse(exists(self.file))
		self.assertTrue(frappe.db.exists("DefaultValue", {"defkey": "bitten"}))
		self.assertTrue(frappe.db.count("Scheduled Job Type"))

	def test_a_dry_run_removes_nothing(self):
		remove_leftovers()
		self.assertTrue(exists(self.file))
		self.assertEqual(self.get_leftovers(), (2, HAS_PORTAL_MENU, True, 2))
