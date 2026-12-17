# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

# กติการอบค่าแรงของบริษัท (ตาราง pay_cycles ของ Labour Settings) ใช้ตั้งแต่ from_date จนถึงแถวถัดไป
# ใช้คำนวณในฟังก์ชัน labour_timesheet.period_of

from frappe.model.document import Document


class LabourPayCycle(Document):
	pass
