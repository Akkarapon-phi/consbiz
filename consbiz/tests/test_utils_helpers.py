# Copyright (c) 2026, Siricons and Contributors
# See license.txt

from unittest.mock import MagicMock, patch

import frappe
from frappe.tests import UnitTestCase

from consbiz import (
	site_docs,
	site_docs_activity,
	site_docs_after_submit,
	site_docs_insight,
	site_docs_search,
)
from consbiz.utils import parse_json_arg


class TestUtilsHelpers(UnitTestCase):
	def test_parse_json_arg(self):
		self.assertEqual(parse_json_arg('{"a": 1}', dict), {"a": 1})
		self.assertEqual(parse_json_arg("[1, 2]", list), [1, 2])
		self.assertEqual(parse_json_arg("", dict), {})
		self.assertEqual(parse_json_arg(None, list), [])
		self.assertEqual(parse_json_arg({"a": 2}, dict), {"a": 2})
		self.assertEqual(parse_json_arg([3], list), [3])

		out = parse_json_arg('{"k": "v"}', frappe._dict)
		self.assertIsInstance(out, frappe._dict)
		self.assertEqual(out.k, "v")

		out_existing = parse_json_arg({"k": "x"}, frappe._dict)
		self.assertIsInstance(out_existing, frappe._dict)
		self.assertEqual(out_existing.k, "x")

		out_empty = parse_json_arg(None, frappe._dict)
		self.assertIsInstance(out_empty, frappe._dict)
		self.assertEqual(out_empty, {})

	def test_add_doc_comment_validates_and_cleans_html(self):
		doc = MagicMock()
		doc.add_comment.return_value = frappe._dict(name="CMT-0001")

		with self.assertRaises(frappe.ValidationError):
			site_docs_activity.add_doc_comment(doc, "<p>   </p>")

		result = site_docs_activity.add_doc_comment(doc, "<p>ตรวจแล้ว</p><script>alert(1)</script>")
		self.assertEqual(result.name, "CMT-0001")
		doc.add_comment.assert_called_once()
		comment_type, content = doc.add_comment.call_args.args
		self.assertEqual(comment_type, "Comment")
		self.assertIn("ตรวจแล้ว", content)
		self.assertNotIn("<script", content.lower())

	def test_delete_doc_comment_checks_link_and_owner(self):
		doc = frappe._dict(doctype="Purchase Order", name="PO-0001")

		with patch("frappe.db.get_value", return_value=None):
			with self.assertRaises(frappe.ValidationError):
				site_docs_activity.delete_doc_comment(doc, "CMT-1")

		wrong_doc = frappe._dict(
			owner="me@example.com",
			reference_doctype="Purchase Order",
			reference_name="PO-OTHER",
			comment_type="Comment",
		)
		with (
			patch("frappe.db.get_value", return_value=wrong_doc),
			patch.object(frappe, "session", frappe._dict(user="me@example.com")),
		):
			with self.assertRaises(frappe.ValidationError):
				site_docs_activity.delete_doc_comment(doc, "CMT-1")

		other_owner = frappe._dict(
			owner="other@example.com",
			reference_doctype="Purchase Order",
			reference_name="PO-0001",
			comment_type="Comment",
		)
		with (
			patch("frappe.db.get_value", return_value=other_owner),
			patch.object(frappe, "session", frappe._dict(user="me@example.com")),
		):
			with self.assertRaises(frappe.PermissionError):
				site_docs_activity.delete_doc_comment(doc, "CMT-1")

		own = frappe._dict(
			owner="me@example.com",
			reference_doctype="Purchase Order",
			reference_name="PO-0001",
			comment_type="Comment",
		)
		with (
			patch("frappe.db.get_value", return_value=own),
			patch.object(frappe, "session", frappe._dict(user="me@example.com")),
			patch("frappe.delete_doc") as delete_doc,
		):
			site_docs_activity.delete_doc_comment(doc, "CMT-1")
			delete_doc.assert_called_once_with("Comment", "CMT-1", ignore_permissions=True)

	def test_site_docs_reexports_match_submodules(self):
		pairs = (
			("get_activity", site_docs_activity.get_activity),
			("add_comment", site_docs_activity.add_comment),
			("delete_comment", site_docs_activity.delete_comment),
			("remove_attachment", site_docs_activity.remove_attachment),
			("search_users", site_docs_activity.search_users),
			("get_item_insight", site_docs_insight.get_item_insight),
			("save_after_submit", site_docs_after_submit.save_after_submit),
			("search_items", site_docs_search.search_items),
			("import_items", site_docs_search.import_items),
			("search_parties", site_docs_search.search_parties),
			("pull_sources", site_docs_search.pull_sources),
			("pull_items", site_docs_search.pull_items),
			("search_warehouses", site_docs_search.search_warehouses),
			("search_cost_centers", site_docs_search.search_cost_centers),
			("search_signatures", site_docs_search.search_signatures),
			("party_note", site_docs_search.party_note),
		)
		for name, fn in pairs:
			with self.subTest(name=name):
				self.assertIs(getattr(site_docs, name), fn)

	def test_site_docs_search_party_note_and_coverage(self):
		self.assertEqual(
			site_docs_search.party_note("0105500000001", "00000"),
			"เลขภาษี 0105500000001 · สำนักงานใหญ่",
		)
		self.assertEqual(site_docs_search.party_note(None, "00012"), "สาขา 00012")
		self.assertIsNone(site_docs_search.party_note(None, None))
		self.assertEqual(site_docs_search.coverage("", "cement"), 0)
		self.assertEqual(site_docs_search.coverage("cement", "cement bag"), 1.0)
		self.assertGreaterEqual(site_docs_search.coverage("cemnt", "cement"), 0.6)
