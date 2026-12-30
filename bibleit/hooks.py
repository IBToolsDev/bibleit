# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

app_name = "bibleit"
app_title = "Bibleit"
app_publisher = "IBTools"
app_description = (
	"Bible study tools: read, follow a plan, write notes and learn verses, alone or with a class or a family."
)
app_email = "church@meichthys.com"
app_license = "mit-0"

# Pages
# -----

add_to_apps_screen = [
	{
		"name": "bibleit",
		"logo": "/assets/bibleit/images/logo.svg",
		"title": "Bibleit",
		"route": "/read",
		# The "Open in Desk" link under the app's icon.
		"desk_route": "/desk/bibleit",
		"has_permission": "bibleit.api.permission.has_app_permission",
	}
]

# Portal Settings removes an item whose reference_doctype is not a doctype.
standard_portal_menu_items = [
	{"title": "Bibleit", "route": "/read", "reference_doctype": "Bit Settings"},
]

website_route_rules = [{"from_route": "/read/<path:app_path>", "to_route": "read"}]

# The reading plans that come with the app
# ----------------------------------------

after_install = "bibleit.plans.insert_shipped_plans"
after_migrate = ["bibleit.plans.insert_shipped_plans"]

# Jobs
# ----

# "hourly_long" has 25 minutes. An email has to come in the hour that the person chose.
scheduler_events = {
	"hourly": ["bibleit.jobs.limits.end_stuck_counters"],
	"hourly_long": ["bibleit.jobs.reminders.send"],
}

# Uninstall
# ---------

after_uninstall = "bibleit.setup.uninstall.remove_leftovers"

# Private records (bibleit/private.py): only the owner gets them.
has_permission = {
	"Bit Mark": "bibleit.private.has_permission",
	"Bit Plan Progress": "bibleit.private.has_permission",
	"Bit Memory Verse": "bibleit.private.has_permission",
	"Bit Group": "bibleit.groups.has_permission",
}
permission_query_conditions = {
	"Bit Mark": "bibleit.private.get_permission_query_conditions",
	"Bit Plan Progress": "bibleit.private.get_permission_query_conditions",
	"Bit Memory Verse": "bibleit.private.get_permission_query_conditions",
	"Bit Group": "bibleit.groups.get_permission_query_conditions",
	"Bit Group Member": "bibleit.groups.get_permission_query_conditions",
	"Bit Group Verse": "bibleit.groups.get_permission_query_conditions",
}
doc_events = {
	"Assignment Rule": {"validate": "bibleit.private.refuse_private_reference"},
	"Automation Flow": {"validate": "bibleit.private.refuse_private_reference"},
	"Comment": {"validate": "bibleit.private.refuse_private_reference"},
	"Communication": {"validate": "bibleit.private.refuse_private_reference"},
	"Custom Field": {"validate": "bibleit.private.refuse_private_reference"},
	"Dashboard Chart": {"validate": "bibleit.private.refuse_private_reference"},
	"DuckDB Sync": {"validate": "bibleit.private.refuse_private_reference"},
	"File": {"validate": "bibleit.private.refuse_private_reference"},
	"Flow Knowledge Source": {"validate": "bibleit.private.refuse_private_reference"},
	"Milestone Tracker": {"validate": "bibleit.private.refuse_private_reference"},
	"Notification": {"validate": "bibleit.private.refuse_private_reference"},
	"Property Setter": {"validate": "bibleit.private.refuse_private_reference"},
	"Report": {"validate": "bibleit.private.refuse_private_reference"},
	"Tag Link": {"validate": "bibleit.private.refuse_private_reference"},
	"ToDo": {"validate": "bibleit.private.refuse_private_reference"},
	"Webhook": {"validate": "bibleit.private.refuse_private_reference"},
	"User": {
		"after_rename": "bibleit.private.move_user_defaults",
		"on_trash": "bibleit.private.delete_user_records",
	},
}
override_whitelisted_methods = {
	"frappe.desk.doctype.dashboard_chart.dashboard_chart.get": "bibleit.private.get_chart",
	# The same function by another name.
	"frappe.desk.doctype.dashboard_chart.test_dashboard_chart.get": "bibleit.private.get_chart",
}
# Frappe's Download My Data gives a person these records, and a data deletion request blanks them.
user_data_fields = [
	{"doctype": "Bit Mark", "redact_fields": ["note"]},
	{"doctype": "Bit Plan Progress", "redact_fields": ["plan", "done", "last_read_on"]},
	{"doctype": "Bit Memory Verse", "redact_fields": ["passage", "bible", "due_on", "last_said_on"]},
	{"doctype": "Bit Group Member", "filter_by": "user"},
	# Whoever follows it still needs it.
	{"doctype": "Bit Plan"},
]
