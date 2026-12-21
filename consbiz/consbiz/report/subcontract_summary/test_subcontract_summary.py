# Copyright (c) 2026, Siricons and Contributors
# See license.txt

from unittest.mock import patch

import frappe
from frappe.tests import UnitTestCase

from consbiz.consbiz.report.subcontract_summary import subcontract_summary as report


class TestSubcontractSummary(UnitTestCase):
	def test_execute_computes_remaining_amount(self):
		rows = [
			frappe._dict(
				name="SC-001",
				project="PRJ-1",
				supplier_name="ผรม. ก",
				status="Active",
				original_amount=100000,
				variation_amount=20000,
				total_amount=120000,
				claimed_amount=45000,
				progress_percent=37.5,
				retention_held=2250,
				advance_recovered=5000,
				penalty_total=0,
			)
		]
		with patch("frappe.get_list", return_value=rows):
			columns, data = report.execute({})

		self.assertEqual(len(columns), 13)
		self.assertEqual(len(data), 1)
		self.assertEqual(data[0].remaining_amount, 75000.0)
