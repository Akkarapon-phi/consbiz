# Copyright (c) 2026, Siricons and Contributors
# See license.txt

from unittest.mock import patch

import frappe
from frappe.tests import UnitTestCase

from consbiz import purchase_order_print as po_print


class TestPurchaseOrderPrintHelpers(UnitTestCase):
	def test_e(self):
		self.assertEqual(po_print.e('<b>"A" & B</b>'), "&lt;b&gt;&quot;A&quot; &amp; B&lt;/b&gt;")
		self.assertEqual(po_print.e(None), "")
		self.assertEqual(po_print.e(""), "")

	def test_be_date(self):
		self.assertEqual(po_print.be_date("2026-01-05"), "05/01/2569")
		self.assertEqual(po_print.be_date(None), "-")
		self.assertEqual(po_print.be_date(""), "-")

	def test_branch_of(self):
		self.assertEqual(po_print.branch_of("00000"), "สำนักงานใหญ่")
		self.assertEqual(po_print.branch_of("00001"), "00001")
		self.assertEqual(po_print.branch_of(""), "-")
		self.assertEqual(po_print.branch_of(None), "-")

	def test_qty(self):
		self.assertEqual(po_print.qty(5), "5")
		self.assertEqual(po_print.qty(5.0), "5")
		self.assertEqual(po_print.qty(5.25), "5.25")
		self.assertEqual(po_print.qty(1000), "1,000")

	def test_copies_of(self):
		self.assertEqual(po_print.copies_of(""), ["ต้นฉบับ"])
		self.assertEqual(po_print.copies_of("copy,original,copy"), ["สำเนา", "ต้นฉบับ"])
		self.assertEqual(po_print.copies_of("invalid,unknown"), ["ต้นฉบับ"])
		with patch.object(frappe, "form_dict", frappe._dict(copies="copy")):
			self.assertEqual(po_print.copies_of(), ["สำเนา"])

	def test_qr_svg(self):
		self.assertEqual(po_print.qr_svg(""), "")
		self.assertEqual(po_print.qr_svg(None), "")
		svg = po_print.qr_svg("https://maps.example.com/?q=13.7,100.5", size_mm=20)
		self.assertIn("<svg", svg)
		self.assertIn("viewBox=", svg)
		self.assertIn("width:20mm;height:20mm", svg)
