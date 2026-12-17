import frappe
from frappe.tests import IntegrationTestCase

from consbiz.warehouse_delivery import get_doc_delivery, get_warehouse_delivery


class TestWarehouseDelivery(IntegrationTestCase):
	def test_without_override_uses_warehouse(self):
		delivery = get_warehouse_delivery(None)
		self.assertFalse(delivery.override)
		self.assertEqual(delivery.place, [])

	def test_override_replaces_name_place_and_phone(self):
		delivery = get_warehouse_delivery(None, override="  โครงการ A \n\n 99 ถนน B \nโทร 081-000-0000 ")
		self.assertTrue(delivery.override)
		self.assertEqual(delivery.warehouse_name, "โครงการ A")
		self.assertEqual(delivery.place, ["99 ถนน B", "โทร 081-000-0000"])
		self.assertEqual(delivery.phone, "")

	def test_blank_override_falls_back_to_warehouse(self):
		self.assertFalse(get_warehouse_delivery(None, override=" \n ").override)

	def test_get_doc_delivery_reads_custom_field(self):
		doc = frappe._dict(set_warehouse=None, custom_delivery_override="สถานที่ X\nที่อยู่ Y")
		delivery = get_doc_delivery(doc)
		self.assertEqual(delivery.warehouse_name, "สถานที่ X")
		self.assertEqual(delivery.place, ["ที่อยู่ Y"])
