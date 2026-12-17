# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

from frappe.tests import IntegrationTestCase


class TestLabourRole(IntegrationTestCase):
	def test_name_is_trimmed(self):
		import frappe

		doc = frappe.get_doc({"doctype": "Labour Role", "role_name": "  ทดสอบ-labour_role  "}).insert()
		self.assertEqual(doc.name, "ทดสอบ-labour_role")

	def test_report_resources_create_masters(self):
		import frappe

		from consbiz.consbiz.doctype.daily_report.daily_report import default_resource_names, ensure_resource_masters

		doc = frappe.new_doc("Daily Report")
		doc.append("labour", {"role": " ช่างทดสอบ-ใหม่ ", "qty": 2})
		doc.append("equipment", {"equipment": "เครื่องทดสอบ-ใหม่", "qty": 1})
		ensure_resource_masters(doc)
		self.assertTrue(frappe.db.exists("Labour Role", "ช่างทดสอบ-ใหม่"))
		self.assertTrue(frappe.db.exists("Equipment Type", "เครื่องทดสอบ-ใหม่"))
		self.assertEqual(doc.labour[0].role, "ช่างทดสอบ-ใหม่")
		# ไม่ติ๊กแสดงในรายงานใหม่ จึงไม่ขึ้นในรายการตั้งต้น
		self.assertNotIn("ช่างทดสอบ-ใหม่", default_resource_names("Labour Role", "role_name", ()))
