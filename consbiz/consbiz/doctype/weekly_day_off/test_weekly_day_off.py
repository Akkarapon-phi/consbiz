# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

# วันหยุดประจำสัปดาห์: เลือกเสาร์/อาทิตย์ไม่จำกัดจำนวน (self_service.book_day_off) หัวหน้าอนุมัติเป็นรายทีมต่อสัปดาห์ (consbiz/day_off.py)

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, getdate, nowdate

from consbiz import approvals, day_off, self_service
from consbiz.consbiz.doctype.weekly_day_off.weekly_day_off import week_start_of
from consbiz.tests.test_self_service import COMPANY, make_employee, set_roles

IGNORE_TEST_RECORD_DEPENDENCIES = ["Employee", "Project", "Company", "User"]

USERS = [f"day-off-{c}@example.com" for c in "abcd"]
BOSS = "day-off-boss@example.com"


class IntegrationTestWeeklyDayOff(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.project = frappe.db.get_value("Project", {"project_name": "_Test Day Off Project"}) or (
			frappe.get_doc(
				{
					"doctype": "Project",
					"project_name": "_Test Day Off Project",
					"company": COMPANY,
					"custom_warehouse_name": "_Test Day Off WH",
				}
			)
			.insert(ignore_permissions=True)
			.name
		)
		self.employees = [make_employee(user, custom_project=self.project) for user in USERS]
		self.boss = make_employee(BOSS)
		frappe.db.set_value("Employee", self.boss, "custom_project", None)
		set_roles(BOSS, "Leave Approver")
		frappe.db.delete("Weekly Day Off", {"employee": ("in", [*self.employees, self.boss])})
		# สัปดาห์หน้า: ทุกวันยังไม่ผ่าน
		self.week = str(add_days(week_start_of(nowdate()), 7))

	def tearDown(self):
		frappe.set_user("Administrator")

	def book(self, index, day):
		frappe.set_user(USERS[index])
		try:
			return self_service.book_day_off(self.week, day)
		finally:
			frappe.set_user("Administrator")

	def team_card(self, user=BOSS):
		frappe.set_user(user)
		try:
			return next((r for r in day_off.inbox_rows() if r["name"] == f"{self.project}:{self.week}"), None)
		finally:
			frappe.set_user("Administrator")

	def review(self, items, user=BOSS):
		frappe.set_user(user)
		try:
			return day_off.review(f"{self.project}:{self.week}", items)
		finally:
			frappe.set_user("Administrator")

	def row(self, index):
		return frappe.get_doc("Weekly Day Off", {"employee": self.employees[index], "week_start": self.week})

	def test_no_limit_and_request_time(self):
		"""ทุกคนเลือกวันเดียวกันได้ เรียงตามเวลาที่ขอ เปลี่ยนวัน = นับเวลาใหม่"""
		for index in range(4):
			self.assertEqual(self.book(index, "Sunday")["mine"], "Sunday")
			frappe.db.set_value("Weekly Day Off", self.row(index).name, "requested_on", f"2026-01-01 08:0{index}:00")
		card = self.team_card()
		self.assertEqual([p.employee for p in card["people"]], self.employees)
		self.assertEqual(card["waiting"], 4)
		self.assertTrue(self.book(0, "Saturday")["pending"])
		card = self.team_card()
		self.assertEqual([p.employee for p in card["people"]], [*self.employees[1:], self.employees[0]])
		doc = self.row(0)
		self.assertEqual((getdate(doc.off_date), doc.project), (getdate(add_days(self.week, 5)), self.project))
		self.assertEqual(frappe.db.count("Weekly Day Off", {"employee": self.employees[0]}), 1)
		# กดวันเดิมซ้ำ ไม่เสียคิว
		before = self.row(1).requested_on
		self.book(1, "Sunday")
		self.assertEqual(self.row(1).requested_on, before)

	def test_approve_team_and_change_one(self):
		self.book(0, "Sunday")
		self.book(1, "Sunday")
		card = self.team_card()
		self.assertEqual(sorted(card["none"]), sorted(frappe.db.get_value("Employee", e, "employee_name") for e in self.employees[2:]))
		items = [{"name": p.name, "was": p.day_off, "day_off": p.day_off} for p in card["people"]]
		items[1]["day_off"] = "Saturday"
		self.assertEqual(self.review(items), "Approved")
		first, second = self.row(0), self.row(1)
		self.assertEqual((first.day_off, first.approval_status, first.reviewed_by), ("Sunday", "Approved", BOSS))
		self.assertEqual((second.day_off, second.requested_day), ("Saturday", "Sunday"))
		self.assertEqual(getdate(second.off_date), getdate(add_days(self.week, 5)))
		self.assertIsNone(self.team_card())
		# อนุมัติแล้ว: ยกเลิกเองไม่ได้ เปลี่ยนวัน = รออนุมัติใหม่
		self.assertRaises(frappe.ValidationError, self.book, 0, None)
		again = self.book(0, "Saturday")
		self.assertEqual((again["pending"], again["can_cancel"]), (True, False))
		self.assertRaises(frappe.ValidationError, self.book, 0, None)
		self.assertEqual(self.team_card()["waiting"], 1)

	def test_stale_or_foreign_review_is_refused(self):
		self.book(0, "Sunday")
		name = self.row(0).name
		self.book(0, "Saturday")
		item = {"name": name, "was": "Sunday", "day_off": "Sunday"}
		self.assertRaises(frappe.ValidationError, self.review, [item])
		self.assertRaises(frappe.ValidationError, self.review, [{**item, "name": "WDO-missing"}])
		item = {"name": name, "was": "Saturday", "day_off": "Saturday"}
		self.assertRaises(frappe.PermissionError, self.review, [item], USERS[1])
		# หัวหน้าโครงการอื่น และใบของตัวเอง
		frappe.db.set_value("Employee", self.boss, "custom_project", "_Other Project")
		self.assertRaises(frappe.PermissionError, self.review, [item])
		frappe.db.set_value("Employee", self.boss, "custom_project", self.project)
		frappe.set_user(BOSS)
		self_service.book_day_off(self.week, "Sunday")
		mine = frappe.db.get_value("Weekly Day Off", {"employee": self.boss, "week_start": self.week})
		self.assertRaises(frappe.PermissionError, self.review, [{"name": mine, "was": "Sunday", "day_off": "Sunday"}])
		self.assertEqual(self.review([item]), "Approved")

	def test_one_notification_per_waiting_team(self):
		"""แจ้งหัวหน้าเฉพาะคำขอแรกของทีมที่รออยู่ คำขอของหัวหน้าเองไม่บังของลูกทีม"""
		from unittest.mock import patch

		frappe.db.set_value("Employee", self.boss, "custom_project", self.project)
		with patch("consbiz.day_off.notify_approvers") as notify:
			frappe.set_user(BOSS)
			self_service.book_day_off(self.week, "Sunday")
			notify.reset_mock()
			self.book(0, "Sunday")
			self.assertEqual(notify.call_count, 1)
			self.book(1, "Sunday")
			self.assertEqual(notify.call_count, 1)

	def test_team_follows_current_project(self):
		"""จองก่อนย้ายเข้าโครงการ: อยู่ในใบของหัวหน้าโครงการปัจจุบัน"""
		frappe.db.set_value("Employee", self.employees[0], "custom_project", None)
		self.book(0, "Sunday")
		self.assertIsNone(self.team_card())
		frappe.db.set_value("Employee", self.employees[0], "custom_project", self.project)
		self.assertEqual(self.team_card()["people"][0].employee, self.employees[0])

	def test_cancel_request_and_inbox_counts(self):
		self.book(0, "Saturday")
		frappe.set_user(BOSS)
		self.assertTrue(approvals.get_inbox("hr")["dayoff"])
		self.assertGreaterEqual(approvals.get_summary()["dayoff"], 1)
		frappe.set_user("Administrator")
		self.assertIsNone(self.book(0, None)["mine"])
		self.assertFalse(frappe.db.exists("Weekly Day Off", {"employee": self.employees[0]}))

	def test_week_range(self):
		last_week = str(add_days(week_start_of(nowdate()), -7))
		frappe.set_user(USERS[0])
		self.assertRaises(frappe.ValidationError, self_service.book_day_off, last_week, "Saturday")
		far = str(add_days(week_start_of(nowdate()), 7 * self_service.DAY_OFF_WEEKS))
		self.assertRaises(frappe.ValidationError, self_service.book_day_off, far, "Saturday")
		data = self_service.get_day_off()
		self.assertEqual(len(data["weeks"]), self_service.DAY_OFF_WEEKS)
		self.assertEqual(data["team_size"], 4)

	def test_only_app_or_hr_can_write(self):
		row = {"doctype": "Weekly Day Off", "employee": self.employees[0], "week_start": self.week, "day_off": "Sunday"}
		frappe.set_user(USERS[0])
		self.assertRaises(frappe.PermissionError, frappe.get_doc(row).insert, ignore_permissions=True)
		frappe.set_user("Administrator")
		# HR ลงให้ = อนุมัติแล้ว
		doc = frappe.get_doc(row).insert()
		self.assertEqual((doc.approval_status, doc.requested_day), ("Approved", "Sunday"))

	def test_team_schedule(self):
		self.book(0, "Saturday")
		self.book(1, "Sunday")
		frappe.set_user(USERS[0])
		team = self_service.get_team_day_off(add_days(self.week, 3))
		self.assertEqual([p.name for p in team["Saturday"]], [self.employees[0]])
		self.assertTrue(team["Saturday"][0].me)
		self.assertEqual([p.name for p in team["Sunday"]], [self.employees[1]])
		self.assertEqual({p.name for p in team["none"]}, set(self.employees[2:]))
