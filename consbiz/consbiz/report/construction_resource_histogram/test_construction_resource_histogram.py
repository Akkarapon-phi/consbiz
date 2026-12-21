# Copyright (c) 2026, Siricons and Contributors
# See license.txt

from datetime import date
from unittest.mock import MagicMock, patch

import frappe
from frappe.tests import UnitTestCase

from consbiz.consbiz.report.construction_resource_histogram import construction_resource_histogram as report


class TestConstructionResourceHistogram(UnitTestCase):
	def test_execute_empty_filters_returns_columns_only(self):
		columns, data = report.execute({})
		self.assertEqual(len(columns), 7)
		self.assertEqual(data, [])

	def test_execute_weekly_aggregation_and_resource_filter(self):
		planned = {
			("Labour", "ช่างปูน", date(2026, 1, 5)): 4.0,
			("Labour", "ช่างปูน", date(2026, 1, 6)): 2.0,
			("Equipment", "รถเครน", date(2026, 1, 5)): 1.0,
		}
		actual = {
			("Labour", "ช่างปูน", date(2026, 1, 7)): 3.5,
			("Equipment", "รถเครน", date(2026, 1, 7)): 2.0,
		}
		cm_doc = MagicMock()
		with (
			patch.object(frappe, "get_doc", return_value=cm_doc),
			patch.object(frappe, "format", side_effect=lambda value, fieldtype=None: str(value)),
			patch.object(report, "planned_resources", return_value=planned),
			patch.object(report, "actual_resources", return_value=actual),
		):
			columns, data, message, chart = report.execute(
				{
					"construction_management": "CM-0001",
					"from_date": "2026-01-05",
					"to_date": "2026-01-11",
					"periodicity": "Weekly",
					"resource_type": "Labour",
				}
			)

		cm_doc.check_permission.assert_called_once_with("read")
		self.assertEqual(len(columns), 7)
		self.assertIsNone(message)
		self.assertEqual(len(data), 1)
		row = data[0]
		self.assertEqual(row.resource, "ช่างปูน")
		self.assertEqual(row.planned, 6.0)
		self.assertEqual(row.actual, 3.5)
		self.assertEqual(row.variance, -2.5)
		self.assertEqual(chart["type"], "bar")
		self.assertEqual(len(chart["data"]["datasets"]), 2)
		self.assertEqual(chart["data"]["datasets"][0]["values"], [6.0])
		self.assertEqual(chart["data"]["datasets"][1]["values"], [3.5])
