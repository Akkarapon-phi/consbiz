# Copyright (c) 2026, Siricons and Contributors
# See license.txt

import frappe
from frappe.tests import UnitTestCase
from frappe.utils import add_days, getdate, nowdate

from consbiz import form_actions


class FakeDoc(frappe._dict):
	def set(self, key, value):
		self[key] = value


class TestFormActions(UnitTestCase):
	def test_duplicate_rejects_disallowed_doctype(self):
		with self.assertRaises(frappe.ValidationError):
			form_actions.duplicate("User", "Administrator")

	def test_keep_mandatory_copies_missing_scalar_only(self):
		meta = frappe._dict(
			fields=[
				frappe._dict(fieldname="subject", fieldtype="Data", reqd=1, no_copy=1),
				frappe._dict(fieldname="existing", fieldtype="Data", reqd=1, no_copy=1),
				frappe._dict(fieldname="optional", fieldtype="Data", reqd=0, no_copy=1),
				frappe._dict(fieldname="rows", fieldtype="Table", reqd=1, no_copy=1),
				frappe._dict(fieldname="tags", fieldtype="Table MultiSelect", reqd=1, no_copy=1),
			]
		)
		source = frappe._dict(
			subject="ใบนำส่ง",
			existing="old",
			optional="skip",
			rows=[{"item": 1}],
			tags=[{"tag": "a"}],
		)
		doc = FakeDoc(meta=meta, subject=None, existing="keep", optional=None, rows=[], tags=[])

		form_actions.keep_mandatory(doc, source)

		self.assertEqual(doc.subject, "ใบนำส่ง")
		self.assertEqual(doc.existing, "keep")
		self.assertIsNone(doc.optional)
		self.assertEqual(doc.rows, [])
		self.assertEqual(doc.tags, [])

	def test_reset_dates_moves_past_future_dates_to_today(self):
		today = getdate(nowdate())
		past = add_days(today, -5)
		future = add_days(today, 5)
		child = FakeDoc(required_by=past, delivery_date=future)
		meta = frappe._dict(
			fields=[
				frappe._dict(fieldname="posting_date", fieldtype="Date", default="Today"),
				frappe._dict(fieldname="other_date", fieldtype="Date", default=""),
			]
		)
		doc = FakeDoc(
			meta=meta,
			posting_date=past,
			other_date=past,
			schedule_date=past,
			valid_till=future,
			get_all_children=lambda: [child],
		)

		form_actions.reset_dates(doc)

		self.assertEqual(doc.posting_date, today)
		self.assertEqual(doc.other_date, past)
		self.assertEqual(doc.schedule_date, today)
		self.assertEqual(doc.valid_till, future)
		self.assertEqual(child.required_by, today)
		self.assertEqual(child.delivery_date, future)

	def test_reset_status_priority(self):
		cases = (
			(frappe._dict(fieldtype="Select", options="Open\nClosed", default="Open"), "Open"),
			(frappe._dict(fieldtype="Select", options="Open\nDraft\nClosed", default=""), "Draft"),
			(frappe._dict(fieldtype="Select", options="\nPending\nApproved", default=""), "Pending"),
			(frappe._dict(fieldtype="Select", options="", default=""), None),
		)
		for field, expected in cases:
			with self.subTest(field=field):
				doc = frappe._dict(meta=frappe._dict(get_field=lambda name, df=field: df if name == "status" else None))
				form_actions.reset_status(doc)
				self.assertEqual(doc.status, expected)

		no_status = frappe._dict(meta=frappe._dict(get_field=lambda name: None))
		form_actions.reset_status(no_status)
		self.assertNotIn("status", no_status)
