# Copyright (c) 2026, Siricons and Contributors
# See license.txt

from datetime import date
from unittest.mock import patch

import frappe
from frappe.tests import UnitTestCase

from consbiz.consbiz.report.saraban_response_sla import saraban_response_sla as report


class TestSarabanResponseSla(UnitTestCase):
	def test_execute_filters_overdue_and_labels_sla(self):
		rows = [
			frappe._dict(
				name="LI-1",
				document_no="001/2569",
				title="ด่วน",
				project="PRJ-1",
				receiver_name="นาย ก",
				receive_date=date(2026, 12, 10),
				due_date=date(2026, 12, 18),
				status="รอเสนอ",
			),
			frappe._dict(
				name="LI-2",
				document_no="002/2569",
				title="ปกติ",
				project="PRJ-1",
				receiver_name="นาย ข",
				receive_date=date(2026, 12, 15),
				due_date=date(2026, 12, 30),
				status="รอเสนอ",
			),
		]
		with patch("frappe.get_list", return_value=rows):
			cols, all_data = report.execute({"as_of_date": "2026-12-21"})
			_, overdue_only = report.execute({"as_of_date": "2026-12-21", "only_overdue": 1})

		self.assertEqual(len(cols), 10)
		self.assertEqual(len(all_data), 2)
		self.assertEqual(all_data[0].days_left, -3)
		self.assertEqual(all_data[0].sla, "เกินกำหนด")
		self.assertEqual(all_data[1].sla, "ปกติ")
		self.assertEqual(len(overdue_only), 1)
		self.assertEqual(overdue_only[0].name, "LI-1")
