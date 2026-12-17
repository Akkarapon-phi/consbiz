# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

from frappe.tests import IntegrationTestCase


class TestEquipmentType(IntegrationTestCase):
	def test_name_is_trimmed(self):
		import frappe

		doc = frappe.get_doc({"doctype": "Equipment Type", "equipment_name": "  ทดสอบ-equipment_type  "}).insert()
		self.assertEqual(doc.name, "ทดสอบ-equipment_type")
