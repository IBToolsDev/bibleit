# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""What the app adds to a site: the tile, the menu item, the desk pages, the settings and the reading plans."""

from unittest import skipUnless
from unittest.mock import patch

import frappe
from frappe.apps import get_apps, get_default_path
from frappe.tests import IntegrationTestCase
from frappe.website.utils import get_home_page

from bibleit import MANUAL_URL
from bibleit.plans import SHIPPED, insert_shipped_plans
from bibleit.tests.users import HAS_PORTAL_MENU, make_user


class TestAppsScreen(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.website_user = make_user("bit-website-user@example.com", "Ruth")
		cls.desk_user = make_user("bit-desk-user@example.com", "Grace", "System Manager")

	def get_tiles(self) -> list[str]:
		frappe.local.request_cache.clear()
		return [app["route"] for app in get_apps() if app["name"] == "bibleit"]

	def get_page_after_sign_in(self) -> str:
		"""As LoginManager.set_user_info finds it for a website user."""
		frappe.local.request_cache.clear()
		return get_default_path() or get_home_page()

	def test_only_desk_users_have_the_tile(self):
		for user, tiles in ((self.desk_user, ["/read"]), (self.website_user, []), ("Guest", [])):
			with self.subTest(user=user), self.set_user(user):
				self.assertEqual(self.get_tiles(), tiles)

	def test_a_website_user_lands_on_the_same_page_with_and_without_the_app(self):
		others = [app for app in frappe.get_installed_apps() if app != "bibleit"]
		with self.set_user(self.website_user):
			with_app = self.get_page_after_sign_in()
			with patch.object(frappe, "get_installed_apps", return_value=others):
				without_app = self.get_page_after_sign_in()

		self.assertEqual(with_app, without_app)

	@skipUnless(HAS_PORTAL_MENU, "Frappe 17 has no portal menu")
	def test_the_portal_menu_leads_to_the_app(self):
		from frappe.website.utils import get_portal_sidebar_items

		with self.set_user(self.website_user):
			menu = [(item["title"], item["route"]) for item in get_portal_sidebar_items()]

		self.assertIn(("Bibleit", "/read"), menu)


class TestDesk(IntegrationTestCase):
	def test_the_manual_stands_under_home_and_opens_on_the_wiki(self):
		home, manual, *_others = frappe.get_doc("Sidebar", "Bibleit").items
		self.assertEqual((home.label, home.link_to), ("Home", "Bibleit"))
		self.assertEqual((manual.label, manual.link_type, manual.url), ("Manual", "URL", MANUAL_URL))

	def test_search_engines_are_kept_out_until_the_site_manager_lets_them_in(self):
		self.assertFalse(frappe.new_doc("Bit Settings").list_in_search_engines)

	def test_only_a_system_manager_reads_the_settings(self):
		manager = make_user("bit-desk-user@example.com", "Grace", "System Manager")
		editor = make_user("bit-desk-user-2@example.com", "Mark", "Website Manager")
		for right in ("read", "write"):
			self.assertTrue(frappe.has_permission("Bit Settings", right, user=manager))
			self.assertFalse(frappe.has_permission("Bit Settings", right, user=editor))


class TestShippedPlans(IntegrationTestCase):
	def setUp(self):
		super().setUp()
		frappe.db.delete("Bit Plan")
		insert_shipped_plans()

	def test_everyone_sees_each_of_them(self):
		plans = frappe.get_all(
			"Bit Plan", {"offered": 1, "removed": 0, "owner": "Administrator"}, pluck="name"
		)
		self.assertEqual(sorted(plans), sorted(SHIPPED))

	def test_a_second_run_brings_back_only_what_is_missing(self):
		"""What the site manager wrote stays."""
		frappe.db.set_value("Bit Plan", "john-21", {"title": "John with us", "offered": 0})
		frappe.delete_doc("Bit Plan", "mcheyne")
		insert_shipped_plans()

		self.assertEqual(
			frappe.db.get_value("Bit Plan", "john-21", ["title", "offered"]), ("John with us", 0)
		)
		self.assertTrue(frappe.db.exists("Bit Plan", "mcheyne"))

	def test_both_hooks_are_there(self):
		for hook in ("after_install", "after_migrate"):
			self.assertIn("bibleit.plans.insert_shipped_plans", frappe.get_hooks(hook, app_name="bibleit"))
