# Copyright (c) 2026, Siricons and Contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase


# On IntegrationTestCase, the doctype test records and all
# link-field test record dependencies are recursively loaded
# Use these module variables to add/remove to/from that list
EXTRA_TEST_RECORD_DEPENDENCIES = []  # eg. ["User"]
IGNORE_TEST_RECORD_DEPENDENCIES = ["Project"]


class IntegrationTestLocationDelivery(IntegrationTestCase):
	"""
	Integration tests for LocationDelivery.
	Use this class for testing interactions between multiple components.
	"""

	def test_meta_and_fields(self):
		meta = frappe.get_meta("Location Delivery")
		self.assertEqual(meta.autoname, "field:location")
		self.assertEqual(meta.title_field, "location")
		fieldnames = {df.fieldname for df in meta.fields}
		self.assertTrue(
			{"location", "description", "map", "receiver", "mobile", "project"}.issubset(fieldnames)
		)
