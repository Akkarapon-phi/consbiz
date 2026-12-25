# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

"""วันหยุดประจำสัปดาห์: บริษัทให้หยุด 1 วันต่อสัปดาห์ เลือกเสาร์หรืออาทิตย์ (ตกลง 2026-11-11)

- 1 เอกสารต่อพนักงานต่อสัปดาห์ (ชื่อ = WDO-<พนักงาน>-<วันจันทร์>) สัปดาห์เริ่มวันจันทร์
- ไม่จำกัดจำนวนคนต่อวัน (ตกลง 2026-12-26) หัวหน้าอนุมัติเป็นรายทีมต่อสัปดาห์ และเปลี่ยนวันให้ได้ (consbiz/day_off.py)
  ทีม = พนักงาน Active ที่ Employee.custom_project ปัจจุบันเป็นโครงการนั้น (ไม่ใช่โครงการตอนจอง)
- approval_status Pending = ใช้วันที่พนักงานขอไปก่อน (hr_attendance ไม่ดูสถานะ) พนักงานจึงไม่กลายเป็นขาดงานเพราะยังไม่มีคนกด
- requested_on = เวลาที่กดขอวันนั้น (ใช้พิจารณาคนขอก่อน) หัวหน้าเปลี่ยนวันให้ เวลาและ requested_day ยังเป็นของคำขอเดิม
- พนักงานลง/เปลี่ยนผ่านแอปได้ถึงวันหยุดนั้น (self_service.book_day_off) HR แก้ในระบบได้ทุกเวลา รวมย้อนหลัง
"""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, getdate, now_datetime

HR_ROLES = ("HR User", "HR Manager", "System Manager")
DAY_OFFSET = {"Saturday": 5, "Sunday": 6}
DAY_LABEL = {"Saturday": "เสาร์", "Sunday": "อาทิตย์"}


def week_start_of(date):
	date = getdate(date)
	return add_days(date, -date.weekday())


def off_date_of(week_start, day_off):
	return getdate(add_days(week_start, DAY_OFFSET[day_off]))


def team_size(project):
	return frappe.db.count("Employee", {"custom_project": project, "status": "Active"}) if project else 0


def booked(project, weeks):
	"""จำนวนคนในทีมที่ลงหยุดแต่ละวัน {week_start: {Saturday: n, Sunday: n}}"""
	counts = {getdate(w): {"Saturday": 0, "Sunday": 0} for w in weeks}
	team = frappe.get_all("Employee", filters={"custom_project": project, "status": "Active"}, pluck="name") if project else []
	if team:
		for row in frappe.get_all(
			"Weekly Day Off",
			filters={"employee": ("in", team), "week_start": ("in", list(counts))},
			fields=["week_start", "day_off"],
			limit_page_length=0,
		):
			counts[getdate(row.week_start)][row.day_off] += 1
	return counts


def is_hr():
	return bool(set(frappe.get_roles()) & set(HR_ROLES))


class WeeklyDayOff(Document):
	def autoname(self):
		self.week_start = week_start_of(self.week_start)
		self.name = f"WDO-{self.employee}-{self.week_start}"

	def validate(self):
		# ลงผ่านแอป (self_service) หรือ HR / Administrator เท่านั้น
		if not (self.flags.from_self_service or frappe.session.user == "Administrator" or is_hr()):
			frappe.throw(_("ลงวันหยุดผ่านแอป ConsERP (Self Service) เท่านั้น"), frappe.PermissionError)
		self.week_start = week_start_of(self.week_start)
		if not self.is_new() and self.has_value_changed("week_start"):
			frappe.throw(_("เปลี่ยนสัปดาห์ไม่ได้ ลบแล้วลงสัปดาห์ใหม่"))
		if not self.is_new() and self.has_value_changed("employee"):
			frappe.throw(_("เปลี่ยนพนักงานไม่ได้"))
		if self.day_off not in DAY_OFFSET:
			frappe.throw(_("วันหยุดต้องเป็นเสาร์หรืออาทิตย์"))
		self.off_date = off_date_of(self.week_start, self.day_off)
		if not self.project and self.is_new():
			self.project = frappe.db.get_value("Employee", self.employee, "custom_project")
		self.set_request()

	def set_request(self):
		"""ลงในระบบโดย HR = อนุมัติแล้ว / HR เปลี่ยนวันของใบที่รออยู่ = ตัดสินให้แล้ว"""
		by_hr = not self.flags.from_self_service
		if by_hr and (self.is_new() or self.has_value_changed("day_off")):
			self.approval_status = "Approved"
			self.reviewed_by = frappe.session.user
			self.reviewed_on = now_datetime()
		self.requested_on = self.requested_on or now_datetime()
		self.requested_day = self.requested_day or self.day_off

	def on_trash(self):
		if not (self.flags.from_self_service or frappe.session.user == "Administrator" or is_hr()):
			frappe.throw(_("ลบวันหยุดผ่านแอป ConsERP (Self Service) เท่านั้น"), frappe.PermissionError)
