# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

# หน้าติดตั้งแอพพนักงาน (/staff/install): ไม่ต้อง login ส่งลิงก์ให้พนักงานได้ อยู่ใน scope ของแอพพนักงาน
# เบราว์เซอร์จึงติดตั้งเป็นแอพแยกจาก ConsERP (คนที่ login ค้างจาก ConsERP ก็เห็นหน้านี้ ไม่เด้งเข้าแอพ)

import frappe

no_cache = 1


def get_context(context):
	context.no_cache = 1
	context.lang = frappe.local.lang or "th"
	return context
