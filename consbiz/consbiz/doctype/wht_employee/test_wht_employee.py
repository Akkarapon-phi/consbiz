# Copyright (c) 2026, Siricons and Contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase


# On IntegrationTestCase, the doctype test records and all
# link-field test record dependencies are recursively loaded
# Use these module variables to add/remove to/from that list
EXTRA_TEST_RECORD_DEPENDENCIES = []  # eg. ["User"]
IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "Employee", "Supplier"]


class IntegrationTestWHTEmployee(IntegrationTestCase):
	"""
	Integration tests for WHTEmployee.
	Use this class for testing interactions between multiple components.
	"""

	def test_meta_is_submittable(self):
		meta = frappe.get_meta("WHT Employee")
		self.assertEqual(meta.is_submittable, 1)
		self.assertEqual(meta.autoname, "WHTE-.ABBR..YYYY..MM.####")
		fieldnames = {df.fieldname for df in meta.fields}
		self.assertTrue(
			{
				"company",
				"employee",
				"income_tax_form",
				"tax_payer",
				"date",
				"withholding_tax_items",
				"voucher_type",
				"voucher_no",
			}.issubset(fieldnames)
		)
