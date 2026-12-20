# Copyright (c) 2026, Siricons and Contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase

from consbiz import subcontract_terms
from consbiz.contract_terms import render_terms, unknown_variables

IGNORE_TEST_RECORD_DEPENDENCIES = ["Company"]

DOCTYPE = "Subcontract Agreement Template"


class IntegrationTestSubcontractAgreementTemplate(IntegrationTestCase):
	def test_unknown_variables_per_kind(self):
		html = "{{ contractor_name }} {{ employee_name }}"
		self.assertEqual(unknown_variables(html, "subcontract"), ["employee_name"])
		self.assertEqual(unknown_variables(html, "employment"), ["contractor_name"])

	def test_block_replaces_whole_paragraph(self):
		html = render_terms(
			"<p>{{ items_table }}</p><p>{{ contractor_name }}</p>",
			{"items_table": "<table class='ec-table'><tr><td>A</td></tr></table>", "contractor_name": "<b>S</b>"},
			"subcontract",
		)
		self.assertIn('<div class="ec-block"><table', html)
		self.assertNotIn("<p><div", html)
		self.assertIn("&lt;b&gt;S&lt;/b&gt;", html)

	def test_sample_context_renders_every_variable(self):
		ctx = subcontract_terms.sample_context()
		html = render_terms("".join(f"<p>{{{{ {k} }}}}</p>" for k in ctx), ctx, "subcontract")
		self.assertNotIn("{{", html)
		self.assertIn("ec-table", html)

	def test_items_table_total(self):
		html = subcontract_terms.items_table(
			[
				{"description": "งาน A", "qty": 2, "uom": "ชุด", "rate": 100},
				{"description": "งาน B", "qty": 1, "uom": "งาน", "rate": 50},
			]
		)
		self.assertIn("250.00", html)

	def test_stacked_meta(self):
		# หัวสัญญาจ้างเหมาช่วง: สัญญาเลขที่ + ทำที่ ชิดขวา แล้ววันที่กึ่งกลาง (ทำที่ว่าง = ใช้ค่าจาก context)
		from consbiz.contract_terms import kind_of, meta_html

		blank = '<span class="ec-blank"></span>'
		ctx = {"contract_no": "SC/001", "signed_at": "บริษัท ก จำกัด", "contract_date": "1 มกราคม 2570"}
		html = meta_html(kind_of("subcontract"), ctx, blank)
		self.assertIn("ec-meta-stack", html)
		self.assertIn("<b>ทำที่</b> บริษัท ก จำกัด", html)
		self.assertIn('class="ec-meta-date"', html)
		self.assertIn(blank, meta_html(kind_of("subcontract"), {}, blank))
		self.assertIn('class="ec-meta"', meta_html(kind_of("employment"), ctx, blank))
		self.assertEqual(subcontract_terms.context_of(frappe._dict(signed_at="ไซต์งาน"))["signed_at"], "ไซต์งาน")

	def test_condition_section_prints_none(self):
		# ส่วนเงื่อนไข: ไม่มีเงินล่วงหน้า = ทั้งส่วนเป็น "-ไม่มี-" มี = เนื้อหาเดิม ตัวคั่นไม่พิมพ์
		html = "<h3>ข้อ 4</h3><p>{{ if_advance }}</p><p>ร้อยละ {{ advance_percent }}</p><p>{{ end_if }}</p><p>ท้าย</p>"
		none = render_terms(html, {"advance_percent": ""}, "subcontract")
		self.assertIn("-ไม่มี-", none)
		self.assertNotIn("ร้อยละ", none)
		self.assertIn("ท้าย", none)
		some = render_terms(html, {"advance_percent": "10"}, "subcontract")
		self.assertIn("ร้อยละ", some)
		self.assertNotIn("-ไม่มี-", some)
		self.assertNotIn("จบส่วน", some)
		self.assertNotIn("{{", some)

	def test_condition_markers_must_pair(self):
		from consbiz.contract_terms import condition_errors

		self.assertIsNone(condition_errors("<p>{{ if_advance }}</p><p>x</p><p>{{ end_if }}</p>", "subcontract"))
		self.assertTrue(condition_errors("<p>{{ if_advance }}</p><p>x</p>", "subcontract"))
		self.assertTrue(condition_errors("<p>{{ end_if }}</p>", "subcontract"))
		self.assertTrue(condition_errors("<p>{{ if_advance }}</p><p>{{ if_retention }}</p>", "subcontract"))
		doc = frappe.get_doc({"doctype": DOCTYPE, "title": "_SC_cond", "terms": "<p>{{ if_advance }}</p><p>x</p>"})
		self.assertRaises(frappe.ValidationError, doc.insert)

	def test_standard_terms_v2_valid(self):
		from consbiz.contract_terms import condition_errors
		from consbiz.patches.update_subcontract_agreement_template_v2 import TERMS

		self.assertEqual(unknown_variables(TERMS, "subcontract"), [])
		self.assertIsNone(condition_errors(TERMS, "subcontract"))
		ctx = subcontract_terms.sample_context()
		ctx.update(advance_percent="", retention_percent="")
		html = render_terms(TERMS, ctx, "subcontract")
		self.assertEqual(html.count("-ไม่มี-"), 2)
		self.assertNotIn("{{", html)

	def test_rejects_unknown_variable(self):
		doc = frappe.get_doc({"doctype": DOCTYPE, "title": "_SC_bad", "terms": "<p>{{ nope }}</p>"})
		self.assertRaises(frappe.ValidationError, doc.insert)

	def test_single_default_per_company(self):
		a = frappe.get_doc({"doctype": DOCTYPE, "title": "_SC1", "terms": "<p>x</p>", "is_default": 1}).insert()
		b = frappe.get_doc({"doctype": DOCTYPE, "title": "_SC2", "terms": "<p>y</p>", "is_default": 1}).insert()
		self.assertEqual(frappe.db.get_value(DOCTYPE, a.name, "is_default"), 0)
		self.assertEqual(b.is_default, 1)

	def test_letterhead_options(self):
		from consbiz.contract_terms import layout_of

		layout = layout_of({"head_align": "x", "head_email": "0"})
		self.assertEqual(layout["head_align"], "left")
		self.assertEqual(layout["head_email"], 0)
		self.assertEqual(layout["head_logo"], 1)
		self.assertEqual(layout_of({"head_align": "center"})["head_align"], "center")

	def test_letterhead_overrides(self):
		from consbiz.contract_terms import layout_css, layout_of

		layout = layout_of(
			{"head_logo_file": "/private/files/secret.png", "head_name": "  A  <b> ", "head_lines": "x\n\n  y  z ", "text_align": "justify"}
		)
		# โลโก้ที่แก้เองรับเฉพาะไฟล์สาธารณะ
		self.assertEqual(layout["head_logo_file"], "")
		self.assertEqual(layout["head_name"], "A <b>")
		self.assertEqual(layout["head_lines"], "x\ny z")
		self.assertIn("text-align: justify", layout_css(layout, inline=False))
