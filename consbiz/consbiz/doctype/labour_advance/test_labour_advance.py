# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

# การหักคืนในใบลงเวลาอยู่ในเทสต์ของ Labour Timesheet (test_advances_deducted_oldest_first)

from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import nowdate

from consbiz import labour
from consbiz.consbiz.doctype.labour_timesheet.test_labour_timesheet import (
	CASH,
	make_advance,
	make_project,
	make_settings,
	make_worker,
)
from consbiz.tests.test_self_service import make_employee, make_user, set_roles

REQUESTER = "_test_la_site@example.com"
REVIEWER = "_test_la_pm@example.com"
PAYER = "_test_la_acc@example.com"
REVIEWER2 = "_test_la_pm2@example.com"

IGNORE_TEST_RECORD_DEPENDENCIES = ["Project", "Company", "Account", "Journal Entry", "Daily Worker", "User"]


class IntegrationTestLabourAdvance(IntegrationTestCase):
	def setUp(self):
		self.project = make_project("_Test Labour Project")
		frappe.db.delete("Labour Advance", {"project": self.project})
		frappe.db.delete("Labour Timesheet", {"project": self.project})
		frappe.db.delete("Daily Worker", {"project": self.project})
		make_settings()

	def test_submit_posts_journal_entry_and_cancel_reverses(self):
		worker = make_worker(self.project, "_Test Advance Worker").name
		doc = make_advance(worker, 750)
		self.assertEqual((doc.status, doc.outstanding_amount), ("Unpaid", 750))
		je = frappe.get_doc("Journal Entry", doc.journal_entry)
		self.assertEqual(
			{(a.account, a.debit, a.credit) for a in je.accounts},
			{("Prepaid Expenses - _TC", 750, 0), ("_Test Cash - _TC", 0, 750)},
		)
		doc.cancel()
		self.assertEqual(frappe.db.get_value("Journal Entry", je.name, "docstatus"), 2)
		self.assertEqual(frappe.db.get_value("Labour Advance", doc.name, "status"), "Cancelled")

	def test_paid_from_must_be_cash_or_bank(self):
		worker = make_worker(self.project, "_Test Advance Worker 2").name
		doc = frappe.get_doc(
			{
				"doctype": "Labour Advance",
				"worker": worker,
				"date": "2026-09-01",
				"amount": 100,
				"paid_from_account": "Prepaid Expenses - _TC",
			}
		)
		self.assertRaises(frappe.ValidationError, doc.insert)

	# ---------------------------------------------------------------- ขอ → อนุมัติ → จ่าย (2026-12-19)

	def setup_flow(self, rate=1000):
		"""คนงานที่ลงเวลาวันนี้ 8 ชม. (วงเงิน = ค่าแรง 1 วัน) + ผู้ขอ ผู้อนุมัติ (PM ประจำโครงการ) ผู้จ่าย"""
		make_user(REQUESTER)
		set_roles(REQUESTER, "Projects User")
		make_employee(REVIEWER, custom_project=self.project)
		set_roles(REVIEWER, "Projects Manager")
		make_user(PAYER)
		set_roles(PAYER, "Accounts Manager", "Projects User")
		worker = make_worker(self.project, "_Test Flow Worker", rate).name
		labour.save_sheet(self.project, nowdate(), [{"worker": worker, "date": nowdate(), "hours": 8}])
		self.addCleanup(frappe.set_user, "Administrator")
		return worker

	def request(self, worker, amount):
		frappe.set_user(REQUESTER)
		name = labour.request_advance(worker, amount, nowdate(), "ค่าเทอมลูก", approver=REVIEWER)["name"]
		frappe.set_user("Administrator")
		return name

	def test_request_review_pay(self):
		worker = self.setup_flow()
		self.assertEqual(labour.advance_limit(worker)["limit"], 1000)
		name = self.request(worker, 600)
		doc = frappe.get_doc("Labour Advance", name)
		self.assertEqual((doc.approval_status, doc.requested_by, doc.request_limit, doc.docstatus), ("Pending", REQUESTER, 1000, 0))
		# ยอดรออนุมัติกันวงเงินไว้
		self.assertEqual(labour.advance_limit(worker)["limit"], 400)
		frappe.set_user(REVIEWER)
		self.assertEqual([r.name for r in labour.inbox_rows()], [name])
		self.assertEqual(labour.review_advance(name, 1), "Approved")
		frappe.set_user(PAYER)
		result = labour.pay_advance(name, CASH)
		frappe.set_user("Administrator")
		doc.reload()
		self.assertEqual((doc.docstatus, doc.status, doc.paid_by, doc.journal_entry), (1, "Unpaid", PAYER, result["journal_entry"]))
		self.assertEqual(labour.get_advance(name).tab, "paid")
		# จ่ายแล้วเป็นยอดค้างหักคืน วงเงินยังเหลือเท่าเดิม
		self.assertEqual(labour.advance_limit(worker)["limit"], 400)

	def test_over_limit_is_a_warning(self):
		"""วงเงินเป็นเกณฑ์เตือน: ขอเกินส่งได้ อนุมัติเกินต้องมีเหตุผล จ่ายได้ตามที่อนุมัติ"""
		worker = self.setup_flow()
		frappe.set_user(REQUESTER)
		self.assertRaises(frappe.ValidationError, labour.request_advance, worker, 100, nowdate(), "  ")
		self.assertRaises(frappe.ValidationError, labour.request_advance, worker, 100, "2020-01-01", "ย้อนหลัง")
		self.assertRaises(frappe.ValidationError, labour.request_advance, worker, 0, nowdate(), "ศูนย์")
		self.assertRaises(frappe.ValidationError, labour.request_advance, worker, 100, nowdate(), "ไม่เลือกผู้อนุมัติ")
		name = labour.request_advance(worker, 1200, nowdate(), "ค่ารักษาพยาบาล", approver=REVIEWER)["name"]
		self.assertEqual(frappe.db.get_value("Labour Advance", name, "request_limit"), 1000)
		self.assertTrue(labour.get_advance(name).over_request)
		frappe.set_user(REVIEWER)
		self.assertRaises(frappe.ValidationError, labour.review_advance, name, 1)
		self.assertEqual(labour.review_advance(name, 1, "จำเป็นจริง หักสองงวด"), "Approved")
		frappe.set_user(PAYER)
		labour.pay_advance(name, CASH, nowdate())
		self.assertEqual(frappe.db.get_value("Labour Advance", name, "docstatus"), 1)

	def test_legacy_draft_sent_into_flow(self):
		worker = self.setup_flow()
		legacy = frappe.get_doc({"doctype": "Labour Advance", "worker": worker, "amount": 200, "date": nowdate()}).insert().name
		frappe.set_user(REQUESTER)
		name = labour.request_advance(worker, 200, nowdate(), "ส่งร่างเดิม", approver=REVIEWER, replace=legacy)["name"]
		self.assertEqual(name, legacy)
		doc = frappe.get_doc("Labour Advance", name)
		self.assertEqual((doc.approval_status, doc.requested_by, doc.date), ("Pending", REQUESTER, None))

	def test_reject_needs_reason_and_own_request_by_permission(self):
		worker = self.setup_flow()
		name = self.request(worker, 300)
		frappe.set_user(REVIEWER)
		self.assertRaises(frappe.ValidationError, labour.review_advance, name, 0)
		self.assertEqual(labour.review_advance(name, 0, "ยังไม่ถึงรอบ"), "Rejected")
		# ไม่อนุมัติแล้วคืนวงเงิน
		self.assertEqual(labour.advance_limit(worker)["limit"], 1000)
		# ผู้อนุมัติส่งคำขอเองแล้วอนุมัติเองได้ (ดูที่สิทธิ์เท่านั้น 2026-12-19)
		set_roles(REVIEWER, "Projects Manager", "Projects User")
		own = labour.request_advance(worker, 100, nowdate(), "ทดสอบ", approver=REVIEWER)["name"]
		self.assertEqual(labour.review_advance(own, 1), "Approved")

	def test_named_approver_notified_others_may_approve(self):
		worker = self.setup_flow()
		make_employee(REVIEWER2, custom_project=self.project)
		set_roles(REVIEWER2, "Projects Manager")
		self.assertTrue({REVIEWER, REVIEWER2} <= {a["value"] for a in labour.approvers_of(self.project)})
		frappe.set_user(REQUESTER)
		# ผู้ที่ไม่มีสิทธิ์อนุมัติเลือกเป็นผู้อนุมัติไม่ได้
		self.assertRaises(frappe.ValidationError, labour.request_advance, worker, 100, nowdate(), "ทดสอบ", approver=PAYER)
		with patch.object(labour, "notify") as notify:
			name = labour.request_advance(worker, 100, nowdate(), "ทดสอบ", approver=REVIEWER)["name"]
		self.assertEqual(notify.call_args.args[0], [REVIEWER])
		self.assertEqual(frappe.db.get_value("Labour Advance", name, "approver"), REVIEWER)
		# ผู้มีสิทธิ์คนอื่นอนุมัติแทนได้
		frappe.set_user(REVIEWER2)
		self.assertIn(name, [r.name for r in labour.inbox_rows()])
		self.assertEqual(labour.review_advance(name, 1), "Approved")
		self.assertEqual(frappe.db.get_value("Labour Advance", name, "reviewed_by"), REVIEWER2)

	def test_review_on_behalf(self):
		"""ผู้มีสิทธิ์บันทึกผลแทนผู้อนุมัติอีกคน: ชื่อผู้พิจารณา = เจ้าของ เก็บผู้บันทึก + วิธีลงชื่อ แจ้งเจ้าของ"""
		worker = self.setup_flow()
		make_employee(REVIEWER2, custom_project=self.project)
		set_roles(REVIEWER2, "Projects Manager")
		name = self.request(worker, 300)
		frappe.set_user(REVIEWER2)
		self.assertRaises(frappe.ValidationError, labour.review_advance, name, 1, None, REVIEWER)  # ต้องเลือกวิธี
		self.assertRaises(frappe.ValidationError, labour.review_advance, name, 1, None, PAYER, "Paper")  # ไม่มีสิทธิ์อนุมัติ
		with patch.object(labour, "notify") as notify:
			self.assertEqual(labour.review_advance(name, 1, None, REVIEWER, "Paper"), "Approved")
		self.assertIn([REVIEWER], [c.args[0] for c in notify.call_args_list])
		values = frappe.db.get_value("Labour Advance", name, ["reviewed_by", "review_entered_by", "review_mode"])
		self.assertEqual(values, (REVIEWER, REVIEWER2, "Paper"))
		self.assertIn(name, [r.name for r in labour.inbox_rows(pending=False)])

	def test_pay_by_submit_permission_and_no_direct_submit(self):
		worker = self.setup_flow()
		name = self.request(worker, 300)
		frappe.set_user(REVIEWER)
		labour.review_advance(name, 1)
		frappe.set_user("Administrator")
		doc = frappe.get_doc("Labour Advance", name)
		doc.paid_from_account = CASH
		doc.date = nowdate()
		self.assertRaises(frappe.ValidationError, doc.submit)
		# จ่ายได้ตามสิทธิ์ Submit เท่านั้น: ผู้ขอ (Projects User ไม่มี Submit) ไม่ได้ / ผู้อนุมัติที่มีสิทธิ์ Submit จ่ายเองได้
		frappe.set_user(REQUESTER)
		self.assertRaises(frappe.PermissionError, labour.pay_advance, name, CASH)
		frappe.set_user(REVIEWER)
		labour.pay_advance(name, CASH)
		self.assertEqual(frappe.db.get_value("Labour Advance", name, ("docstatus", "paid_by")), (1, REVIEWER))

	def test_withdraw_and_flow_fields_locked(self):
		worker = self.setup_flow()
		name = self.request(worker, 300)
		doc = frappe.get_doc("Labour Advance", name)
		doc.approval_status = "Approved"
		self.assertRaises(frappe.ValidationError, doc.save)
		self.assertRaises(frappe.ValidationError, frappe.delete_doc, "Labour Advance", name)
		frappe.set_user(REVIEWER)
		self.assertRaises(frappe.PermissionError, labour.withdraw_advance, name)
		frappe.set_user(REQUESTER)
		self.assertEqual(labour.withdraw_advance(name), "Withdrawn")
		frappe.set_user("Administrator")
		self.assertEqual(labour.get_advance(name).tab, "closed")
