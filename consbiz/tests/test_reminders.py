# Copyright (c) 2026, Siricons and Contributors
# See license.txt

from datetime import date
from unittest.mock import patch

import frappe
from frappe.tests import UnitTestCase

from consbiz import reminders


class TestReminders(UnitTestCase):
	def test_send_alert_deduplicates_and_skips_inactive_users(self):
		sent_to = []

		def fake_notify(user, payload):
			sent_to.append((user, payload["document_type"], payload["document_name"]))

		with (
			patch.object(reminders, "active_system_user", side_effect=lambda u: u != "disabled@example.com"),
			patch.object(reminders, "already_notified_today", side_effect=lambda u, *a: u == "seen@example.com"),
			patch(
				"frappe.desk.doctype.notification_log.notification_log.enqueue_create_notification",
				side_effect=fake_notify,
			),
		):
			count = reminders.send_alert(
				["ok@example.com", "ok@example.com", "seen@example.com", "disabled@example.com"],
				"Letter In",
				"LI-0001",
				"ทดสอบแจ้งเตือน",
				today=date(2026, 12, 21),
			)

		self.assertEqual(count, 1)
		self.assertEqual(sent_to, [("ok@example.com", "Letter In", "LI-0001")])

	def test_remind_missing_daily_reports_skips_sunday(self):
		# 2026-12-21 is Monday -> yesterday 2026-12-20 is Sunday
		with patch("frappe.get_all") as get_all:
			count = reminders.remind_missing_daily_reports(today=date(2026, 12, 21))
		self.assertEqual(count, 0)
		get_all.assert_not_called()

	def test_remind_saraban_due_sends_overdue_and_soon(self):
		rows = [
			frappe._dict(
				name="LI-1", title="เกินกำหนด", due_date=date(2026, 12, 20), receiver="r@example.com", owner="o@example.com"
			),
			frappe._dict(
				name="LI-2", title="ครบวันนี้", due_date=date(2026, 12, 21), receiver=None, owner="o@example.com"
			),
		]
		calls = []
		with (
			patch("frappe.get_all", return_value=rows),
			patch.object(reminders, "send_alert", side_effect=lambda users, dt, dn, subj, today=None: calls.append((users, dn, subj)) or 1),
		):
			count = reminders.remind_saraban_due(today=date(2026, 12, 21), soon_days=3)

		self.assertEqual(count, 2)
		self.assertEqual(calls[0][0], ["r@example.com"])
		self.assertIn("เกินกำหนด 1 วัน", calls[0][2])
		self.assertEqual(calls[1][0], ["o@example.com"])
		self.assertIn("ครบกำหนดวันนี้", calls[1][2])

	def test_due_now_does_not_repeat_daily(self):
		self.assertEqual([d for d in range(31) if reminders.due_now(d)], [0, 1, 3, 7, 14, 30])
		self.assertEqual([d for d in range(1, 20) if reminders.due_now(-d)], [1, 8, 15])

	def test_send_daily_reminders_isolates_failures(self):
		with (
			patch.object(reminders, "remind_saraban_due", side_effect=RuntimeError("boom")),
			patch.object(reminders, "remind_equipment_overdue", return_value=1),
			patch.object(reminders, "remind_retention_due_soon", return_value=2),
			patch.object(reminders, "remind_contracts_expiring", return_value=0),
			patch.object(reminders, "remind_missing_daily_reports", return_value=3),
			patch.object(reminders, "remind_stale_qa", return_value=0),
			patch("frappe.log_error") as log_error,
		):
			summary = reminders.send_daily_reminders(today=date(2026, 12, 22))

		log_error.assert_called_once()
		self.assertIsNone(summary["saraban_due"])
		self.assertEqual(summary["equipment_overdue"], 1)
		self.assertEqual(summary["retention_due_soon"], 2)
		self.assertEqual(summary["missing_daily_reports"], 3)
