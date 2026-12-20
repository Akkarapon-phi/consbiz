# Copyright (c) 2026, Siricons and Contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import nowdate

from consbiz import saraban

EXTRA_TEST_RECORD_DEPENDENCIES = []
IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "Project", "User"]


def make_letter(**values):
	company = frappe.db.get_value("Company", {}, "name")
	doc = frappe.get_doc(
		{
			"doctype": "Letter In",
			"naming_series": "LI-.YY.-.####",
			"document_no": f"TEST-{frappe.generate_hash(length=8)}",
			"title": "หนังสือทดสอบ",
			"document_date": nowdate(),
			"company": company,
			"receiver": "Administrator",
			"receive_date": nowdate(),
			"status": saraban.LI_WAIT,
			**values,
		}
	).insert()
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


class IntegrationTestLetterIn(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		if not frappe.db.exists("Company", {}):
			self.skipTest("ต้องมีบริษัทอย่างน้อยหนึ่งบริษัท")

	def test_complete_deletes_attachments(self):
		doc = make_letter()
		attach(doc)
		attach(doc, "second.txt")
		view = saraban.get_view("letters-in", doc.name)
		self.assertEqual(len(view["files"]), 2)
		self.assertTrue(view["can_attach"])
		self.assertTrue(view["can_complete"])

		view = saraban.complete("letters-in", doc.name)
		self.assertEqual(view["doc"]["status"], saraban.LI_DONE)
		self.assertEqual(str(view["doc"]["complete_date"]), nowdate())
		self.assertEqual(view["files"], [])
		self.assertFalse(view["can_attach"])
		self.assertFalse(view["can_complete"])
		self.assertFalse(view["can_propose"])
		self.assertIsNone(saraban.due_left("letters-in", view["doc"]))
		self.assertEqual(saraban.status_of("letters-in", view["doc"])[1], "green")

	def test_cannot_complete_while_waiting_for_approval(self):
		doc = make_letter(status=saraban.LI_PROPOSE, approver="Administrator")
		self.assertFalse(saraban.get_view("letters-in", doc.name)["can_complete"])
		self.assertRaises(frappe.PermissionError, saraban.complete, "letters-in", doc.name)

	def test_remove_file_only_from_own_letter(self):
		doc = make_letter()
		other = make_letter(document_no="TEST-002")
		file = attach(other)
		self.assertRaises(frappe.ValidationError, saraban.remove_file, "letters-in", doc.name, file.name)
		view = saraban.remove_file("letters-in", other.name, file.name)
		self.assertEqual(view["files"], [])

	def test_approval_steps_in_history(self):
		def text(*changed):
			return saraban.approval_text({"changed": [list(c) for c in changed]})

		self.assertEqual(
			text(("status", saraban.LI_WAIT, saraban.LI_PROPOSE), ("approver_name", None, "สมชาย")),
			"เสนออนุมัติให้ สมชาย",
		)
		self.assertEqual(
			text(("status", saraban.LI_PROPOSE, saraban.LI_REJECTED), ("approve_remark", "", "ขาดเอกสาร")),
			"ไม่อนุมัติ: ขาดเอกสาร",
		)
		self.assertEqual(text(("status", saraban.LI_PROPOSE, saraban.LI_APPROVED)), "อนุมัติ")
		self.assertEqual(text(("status", saraban.LI_PROPOSE, saraban.LI_WAIT)), "ดึงเรื่องกลับจากผู้อนุมัติ")
		self.assertEqual(
			text(("approver", "a@x", "b@x"), ("approver_name", "A", "บี")), "เปลี่ยนผู้อนุมัติเป็น บี"
		)
		self.assertIsNone(text(("due_date", None, nowdate())))

	def test_pending_approval_shown_as_assignment(self):
		doc = make_letter(status=saraban.LI_PROPOSE, approver="Administrator")
		activity = saraban.get_activity("letters-in", doc.name)
		self.assertEqual(activity["approval"]["user"], "Administrator")
		self.assertTrue(activity["approval"]["mine"])
		# ขั้นเสนออนุมัติไม่ปนกับงานมอบหมายที่ต้องติ๊กรับทราบ
		self.assertFalse(any(a["note"].startswith(saraban.APPROVAL_TODO) for a in activity["assignments"]))

	def test_document_no_must_be_unique_per_company(self):
		doc = make_letter(document_no="DUP-001")
		self.assertRaises(frappe.ValidationError, make_letter, document_no=" dup-001 ")
		check = saraban.check_document_no("DUP-001", doc.company)
		self.assertEqual(check["duplicate"]["name"], doc.name)
		self.assertEqual(check["suggest"], "DUP-001-2")
		# เปลี่ยนเลขให้ต่างกันแล้วใช้ได้ และแก้เอกสารเดิมของตัวเองไม่ถือว่าซ้ำ
		make_letter(document_no=check["suggest"])
		self.assertIsNone(saraban.check_document_no("DUP-001", doc.company, doc.name)["duplicate"])
		self.assertIsNone(saraban.check_document_no("DUP-009", doc.company)["duplicate"])

	def test_cancelled_letter_frees_its_number(self):
		doc = make_letter(document_no="DUP-CANCEL")
		doc.cancel()
		make_letter(document_no="DUP-CANCEL")
