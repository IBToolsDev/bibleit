# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The email that a reading waits: when it comes, when it does not, and what it says."""

from contextlib import AbstractContextManager
from datetime import UTC, datetime
from unittest.mock import Mock, patch
from uuid import uuid4
from zoneinfo import ZoneInfo

import frappe
from frappe.email.doctype.email_account.email_account import EmailAccount
from frappe.utils import get_system_timezone

from bibleit.api import groups, plans
from bibleit.api.member import save_reminder
from bibleit.jobs import reminders
from bibleit.tests.test_plans import PlansTestCase, save_plan
from bibleit.tests.users import make_user

SENDMAIL = frappe.sendmail
DEFAULTS = ("bit_reminder_hour", "bit_time_zone", "bit_reminded_for")


def get_moment(time: str) -> datetime:
	return datetime.fromisoformat(time).replace(tzinfo=UTC)


def get_site_time(time: str) -> datetime:
	"""The time as Frappe writes it into a record."""
	return get_moment(time).astimezone(ZoneInfo(get_system_timezone())).replace(tzinfo=None)


class RemindersTestCase(PlansTestCase):
	def setUp(self):
		super().setUp()
		frappe.db.delete("DefaultValue", {"defkey": ("in", DEFAULTS)})
		frappe.clear_cache()
		account = EmailAccount.create_dummy()
		self.enterContext(patch.object(EmailAccount, "find_outgoing", return_value=account))
		# Each email makes its own commit, which would keep the records of the test.
		self.enterContext(patch.object(frappe.db, "commit"))
		self.sendmail = self.enterContext(patch.object(frappe, "sendmail"))
		self.plan = save_plan()

	def at(self, time: str) -> AbstractContextManager:
		"""The clock of the job, given in UTC."""
		clock = Mock(now=get_moment(time).astimezone)
		return patch.multiple(reminders, datetime=clock, now_datetime=lambda: get_site_time(time))

	def start(self, user: str, time: str, hour: int, time_zone: str) -> None:
		"""This person starts the plan and chooses a reminder at *time*."""
		with self.at(time), self.set_user(user):
			plans.save_progress(self.plan)
			save_reminder(hour, time_zone)
		frappe.db.set_value("User", user, "last_active", get_site_time(time))

	def get_mails(self, *times: str) -> list[str]:
		"""Run the job at each time. The answer has each email as "time address"."""
		mails = []
		for time in times:
			self.sendmail.reset_mock()
			with self.at(time), self.set_user("Administrator"):
				reminders.send()
			for call in self.sendmail.call_args_list:
				mails.extend(f"{time} {address}" for address in call.kwargs["recipients"])
		return mails


class TestWhen(RemindersTestCase):
	RUTH = "bit-ruth@example.com"

	def test_it_comes_at_the_hour_of_the_person_once_a_day(self):
		"""7:00 in Manila is 23:00 UTC of the day before."""
		self.start(self.ruth, "2026-12-24 04:00", 7, "Asia/Manila")
		times = [
			f"2026-12-{day} {hour:02}:{minute}"
			for day in (24, 25)
			for hour in range(5, 24)
			for minute in ("00", "30")
		]
		self.assertEqual(
			self.get_mails(*times), [f"2026-12-24 23:00 {self.RUTH}", f"2026-12-25 23:00 {self.RUTH}"]
		)

	def test_each_time_zone_has_its_own_day(self):
		for time_zone, hour, expected in (
			("America/New_York", 0, "2026-12-25 05:00"),
			("America/New_York", 23, "2026-12-25 04:00"),
			("Pacific/Kiritimati", 7, "2026-12-24 17:00"),
			("Pacific/Pago_Pago", 7, "2026-12-24 18:00"),
			("Asia/Kolkata", 7, "2026-12-25 02:00"),
			("UTC", 14, "2026-12-24 14:00"),
		):
			with self.subTest(time_zone, hour=hour):
				frappe.db.delete("Bit Plan Progress")
				self.start(self.ruth, "2026-12-24 13:00", hour, time_zone)
				times = [f"2026-12-{24 + hours // 24} {hours % 24:02}:00" for hours in range(14, 37)]
				self.assertEqual(self.get_mails(*times), [f"{expected} {self.RUTH}"])

	def test_an_hour_that_comes_twice_sends_one_email(self):
		"""New York sets its clocks back on November 1, 2026, so 1:00 is at 05:00 and at 06:00 UTC."""
		self.start(self.ruth, "2026-10-31 12:00", 1, "America/New_York")
		times = ("2026-11-01 05:00", "2026-11-01 06:00", "2026-11-01 07:00", "2026-11-02 06:00")
		self.assertEqual(
			self.get_mails(*times), [f"2026-11-01 05:00 {self.RUTH}", f"2026-11-02 06:00 {self.RUTH}"]
		)

	def test_an_hour_that_has_passed_today_sends_nothing_today(self):
		self.start(self.ruth, "2026-12-24 12:00", 7, "UTC")
		self.assertEqual(
			self.get_mails("2026-12-24 12:00", "2026-12-24 23:00", "2026-12-25 06:59", "2026-12-25 07:00"),
			[f"2026-12-25 07:00 {self.RUTH}"],
		)

	def test_a_site_that_slept_sends_late_and_only_once(self):
		self.start(self.ruth, "2026-12-24 12:00", 20, "UTC")
		times = ("2026-12-25 03:00", "2026-12-25 04:00", "2026-12-28 21:00", "2026-12-28 22:00")
		self.assertEqual(
			self.get_mails(*times), [f"2026-12-25 03:00 {self.RUTH}", f"2026-12-28 21:00 {self.RUTH}"]
		)

	def test_nothing_comes_to_whoever_has_read(self):
		self.start(self.ruth, "2026-12-24 12:00", 20, "UTC")
		plans.save_progress(self.plan, done="1.1", on="2026-12-24")
		times = ("2026-12-24 20:00", "2026-12-25 03:00", "2026-12-25 20:00")
		self.assertEqual(self.get_mails(*times), [f"2026-12-25 20:00 {self.RUTH}"])

		plans.save_progress(self.plan, on="2026-12-27")
		self.assertEqual(self.get_mails("2026-12-27 02:00"), [])

	def test_nothing_comes_without_an_open_plan(self):
		self.start(self.ruth, "2026-12-24 12:00", 7, "UTC")
		plans.save_progress(self.plan, removed=True)
		self.assertEqual(self.get_mails("2026-12-25 07:00"), [])

		plans.save_progress(self.plan, removed=False, done="3.1")
		self.assertEqual(self.get_mails("2026-12-26 07:00"), [])

		plans.save_progress(self.plan, undone="3.1")
		self.assertEqual(self.get_mails("2026-12-27 07:00"), [f"2026-12-27 07:00 {self.RUTH}"])

		frappe.db.delete("Bit Plan", self.plan)
		self.assertEqual(self.get_mails("2026-12-28 07:00"), [])

	def test_a_plan_that_somebody_starts_in_the_evening_waits_for_the_next_morning(self):
		self.start(self.ruth, "2026-12-20 12:00", 7, "UTC")
		plans.save_progress(self.plan, done="3.1")
		mornings = [f"2026-12-{day} {hour:02}:00" for day in range(21, 25) for hour in range(7, 21)]
		self.assertEqual(self.get_mails(*mornings), [])

		plans.save_progress(self.plan, undone="3.1")
		self.assertEqual(
			self.get_mails("2026-12-24 21:00", "2026-12-25 07:00"), [f"2026-12-25 07:00 {self.RUTH}"]
		)

	def test_whoever_comes_back_in_the_evening_gets_no_email_that_night(self):
		self.start(self.ruth, "2026-12-01 12:00", 7, "UTC")
		self.get_mails(*(f"2026-12-{day:02} 07:00" for day in range(2, 25)))
		frappe.db.set_value("User", self.ruth, "last_active", get_site_time("2026-12-24 21:10"))
		self.assertEqual(
			self.get_mails("2026-12-24 22:00", "2026-12-25 07:00"), [f"2026-12-25 07:00 {self.RUTH}"]
		)

	def test_a_plan_that_its_maker_took_off_goes_on(self):
		self.start(self.daniel, "2026-12-24 12:00", 7, "UTC")
		save_plan(self.plan, removed=True)
		self.assertEqual(self.get_mails("2026-12-25 07:00"), ["2026-12-25 07:00 bit-daniel@example.com"])

	def test_a_group_has_a_reading_too(self):
		readings = ["2026-12-26 MRK.1-2", "2027-01-01 MRK.3"]
		with self.set_user(self.daniel):
			group = groups.save(str(uuid4()), title="Friday", readings=readings)
		self.start(self.ruth, "2026-12-24 12:00", 7, "UTC")
		plans.save_progress(self.plan, removed=True)
		groups.join(group["join_key"], False)
		# The group has not begun.
		self.assertEqual(self.get_mails("2026-12-25 07:00"), [])
		self.assertEqual(self.get_mails("2026-12-26 07:00"), [f"2026-12-26 07:00 {self.RUTH}"])

		plans.save_progress(group["progress_key"], done="1.1", on="2026-12-26")
		self.assertEqual(self.get_mails("2026-12-26 20:00"), [])
		# The next one is there as soon as the day is over.
		self.assertEqual(self.get_mails("2026-12-27 07:00"), [f"2026-12-27 07:00 {self.RUTH}"])
		plans.save_progress(group["progress_key"], done="2.1", on="2026-12-27")
		self.assertEqual(self.get_mails("2026-12-28 07:00"), [])

		plans.save_progress(group["progress_key"], undone="2.1")
		with self.set_user(self.daniel):
			groups.save_together(group["name"], group["progress_key"], 2, on="2026-12-28")
		self.assertEqual(self.get_mails("2026-12-29 07:00"), [])

	def test_whoever_was_away_for_two_weeks_gets_no_more(self):
		self.start(self.ruth, "2026-12-01 12:00", 7, "UTC")
		times = [f"2026-12-{day:02} 07:00" for day in range(2, 20)]
		self.assertEqual(len(self.get_mails(*times)), 14)
		frappe.db.set_value("User", self.ruth, "last_active", None)
		self.assertEqual(self.get_mails("2026-12-20 07:00"), [])

	def test_nothing_comes_to_a_disabled_user(self):
		self.start(self.ruth, "2026-12-24 12:00", 7, "UTC")
		frappe.db.set_value("User", self.ruth, "enabled", 0)
		self.addCleanup(frappe.db.set_value, "User", self.ruth, "enabled", 1)
		self.assertEqual(self.get_mails("2026-12-25 07:00"), [])

	def test_a_site_that_sends_no_email_ends_quietly(self):
		self.start(self.ruth, "2026-12-24 12:00", 7, "UTC")
		with patch.object(EmailAccount, "find_outgoing", return_value=None):
			self.assertEqual(self.get_mails("2026-12-25 07:00"), [])
			self.assertIsNone(plans.get_mine()["reminder"])
		self.assertEqual(self.get_mails("2026-12-25 08:00"), [f"2026-12-25 08:00 {self.RUTH}"])

	def test_one_person_that_fails_does_not_stop_the_others(self):
		for user in (self.ruth, self.daniel):
			self.start(user, "2026-12-24 12:00", 7, "UTC")
		frappe.defaults.set_user_default("bit_time_zone", "Nowhere", self.ruth)

		with patch.object(frappe.db, "rollback") as rollback, patch.object(frappe, "log_error") as log_error:
			mails = self.get_mails("2026-12-25 07:00")
		self.assertEqual(mails, ["2026-12-25 07:00 bit-daniel@example.com"])
		rollback.assert_called_once()
		log_error.assert_called_once()
		self.assertNotIn(self.plan, str(log_error.call_args))


class TestChoice(RemindersTestCase):
	def test_it_answers_what_the_person_chose(self):
		self.assertEqual(plans.get_mine()["reminder"], {"hour": None, "time_zone": None})
		for hour in (0, 7, 23):
			chosen = {"hour": hour, "time_zone": "Asia/Manila"}
			self.assertEqual(save_reminder(**chosen), chosen)
			self.assertEqual(plans.get_mine()["reminder"], chosen)
		with self.set_user(self.daniel):
			self.assertIsNone(plans.get_mine()["reminder"]["hour"])

		self.assertEqual(save_reminder(None, "Asia/Manila"), {"hour": None, "time_zone": None})
		self.assertFalse(frappe.db.exists("DefaultValue", {"parent": self.ruth, "defkey": ("in", DEFAULTS)}))

	def test_it_goes_along_when_the_address_of_the_person_changes(self):
		chosen = save_reminder(7, "Asia/Manila")
		with self.set_user("Administrator"):
			old = make_user("bit-old@example.com", "Hannah")
			frappe.defaults.set_user_default("bit_place", '{"work": "kjv"}', old)
			frappe.defaults.set_user_default("bit_reminder_hour", 6, old)
			new = frappe.rename_doc("User", old, "bit-new@example.com", force=True)
		self.assertEqual(frappe.defaults.get_user_default("bit_reminder_hour", new), "6")
		self.assertEqual(frappe.defaults.get_user_default("bit_place", new), '{"work": "kjv"}')
		self.assertFalse(frappe.db.exists("DefaultValue", {"parent": old, "defkey": ("like", "bit%")}))
		self.assertEqual(plans.get_mine()["reminder"], chosen)

	def test_what_is_no_hour_or_no_time_zone_is_refused(self):
		for hour, time_zone in (
			(24, "UTC"),
			(-1, "UTC"),
			(7, None),
			(7, ""),
			(7, "Mars/Olympus"),
			(7, "../../etc/passwd"),
			(7, "/etc/localtime"),
			(7, "asia/manila"),
		):
			with self.subTest(hour, time_zone=time_zone), self.assertRaises(frappe.ValidationError):
				save_reminder(hour, time_zone)

	def test_a_guest_has_no_reminder(self):
		self.assertNotIn(save_reminder, frappe.guest_methods)


class TestMail(RemindersTestCase):
	def test_it_says_only_that_a_reading_waits(self):
		self.start(self.ruth, "2026-12-24 12:00", 7, "UTC")
		self.assertTrue(self.get_mails("2026-12-25 07:00"))
		mail = self.sendmail.call_args.kwargs
		self.assertEqual(mail["subject"], "Your reading for today is ready")
		self.assertIn("/read/today", mail["message"])
		self.assertIn("choose Reminder", mail["message"])
		for word in ("With my children", self.plan, "GEN", "Genesis", "Ruth"):
			self.assertNotIn(word, str(mail))

	def test_it_speaks_the_language_of_the_person(self):
		frappe.db.set_value("User", self.ruth, "language", "es")
		self.addCleanup(frappe.db.set_value, "User", self.ruth, "language", None)
		frappe.clear_document_cache("User", self.ruth)
		self.start(self.ruth, "2026-12-24 12:00", 7, "UTC")
		with patch.object(reminders, "_", lambda text, lang: f"{lang}: {text}"):
			self.assertTrue(self.get_mails("2026-12-25 07:00"))
		self.assertEqual(self.sendmail.call_args.kwargs["subject"], "es: Your reading for today is ready")

	def test_frappe_puts_it_into_the_queue(self):
		self.start(self.ruth, "2026-12-24 12:00", 7, "UTC")
		self.sendmail.side_effect = SENDMAIL
		self.assertTrue(self.get_mails("2026-12-25 07:00"))
		queued = frappe.get_all(
			"Email Queue Recipient", {"recipient": "bit-ruth@example.com"}, pluck="parent"
		)
		self.assertEqual(len(queued), 1)
