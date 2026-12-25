# Copyright (c) 2026, Siricons and Contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import nowdate

from consbiz import saraban

EXTRA_TEST_RECORD_DEPENDENCIES = []
IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "Project", "User"]


def make_letter(submit=True, **values):
	doc = frappe.get_doc(
		{
			"doctype": "Letter Out",
			"title": "หนังสือออกทดสอบ",
			"document_date": nowdate(),
			"company": frappe.db.get_value("Company", {}, "name"),
			"sender": "Administrator",
			"sent_date": nowdate(),
			"due_date": nowdate(),
			"document_status": "ดำเนินการ",
			**values,
		}
	).insert()
	if submit:
		doc.submit()
	return doc


def attach(doc, name="check.txt"):
	return frappe.get_doc(
		{
			"doctype": "File",
			"file_name": name,
			"content": b"test",
			"is_private": 1,
			"attached_to_doctype": doc.doctype,
			"attached_to_name": doc.name,
		}
	).insert()


class IntegrationTestLetterOut(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		if not frappe.db.exists("Company", {}):
			self.skipTest("ต้องมีบริษัทอย่างน้อยหนึ่งบริษัท")

	def test_copy_of_finished_letter_starts_over(self):
		from consbiz import form_actions

		doc = make_letter(document_status="อนุมัติ")
		saraban.complete("letters-out", doc.name)
		copy = frappe.get_doc("Letter Out", form_actions.duplicate("Letter Out", doc.name)["name"])
		self.assertEqual((copy.docstatus, copy.document_status, copy.complete_date), (0, "ดำเนินการ", None))

	def test_complete_deletes_attachments(self):
		doc = make_letter(document_status="อนุมัติ")
		attach(doc)
		view = saraban.get_view("letters-out", doc.name)
		self.assertEqual(len(view["files"]), 1)
		self.assertTrue(view["can_attach"])
		self.assertTrue(view["can_complete"])

		view = saraban.complete("letters-out", doc.name)
		self.assertEqual(view["doc"]["document_status"], saraban.DONE)
		self.assertEqual(str(view["doc"]["complete_date"]), nowdate())
		self.assertEqual(view["files"], [])
		self.assertFalse(view["can_attach"])
		self.assertFalse(view["can_complete"])
		self.assertFalse(view["can_update"])
		self.assertIsNone(saraban.due_left("letters-out", view["doc"]))
		self.assertEqual(saraban.status_of("letters-out", view["doc"]), ("เสร็จสิ้น", "green"))

	def test_done_from_desk_also_deletes_attachments(self):
		doc = make_letter()
		attach(doc)
		doc.document_status = saraban.DONE
		doc.save()
		self.assertEqual(saraban.files_of(doc), [])
		self.assertEqual(str(frappe.db.get_value("Letter Out", doc.name, "complete_date")), nowdate())

	def test_status_sheet_cannot_skip_complete(self):
		doc = make_letter()
		self.assertRaises(
			frappe.ValidationError,
			saraban.update_submitted,
			"letters-out",
			doc.name,
			{"document_status": saraban.DONE},
		)

	def test_draft_cannot_be_done(self):
		self.assertRaises(frappe.ValidationError, make_letter, submit=False, document_status=saraban.DONE)

	def test_done_line_in_history(self):
		self.assertEqual(
			saraban.done_text({"changed": [["document_status", "อนุมัติ", saraban.DONE]]}),
			"ดำเนินการเสร็จสิ้น (ลบไฟล์แนบแล้ว)",
		)
		self.assertIsNone(saraban.done_text({"changed": [["document_status", "ดำเนินการ", "พิจารณา"]]}))
