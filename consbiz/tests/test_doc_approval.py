# Copyright (c) 2026, Siricons and Contributors
# See license.txt

import json
from unittest.mock import patch

import frappe
from frappe.tests import UnitTestCase

from consbiz import doc_approval


def make_meta(fields):
	field_set = set(fields)
	return frappe._dict(has_field=lambda name: name in field_set)


def make_doc(
	doctype,
	fields=("custom_approval_status", "custom_approve_by", "custom_approver"),
	docstatus=0,
	**values,
):
	return frappe._dict(doctype=doctype, docstatus=docstatus, meta=make_meta(fields), **values)


class TestDocApproval(UnitTestCase):
	def test_submit_trusts_the_settings_page(self):
		def run(**checks):
			doc = make_doc("Purchase Order", flags=frappe._dict(), custom_approval_status="Pending")
			doc.check_permission = lambda ptype: None
			doc.submit = lambda: None
			with patch.object(doc_approval, "can_approve", return_value=checks["approver"]):
				doc_approval.submit(doc)
			return bool(doc.flags.ignore_permissions)

		self.assertTrue(run(approver=True))
		self.assertFalse(run(approver=False))

	def test_key_of(self):
		self.assertEqual(doc_approval.key_of("Purchase Order"), "consbiz_approval::Purchase Order")
		self.assertEqual(doc_approval.key_of("Material Request"), "consbiz_approval::Material Request")

	def test_settings_of_defaults_malformed_and_merge(self):
		with patch("frappe.db.get_default", return_value=None):
			out = doc_approval.settings_of("Purchase Order")
		self.assertEqual(out["roles"], doc_approval.DEFAULTS["Purchase Order"]["roles"])
		self.assertEqual(out["proxy_roles"], doc_approval.DEFAULTS["Purchase Order"]["proxy_roles"])
		self.assertFalse(out["custom"])

		with patch("frappe.db.get_default", return_value="{bad-json"):
			out = doc_approval.settings_of("Purchase Order")
		self.assertEqual(out["roles"], doc_approval.DEFAULTS["Purchase Order"]["roles"])
		self.assertFalse(out["custom"])

		saved = json.dumps({"roles": ["Custom Approver"], "proxy_roles": "not-a-list"})
		with patch("frappe.db.get_default", return_value=saved):
			out = doc_approval.settings_of("Purchase Order")
		self.assertEqual(out["roles"], ["Custom Approver"])
		self.assertEqual(out["proxy_roles"], doc_approval.DEFAULTS["Purchase Order"]["proxy_roles"])
		self.assertTrue(out["custom"])

	def test_flow_of(self):
		self.assertEqual(doc_approval.flow_of(make_doc("Purchase Order"))["mode"], "sign")
		self.assertEqual(doc_approval.flow_of(make_doc("Purchase Invoice"))["mode"], "sign")
		self.assertEqual(
			doc_approval.flow_of(make_doc("Material Request", material_request_type="Purchase"))["mode"],
			"approve",
		)
		self.assertEqual(
			doc_approval.flow_of(make_doc("Material Request", material_request_type="Customer Provided"))[
				"mode"
			],
			"approve",
		)
		self.assertIsNone(
			doc_approval.flow_of(make_doc("Material Request", material_request_type="Material Transfer"))
		)
		self.assertIsNone(doc_approval.flow_of(make_doc("Sales Order")))
		self.assertIsNone(doc_approval.flow_of(make_doc("Purchase Order", fields=())))

	def test_can_approve(self):
		doc = make_doc("Purchase Order", custom_approver="approver@example.com")
		with (
			patch("frappe.db.get_default", return_value=None),
			patch("frappe.get_roles", return_value=["Purchase Manager"]),
		):
			self.assertTrue(doc_approval.can_approve(doc, "approver@example.com"))
			self.assertFalse(doc_approval.can_approve(doc, "other@example.com"))

		with (
			patch("frappe.db.get_default", return_value=None),
			patch("frappe.get_roles", return_value=["Purchase User"]),
		):
			self.assertFalse(doc_approval.can_approve(doc, "approver@example.com"))

		unnamed = make_doc("Purchase Order")
		with (
			patch("frappe.db.get_default", return_value=None),
			patch("frappe.get_roles", return_value=["Projects Manager"]),
		):
			self.assertTrue(doc_approval.can_approve(unnamed, "someone@example.com"))

	def test_can_record(self):
		mr = make_doc("Material Request", material_request_type="Purchase")
		po_submitted = make_doc("Purchase Order", docstatus=1, custom_approver="approver@example.com")
		po_draft = make_doc("Purchase Order", custom_approver="approver@example.com")

		with (
			patch("frappe.db.get_default", return_value=None),
			patch.object(frappe, "session", frappe._dict(user="proxy@example.com")),
			patch("frappe.get_roles", return_value=["Purchase User"]),
		):
			self.assertFalse(doc_approval.can_record(mr))
			self.assertFalse(doc_approval.can_record(po_submitted))
			self.assertTrue(doc_approval.can_record(po_draft))

		with (
			patch("frappe.db.get_default", return_value=None),
			patch.object(frappe, "session", frappe._dict(user="approver@example.com")),
			patch("frappe.get_roles", return_value=["Purchase Manager"]),
		):
			self.assertFalse(doc_approval.can_record(po_draft))

		with (
			patch("frappe.db.get_default", return_value=None),
			patch.object(frappe, "session", frappe._dict(user="viewer@example.com")),
			patch("frappe.get_roles", return_value=["Employee"]),
		):
			self.assertFalse(doc_approval.can_record(po_draft))
