"""จองกะไม่จำกัดจำนวน หัวหน้าอนุมัติ (2026-12-26): ใบเดิมถือว่าอนุมัติแล้ว (ค่าเริ่มต้นของช่อง) เวลาที่ขอ = เวลาที่สร้างใบ
และลบช่องสัดส่วนหยุดวันเสาร์ของโครงการที่ไม่ใช้แล้ว ผ่านได้ซ้ำ"""

import frappe


def execute():
	frappe.db.sql("update `tabWeekly Day Off` set requested_on = creation where requested_on is null")
	frappe.db.sql("update `tabWeekly Day Off` set requested_day = day_off where ifnull(requested_day, '') = ''")
	frappe.delete_doc_if_exists("Custom Field", "Project-custom_day_off_saturday_percent", force=1)
