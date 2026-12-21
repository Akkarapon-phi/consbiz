# Copyright (c) 2026, Siricons and Contributors
# See license.txt

from unittest.mock import patch

import frappe
from frappe.tests import UnitTestCase

from consbiz.consbiz.report.boq_vs_actual_cost import boq_vs_actual_cost as report


class TestBoqVsActualCost(UnitTestCase):
	def test_execute_calculates_variance_and_percent_used(self):
		boqs = [
			frappe._dict(
				name="BOQ-001",
				company="Co",
				project="Proj A",
				customer="Cust",
				total_material_cost=600,
				total_labour_cost=400,
				grand_total=1000,
			)
		]
		projects = [frappe._dict(name="PRJ-001", project_name="Proj A")]

		def fake_sum(doctype, project, field):
			self.assertEqual(project, "PRJ-001")
			return 750.0 if doctype == "Purchase Order" else 500.0

		with (
			patch("frappe.get_list", return_value=boqs),
			patch("frappe.get_all", return_value=projects),
			patch.object(report, "sum_by_project", side_effect=fake_sum),
		):
			columns, data = report.execute({})

		self.assertEqual(len(columns), 10)
		self.assertEqual(len(data), 1)
		row = data[0]
		self.assertEqual(row.budget, 1000.0)
		self.assertEqual(row.ordered, 750.0)
		self.assertEqual(row.actual, 500.0)
		self.assertEqual(row.variance, 500.0)
		self.assertEqual(row.pct_used, 50.0)
