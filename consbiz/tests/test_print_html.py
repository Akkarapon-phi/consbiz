# Copyright (c) 2026, Siricons and Contributors
# See license.txt

import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import frappe

from consbiz import self_service, site_docs


class TestPrintHtml(unittest.TestCase):
	def test_print_html_of_copies_format(self):
		with patch("consbiz.site_app.print_options", return_value=("Purchase Order TH 4", "chrome")):
			out = site_docs.print_html_of("Purchase Order")
		self.assertEqual(
			out,
			{
				"format": "Purchase Order TH 4",
				"copies": 1,
				"fast_pdf": 0,
				"landscape": 0,
				"no_letterhead": 1,
			},
		)

	def test_print_html_of_html_formats_and_landscape(self):
		for fmt in ("Daily Report Modern 3", "Subcontract Agreement TH", "Employment Contract TH"):
			with self.subTest(fmt=fmt):
				out = site_docs.print_html_of("Doc", print_format=fmt)
				self.assertEqual(
					out,
					{
						"format": fmt,
						"copies": 0,
						"fast_pdf": 1,
						"landscape": 0,
						"no_letterhead": 1,
					},
				)

		out_land = site_docs.print_html_of("Labour Timesheet", print_format="Labour Timesheet")
		self.assertEqual(
			out_land,
			{
				"format": "Labour Timesheet",
				"copies": 0,
				"fast_pdf": 1,
				"landscape": 1,
				"no_letterhead": 1,
			},
		)

	def test_print_html_of_print_designer_and_none_fallback(self):
		with patch("consbiz.site_app.print_options", return_value=("Quotation", "wkhtmltopdf")):
			out = site_docs.print_html_of("Quotation")
		self.assertEqual(
			out,
			{
				"format": "Quotation",
				"copies": 0,
				"fast_pdf": 0,
				"landscape": 0,
				"no_letterhead": 0,
			},
		)

		with patch("consbiz.site_app.print_options", return_value=(None, "chrome")):
			out_none = site_docs.print_html_of("Payment Entry")
		self.assertEqual(
			out_none,
			{
				"format": "Standard",
				"copies": 0,
				"fast_pdf": 0,
				"landscape": 0,
				"no_letterhead": 0,
			},
		)

	def test_html_format_pdf_rejects_non_html_format(self):
		fake_flags = frappe._dict(mute_messages=True)
		fake_local = SimpleNamespace(message_log=[])
		with (
			patch("consbiz.site_app.print_options", return_value=("Quotation", "chrome")),
			patch.object(site_docs, "_", side_effect=lambda s: s),
			patch.object(frappe, "flags", fake_flags),
			patch.object(frappe, "local", fake_local),
			self.assertRaises(frappe.ValidationError),
		):
			site_docs.html_format_pdf("Quotation", "QTN-0001")

	def test_html_format_pdf_rejects_mismatched_doctype_format(self):
		fake_db = MagicMock()
		fake_db.exists.return_value = None
		fake_flags = frappe._dict(mute_messages=True)
		fake_local = SimpleNamespace(message_log=[])
		with (
			patch.object(frappe, "db", fake_db),
			patch.object(site_docs, "_", side_effect=lambda s: s),
			patch.object(frappe, "flags", fake_flags),
			patch.object(frappe, "local", fake_local),
			patch("frappe.has_permission") as perm,
			self.assertRaises(frappe.ValidationError),
		):
			site_docs.html_format_pdf("Daily Report", "DR-0001", print_format="Subcontract Agreement TH")
		fake_db.exists.assert_called_once_with(
			"Print Format",
			{"name": "Subcontract Agreement TH", "doc_type": "Daily Report", "disabled": 0},
		)
		perm.assert_not_called()

	def test_html_format_pdf_enforces_permission_and_uses_dimensions(self):
		fake_db = MagicMock()
		fake_db.exists.return_value = "Subcontract Agreement TH"
		fake_local = SimpleNamespace(response=frappe._dict())
		with (
			patch.object(frappe, "db", fake_db),
			patch.object(frappe, "local", fake_local),
			patch("frappe.has_permission", side_effect=frappe.PermissionError("denied")),
			self.assertRaises(frappe.PermissionError),
		):
			site_docs.html_format_pdf(
				"Subcontract Agreement", "SCA-0001", print_format="Subcontract Agreement TH"
			)

		fake_local = SimpleNamespace(response=frappe._dict())
		with (
			patch.object(frappe, "db", fake_db),
			patch.object(frappe, "local", fake_local),
			patch("frappe.has_permission", return_value=True) as perm,
			patch("consbiz.print_settings.standalone_html", return_value="<html>ok</html>") as st_html,
			patch(
				"consbiz.consbiz.doctype.construction_management.print_pdf.render_pdf",
				return_value=b"%PDF-1.4",
			) as render_pdf,
		):
			site_docs.html_format_pdf(
				"Subcontract Agreement", "SCA-0001", print_format="Subcontract Agreement TH"
			)
		perm.assert_called_once_with("Subcontract Agreement", "read", "SCA-0001", throw=True)
		st_html.assert_called_once_with("Subcontract Agreement", "SCA-0001", "Subcontract Agreement TH")
		render_pdf.assert_called_once_with("<html>ok</html>", 210, 297, 0)
		self.assertEqual(fake_local.response.filename, "SCA-0001.pdf")
		self.assertEqual(fake_local.response.filecontent, b"%PDF-1.4")
		self.assertEqual(fake_local.response.type, "pdf")

		fake_local = SimpleNamespace(response=frappe._dict())
		with (
			patch.object(frappe, "db", fake_db),
			patch.object(frappe, "local", fake_local),
			patch("frappe.has_permission", return_value=True),
			patch("consbiz.print_settings.standalone_html", return_value="<html>land</html>"),
			patch(
				"consbiz.consbiz.doctype.construction_management.print_pdf.render_pdf",
				return_value=b"%PDF-land",
			) as render_pdf,
		):
			site_docs.html_format_pdf("Labour Timesheet", "LT-0001", print_format="Labour Timesheet")
		render_pdf.assert_called_once_with("<html>land</html>", 297, 210, 0)

	def test_slip_html_checks_owner_returns_html_and_resets_flag(self):
		fake_doc = frappe._dict(name="SS-0001")
		fake_flags = frappe._dict(ignore_print_permissions=False)
		with (
			patch.object(self_service, "my_slip", return_value=fake_doc) as my_slip,
			patch.object(self_service, "slip_print_format", return_value="Salary Slip TH"),
			patch.object(frappe, "flags", fake_flags),
			patch("frappe.get_print", return_value="<html>slip</html>") as get_print,
		):
			res = self_service.slip_html("SS-0001")
		my_slip.assert_called_once_with("SS-0001")
		get_print.assert_called_once_with(
			"Salary Slip", "SS-0001", print_format="Salary Slip TH", doc=fake_doc, as_pdf=False, no_letterhead=0
		)
		self.assertEqual(res.mimetype, "text/html")
		self.assertEqual(res.get_data(as_text=True), "<html>slip</html>")
		self.assertEqual(res.headers["Cache-Control"], "private, no-store")
		self.assertFalse(fake_flags.ignore_print_permissions)

		with (
			patch.object(self_service, "my_slip", return_value=fake_doc),
			patch.object(self_service, "slip_print_format", return_value="Salary Slip TH"),
			patch.object(frappe, "flags", fake_flags),
			patch("frappe.get_print", side_effect=RuntimeError("boom")),
			self.assertRaises(RuntimeError),
		):
			self_service.slip_html("SS-0001")
		self.assertFalse(fake_flags.ignore_print_permissions)

		with (
			patch.object(self_service, "my_slip", side_effect=frappe.PermissionError("not yours")),
			patch("frappe.get_print") as get_print,
			self.assertRaises(frappe.PermissionError),
		):
			self_service.slip_html("SS-9999")
		get_print.assert_not_called()


if __name__ == "__main__":
	unittest.main()
