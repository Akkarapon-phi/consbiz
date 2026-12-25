# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

"""แจ้งเตือนอัตโนมัติรายวัน (scheduler_events.daily ใน hooks.py)

กันแจ้งซ้ำรายวันด้วย Notification Log ของวันนี้ (ไม่เพิ่ม Custom Field)
จังหวะ (กันคนปิดแจ้งเตือนเพราะเด้งทุกวัน): ก่อนกำหนด = SOON_STEPS / เลยกำหนด = วันแรก แล้วทุก 7 วัน (due_now):
- หนังสือเข้าใกล้/เกิน due_date
- อุปกรณ์ยืมเกินกำหนดคืน (Equipment Borrowing)
- เงินประกันผลงานใกล้ครบกำหนด (Retention Receivable / Retention Payable)
- สัญญาผู้รับเหมาช่วงใกล้สิ้นสุด / สัญญาจ้างพนักงานใกล้ครบกำหนดทดลองงาน
- โครงการที่มีแผนงานค้างส่ง Daily Report ของเมื่อวาน
- ใบขอตรวจงาน (Inspection Request) / Punch List ค้างนาน
- งานที่มอบหมายในโครงการ (Project Todo) ครบ/เลยกำหนด และส่งตรวจแล้วไม่มีคนตรวจ
"""

import frappe
from frappe import _
from frappe.utils import add_days, date_diff, flt, getdate, nowdate

from consbiz import project_todo
from consbiz.saraban import LI_CLOSED

SARABAN_SOON_DAYS = 3
RETENTION_SOON_DAYS = 7
SUBCONTRACT_SOON_DAYS = 30
PROBATION_SOON_DAYS = 14
STALE_QA_DAYS = 7
# เหลือกี่วันจึงเตือน (นับเฉพาะที่อยู่ในช่วงของแต่ละเรื่อง)
SOON_STEPS = (30, 14, 7, 3, 1, 0)
REPEAT_DAYS = 7
# โครงการที่ไม่มีรายงานเกินนี้ = ไม่ได้ใช้ Daily Report ไม่เตือน
REPORT_IN_USE_DAYS = 14


def due_now(days_left):
	"""วันนี้ถึงรอบเตือนไหม days_left ติดลบ = เลยกำหนด"""
	return days_left in SOON_STEPS if days_left >= 0 else (-days_left - 1) % REPEAT_DAYS == 0


def users_with_role(role):
	"""ผู้ใช้ระบบที่ยังเปิดใช้งานและมี role ที่ระบุ (ไม่รวม Administrator/Guest)"""
	if not role:
		return []
	has_role = set(
		frappe.get_all("Has Role", filters={"role": role, "parenttype": "User"}, pluck="parent")
	)
	if not has_role:
		return []
	return sorted(
		set(
			frappe.get_all(
				"User",
				filters={"enabled": 1, "user_type": "System User", "name": ("in", list(has_role))},
				pluck="name",
			)
		)
		- {"Administrator", "Guest"}
	)


def active_system_user(user):
	if not user or user in ("Administrator", "Guest"):
		return False
	row = frappe.db.get_value("User", user, ["enabled", "user_type"], as_dict=True)
	return bool(row and row.enabled and row.user_type == "System User")


def already_notified_today(user, doctype, docname, today):
	return bool(
		frappe.db.exists(
			"Notification Log",
			{
				"for_user": user,
				"document_type": doctype,
				"document_name": docname,
				"creation": (">=", f"{today} 00:00:00"),
			},
		)
	)


def send_alert(users, doctype, docname, subject, today=None):
	from frappe.desk.doctype.notification_log.notification_log import enqueue_create_notification

	today = getdate(today or nowdate())
	sent = 0
	for user in dict.fromkeys(u for u in (users or []) if active_system_user(u)):
		if already_notified_today(user, doctype, docname, today):
			continue
		enqueue_create_notification(
			user,
			{
				"type": "Alert",
				"document_type": doctype,
				"document_name": docname,
				"subject": subject,
			},
		)
		sent += 1
	return sent


def remind_saraban_due(today=None, soon_days=SARABAN_SOON_DAYS):
	today = getdate(today or nowdate())
	limit_date = add_days(today, soon_days)
	sent = 0
	for row in frappe.get_all(
		"Letter In",
		filters={
			"docstatus": 1,
			"status": ("not in", LI_CLOSED),
			"due_date": ("between", ("2000-01-01", str(limit_date))),
		},
		fields=["name", "title", "due_date", "receiver", "owner"],
	):
		days = date_diff(row.due_date, today)
		if not due_now(days):
			continue
		label = (
			_("เกินกำหนด {0} วัน").format(abs(days))
			if days < 0
			else _("ครบกำหนดวันนี้")
			if days == 0
			else _("อีก {0} วันครบกำหนด").format(days)
		)
		targets = [row.receiver] if row.receiver else [row.owner]
		sent += send_alert(
			targets,
			"Letter In",
			row.name,
			_("หนังสือเข้า {0} ({1}): {2}").format(row.name, label, row.title or ""),
			today=today,
		)
	return sent


def remind_equipment_overdue(today=None):
	today = getdate(today or nowdate())
	sent = 0
	for row in frappe.get_all(
		"Equipment Borrowing",
		filters={
			"docstatus": 1,
			"status": ("not in", ("Returned", "Closed", "Cancelled")),
			"due_date": ("<", str(today)),
		},
		fields=["name", "borrower_name", "due_date", "issued_by", "owner"],
	):
		days = abs(date_diff(row.due_date, today))
		if not due_now(-days):
			continue
		targets = [row.issued_by] if row.issued_by else [row.owner]
		sent += send_alert(
			targets,
			"Equipment Borrowing",
			row.name,
			_("ใบยืมอุปกรณ์ {0} ({1}) เกินกำหนดคืน {2} วัน").format(row.name, row.borrower_name or "-", days),
			today=today,
		)
	return sent


def remind_retention_due_soon(today=None, soon_days=RETENTION_SOON_DAYS):
	today = getdate(today or nowdate())
	limit_date = add_days(today, soon_days)
	managers = users_with_role("Accounts Manager")
	if not managers:
		return 0
	sent = 0
	for doctype, label in (
		("Retention Receivable", "เงินประกันรับคืน"),
		("Retention Payable", "เงินประกันจ่ายคืน"),
	):
		for row in frappe.get_all(
			doctype,
			filters={
				"docstatus": 1,
				"status": "Active",
				"outstanding_amount": (">", 0),
				"due_date": ("between", (str(today), str(limit_date))),
			},
			fields=["name", "due_date", "outstanding_amount"],
		):
			days = date_diff(row.due_date, today)
			if not due_now(days):
				continue
			when = _("วันนี้") if days == 0 else _("อีก {0} วัน").format(days)
			sent += send_alert(
				managers,
				doctype,
				row.name,
				_("{0} {1} ครบกำหนด{2} (คงเหลือ {3})").format(
					_(label), row.name, when, frappe.format(flt(row.outstanding_amount), "Currency")
				),
				today=today,
			)
	return sent


def remind_contracts_expiring(today=None, subcontract_days=SUBCONTRACT_SOON_DAYS, probation_days=PROBATION_SOON_DAYS):
	today = getdate(today or nowdate())
	sent = 0

	pm_users = users_with_role("Projects Manager")
	if pm_users:
		limit_sub = add_days(today, subcontract_days)
		for row in frappe.get_all(
			"Subcontract Agreement",
			filters={
				"docstatus": 1,
				"status": ("in", ("Active", "Open", "Submitted")),
				"end_date": ("between", (str(today), str(limit_sub))),
			},
			fields=["name", "supplier_name", "end_date"],
		):
			days = date_diff(row.end_date, today)
			if not due_now(days):
				continue
			sent += send_alert(
				pm_users,
				"Subcontract Agreement",
				row.name,
				_("สัญญาจ้างเหมาช่วง {0} ({1}) ใกล้สิ้นสุดใน {2} วัน").format(
					row.name, row.supplier_name or "-", days
				),
				today=today,
			)

	hr_users = users_with_role("HR Manager")
	if hr_users:
		limit_prob = add_days(today, probation_days)
		for row in frappe.get_all(
			"Employment Contract",
			filters={
				"docstatus": 1,
				"probation": ("in", ("", "Pending", "ทดลองงาน", None)),
				"prob_end_date": ("between", (str(today), str(limit_prob))),
			},
			fields=["name", "full_name", "prob_end_date"],
		):
			days = date_diff(row.prob_end_date, today)
			if not due_now(days):
				continue
			sent += send_alert(
				hr_users,
				"Employment Contract",
				row.name,
				_("สัญญาจ้าง {0} ({1}) ใกล้ครบกำหนดทดลองงานใน {2} วัน").format(
					row.name, row.full_name or "-", days
				),
				today=today,
			)
	return sent


def remind_missing_daily_reports(today=None):
	today = getdate(today or nowdate())
	yesterday = add_days(today, -1)
	# ข้ามวันอาทิตย์ (weekday == 6)
	if yesterday.weekday() == 6:
		return 0
	sent = 0
	open_projects = frappe.get_all("Project", filters={"status": "Open"}, pluck="name")
	for cm in frappe.get_all(
		"Construction Management",
		filters={"docstatus": ("<", 2), "status": "Active", "project": ("in", open_projects or [""])},
		fields=["name", "project", "owner"],
	):
		in_use = frappe.db.exists(
			"Daily Report",
			{"construction_management": cm.name, "docstatus": ("<", 2), "date": (">=", str(add_days(yesterday, -REPORT_IN_USE_DAYS)))},
		)
		if not in_use:
			continue
		has_report = frappe.db.exists(
			"Daily Report",
			{"construction_management": cm.name, "date": str(yesterday), "docstatus": 1},
		)
		if has_report:
			continue
		sent += send_alert(
			[cm.owner],
			"Construction Management",
			cm.name,
			_("ยังไม่มี Daily Report ที่ยืนยันแล้วของวันที่ {0} ({1})").format(yesterday, cm.project or cm.name),
			today=today,
		)
	return sent


def readers(users, doctype, name):
	"""เฉพาะคนที่เปิดเอกสารนั้นได้ (ผู้จัดการโครงการอื่นที่ถูกจำกัดโครงการไม่ได้รับ)"""
	return [u for u in users if frappe.has_permission(doctype, "read", doc=name, user=u)]


def remind_stale_qa(today=None, stale_days=STALE_QA_DAYS):
	today = getdate(today or nowdate())
	cutoff = add_days(today, -stale_days)
	pm_users = users_with_role("Projects Manager")
	sent = 0

	for row in frappe.get_all(
		"Inspection Request",
		filters={
			"docstatus": 1,
			"result": ("in", ("", "Pending", None)),
			"request_date": ("<=", str(cutoff)),
		},
		fields=["name", "title", "request_date", "owner"],
	):
		days = date_diff(today, row.request_date)
		if (days - stale_days) % REPEAT_DAYS:
			continue
		sent += send_alert(
			[row.owner, *readers(pm_users, "Inspection Request", row.name)],
			"Inspection Request",
			row.name,
			_("ใบขอตรวจงาน {0} ค้างผลตรวจ {1} วัน: {2}").format(row.name, days, row.title or ""),
			today=today,
		)

	for row in frappe.get_all(
		"Punch List",
		filters={
			"docstatus": 1,
			"open_items": (">", 0),
			"date": ("<=", str(cutoff)),
		},
		fields=["name", "title", "date", "open_items", "owner"],
	):
		days = date_diff(today, row.date)
		if (days - stale_days) % REPEAT_DAYS:
			continue
		sent += send_alert(
			[row.owner, *readers(pm_users, "Punch List", row.name)],
			"Punch List",
			row.name,
			_("Punch List {0} ค้าง {1} รายการ ({2} วัน): {3}").format(
				row.name, row.open_items, days, row.title or ""
			),
			today=today,
		)
	return sent


def send_daily_reminders(today=None):
	"""entry point ของ scheduler รายวัน: แยก try/except ต่อกลุ่มเพื่อไม่ให้ข้อผิดพลาดเดียวหยุดงานอื่น"""
	jobs = (
		("saraban_due", remind_saraban_due),
		("equipment_overdue", remind_equipment_overdue),
		("retention_due_soon", remind_retention_due_soon),
		("contracts_expiring", remind_contracts_expiring),
		("missing_daily_reports", remind_missing_daily_reports),
		("stale_qa", remind_stale_qa),
		("todo_due", project_todo.remind_due),
	)
	summary = {}
	for key, fn in jobs:
		try:
			summary[key] = fn(today=today)
		except Exception:
			summary[key] = None
			frappe.log_error(title=f"consbiz.reminders.{key}")
	return summary
