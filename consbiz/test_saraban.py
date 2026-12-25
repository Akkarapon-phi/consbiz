# Copyright (c) 2026, Siricons and Contributors
# See license.txt

# หมวดสารบรรณในแอปออฟฟิศ (saraban.py): หนังสือเข้า (เสนออนุมัติ), หนังสือออก, ใบนำส่ง, ใบปะหน้า

import json

import frappe
from frappe.tests import IntegrationTestCase

from consbiz import saraban
from consbiz.consbiz.doctype.retention_receivable.test_retention_receivable import (
	COMPANY,
	setup_retention_masters,
)

APPROVER = "test_saraban_approver@example.com"


def make_approver():
	if not frappe.db.exists("User", APPROVER):
		frappe.get_doc(
			{"doctype": "User", "email": APPROVER, "first_name": "Saraban Approver", "send_welcome_email": 0}
		).insert(ignore_permissions=True)
	user = frappe.get_doc("User", APPROVER)
	user.add_roles("Approver")
	return APPROVER


class IntegrationTestSaraban(IntegrationTestCase):
	def setUp(self):
		setup_retention_masters()

	def save(self, kind, data, submit=0):
		return saraban.save_doc(kind, json.dumps(data, default=str), submit=submit)

	def letter_in(self):
		return self.save(
			"letters-in",
			{
				"document_no": f"T-{frappe.generate_hash(length=8)}",
				"title": "ทดสอบหนังสือเข้า",
				"document_date": "2026-11-14",
				"company": COMPANY,
				"receiver": "Administrator",
				"receive_date": "2026-11-14",
			},
			submit=1,
		)["name"]

	def test_unknown_kind(self):
		self.assertRaises(frappe.PermissionError, saraban.get_view, "user", "Administrator")

	def test_form_defaults(self):
		doc = saraban.get_form("letters-in", company=COMPANY)["doc"]
		self.assertEqual(doc["receiver"], "Administrator")
		self.assertEqual(doc["status"], saraban.LI_WAIT)
		self.assertEqual(saraban.get_form("letters-out", company=COMPANY)["doc"]["sender"], "Administrator")

	def test_letter_in_approval(self):
		approver = make_approver()
		name = self.letter_in()

		view = saraban.propose(name, approver)
		self.assertEqual(view["doc"]["status"], saraban.LI_PROPOSE)
		self.assertTrue(view["can_withdraw"])
		self.assertTrue(
			frappe.db.exists("ToDo", {"reference_name": name, "allocated_to": approver, "status": "Open"})
		)

		view = saraban.withdraw(name)
		self.assertEqual(view["doc"]["status"], saraban.LI_WAIT)
		self.assertFalse(view["doc"]["approver"])

		saraban.propose(name, approver)
		# ผู้อื่นพิจารณาไม่ได้
		self.assertRaises(frappe.PermissionError, saraban.decide, name, 1)
		frappe.set_user(approver)
		try:
			# เห็นในหน้าอนุมัติรวม พร้อมรายละเอียด
			from consbiz import approval_detail, approvals

			self.assertIn(name, [r.name for r in approvals.get_inbox()["letter"]])
			self.assertTrue(approval_detail.get_detail("letter", name)["facts"])
			# ไม่อนุมัติต้องมีเหตุผล
			self.assertRaises(frappe.ValidationError, saraban.decide, name, 0, None, "")
			view = saraban.decide(name, 0, "2026-11-14", "ข้อมูลไม่ครบ")
			self.assertEqual(view["doc"]["status"], saraban.LI_REJECTED)
			self.assertNotIn(name, [r.name for r in approvals.letter_rows()])
		finally:
			frappe.set_user("Administrator")

		# เสนอใหม่ล้างผลเดิม
		view = saraban.propose(name, approver)
		self.assertFalse(view["doc"]["approve_remark"])
		frappe.set_user(approver)
		try:
			view = saraban.decide(name, 1, "2026-11-14")
		finally:
			frappe.set_user("Administrator")
		self.assertEqual(view["doc"]["status"], saraban.LI_APPROVED)
		self.assertFalse(saraban.get_view("letters-in", name).get("can_propose"))

	def test_propose_requires_approver_role(self):
		name = self.letter_in()
		self.assertRaises(frappe.ValidationError, saraban.propose, name, "Guest")

	def test_letter_out_update_after_submit(self):
		name = self.save(
			"letters-out",
			{
				"title": "หนังสือออก",
				"document_date": "2026-11-14",
				"company": COMPANY,
				"sender": "Administrator",
				"sent_date": "2026-11-14",
				"document_status": "ดำเนินการ",
			},
			submit=1,
		)["name"]
		view = saraban.update_submitted(
			"letters-out", name, json.dumps({"document_status": "อนุมัติ", "title": "x"})
		)
		self.assertEqual(view["doc"]["document_status"], "อนุมัติ")
		# ช่องที่ไม่ได้อยู่ใน after ไม่ถูกแก้
		self.assertEqual(view["doc"]["title"], "หนังสือออก")

	def letter_out(self, **extra):
		return self.save(
			"letters-out",
			{
				"title": "หนังสือออกติดตาม",
				"document_date": "2026-11-14",
				"company": COMPANY,
				"sender": "Administrator",
				"sent_date": "2026-11-14",
				"document_status": "ดำเนินการ",
				**extra,
			},
			submit=1,
		)["name"]

	def test_due_date_overdue_and_closed(self):
		name = self.letter_out(due_date="2026-11-20")
		view = saraban.get_view("letters-out", name)
		self.assertLess(view["doc"]["due_left"], 0)
		row = next(r for r in saraban.get_list("letters-out") if r["name"] == name)
		self.assertLess(row["due_left"], 0)
		# ตอบแล้ว = ไม่นับว่าเลยกำหนด และแก้กำหนดหลัง Submit ได้
		saraban.update_submitted("letters-out", name, json.dumps({"document_status": "อนุมัติ"}))
		self.assertIsNone(saraban.get_view("letters-out", name)["doc"]["due_left"])
		view = saraban.update_submitted("letters-out", name, json.dumps({"due_date": "2030-01-01"}))
		self.assertEqual(str(view["doc"]["due_date"]), "2030-01-01")

	def test_letter_in_due_date_editable_after_submit(self):
		name = self.letter_in()
		self.assertIsNone(saraban.get_view("letters-in", name)["doc"]["due_left"])
		view = saraban.update_submitted("letters-in", name, json.dumps({"due_date": "2020-01-01"}))
		self.assertLess(view["doc"]["due_left"], 0)
		self.assertTrue(view["can_update"])

	def test_assign_acknowledge(self):
		approver = make_approver()
		name = self.letter_in()
		data = saraban.assign_doc("letters-in", name, approver, note="ช่วยตรวจ")
		self.assertEqual([a["user"] for a in data["assignments"]], [approver])
		self.assertFalse(data["assignments"][0]["done"])
		self.assertEqual(
			frappe.db.count("ToDo", {**saraban.todo_filters(approver), "reference_name": name}), 1
		)
		# ผู้ถูกมอบหมายติ๊กรับทราบ: งานปิด มีบรรทัดรับทราบในประวัติ และไม่นับเป็นงานค้าง
		frappe.set_user(approver)
		try:
			data = saraban.acknowledge("letters-in", name)
		finally:
			frappe.set_user("Administrator")
		self.assertTrue(data["assignments"][0]["done"])
		self.assertIn("ack", [t["type"] for t in data["timeline"]])
		self.assertEqual(frappe.db.count("ToDo", saraban.todo_filters(approver)), 0)
		self.assertRaises(frappe.ValidationError, saraban.acknowledge, "letters-in", name)

	def test_approval_todo_is_not_assignment(self):
		approver = make_approver()
		name = self.letter_in()
		saraban.propose(name, approver)
		self.assertEqual(saraban.get_activity("letters-in", name)["assignments"], [])
		self.assertEqual(frappe.db.count("ToDo", saraban.todo_filters(approver)), 0)

	def test_assignee_needs_access_and_remove(self):
		name = self.letter_out()
		self.assertRaises(frappe.ValidationError, saraban.assign_doc, "letters-out", name, "Guest")
		approver = make_approver()
		# Role Approver เปิดหนังสือออกไม่ได้ ต้องได้สิทธิ์ก่อนจึงมอบหมายให้ได้
		self.assertRaises(frappe.ValidationError, saraban.assign_doc, "letters-out", name, approver)
		frappe.get_doc("User", approver).add_roles("Admin Officer")
		data = saraban.assign_doc("letters-out", name, approver)
		data = saraban.remove_assignment("letters-out", name, data["assignments"][0]["name"])
		self.assertEqual(data["assignments"], [])

	def test_comment(self):
		name = self.letter_out()
		saraban.add_comment("letters-out", name, "<p>รับเรื่องแล้ว</p>")
		comment = next(t for t in saraban.get_activity("letters-out", name)["timeline"] if t["type"] == "comment")
		self.assertTrue(comment["mine"])
		data = saraban.delete_comment("letters-out", name, comment["name"])
		self.assertFalse([t for t in data["timeline"] if t["type"] == "comment"])

	def test_transmittal_and_envelope(self):
		name = self.save(
			"transmittals",
			{
				"company": COMPANY,
				"title": "ส่งเอกสาร",
				"date": "2026-11-14",
				"recipient_type": "Other",
				"recipient_name": "สำนักงานบัญชี",
				"items": [{"description": "สำเนาสัญญา", "qty": 1, "unit": "ฉบับ"}],
			},
		)["name"]
		form = saraban.get_form("transmittals", name=name)["doc"]
		self.assertEqual(len(form["items"]), 1)

		view = saraban.submit_doc("transmittals", name)
		self.assertEqual(view["doc"]["status"], "To Send")
		view = saraban.update_submitted("transmittals", name, json.dumps({"sent_date": "2026-11-14"}))
		self.assertEqual(view["doc"]["status"], "Sent")
		self.assertTrue(view["can_envelope"])

		envelope = saraban.get_form("envelopes", source=name)["doc"]
		self.assertEqual(envelope["reference_name"], name)
		saved = self.save("envelopes", envelope, submit=1)
		self.assertIn(saved["name"], [e.name for e in saraban.get_view("transmittals", name)["envelopes"]])

		saraban.cancel_doc("envelopes", saved["name"])
		saraban.delete_doc("envelopes", saved["name"])
		self.assertFalse(frappe.db.exists("Envelope", saved["name"]))
