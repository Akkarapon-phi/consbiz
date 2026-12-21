# Copyright (c) 2026, Siricons and Contributors
# See license.txt

from datetime import date
from unittest.mock import patch

import frappe
from frappe.tests import UnitTestCase

from consbiz.consbiz.report.retention_aging import retention_aging as report


class TestRetentionAging(UnitTestCase):
	def test_bucket_of(self):
		self.assertEqual(report.bucket_of(-5), "not_due")
		self.assertEqual(report.bucket_of(0), "not_due")
		self.assertEqual(report.bucket_of(15), "d_1_30")
		self.assertEqual(report.bucket_of(45), "d_31_60")
		self.assertEqual(report.bucket_of(75), "d_61_90")
		self.assertEqual(report.bucket_of(120), "d_90_plus")

	def test_execute_places_amounts_in_aging_buckets(self):
		rows = [
			frappe._dict(
				name="RR-1",
				project="PRJ-1",
				customer="Cust",
				posting_date=date(2026, 10, 1),
				due_date=date(2026, 11, 1),
				outstanding_amount=5000,
				status="Overdue",
			)
		]
		with (
			patch("frappe.has_permission", return_value=True),
			patch("frappe.get_list", return_value=rows),
		):
			columns, data = report.execute({"side": "Receivable", "as_of_date": "2026-12-21"})

		self.assertEqual(len(columns), 12)
		self.assertEqual(len(data), 1)
		self.assertEqual(data[0].days_overdue, 50)
		self.assertEqual(data[0].d_31_60, 5000.0)
		self.assertEqual(data[0].not_due, 0.0)
