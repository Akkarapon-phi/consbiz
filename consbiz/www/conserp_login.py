# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

# หน้าเข้าสู่ระบบของ ConsERP (/conserp/login): อยู่ใน scope ของ PWA (/conserp) จึงไม่เปิดเป็นหน้าต่างเบราว์เซอร์คร่อมแอป
# ใช้ /api/method/login ของ Frappe (ไม่มีระบบยืนยันตัวตนของเราเอง) route อยู่ใน website_route_rules ของ hooks.py

import frappe

no_cache = 1

DEFAULT_HOME = "/conserp/desktop"


def safe_target(target):
	"""ปลายทางหลัง login: เฉพาะ path ในเว็บนี้ (กัน open redirect เช่น //evil.com หรือ /\\evil.com) และไม่วนกลับหน้า login"""
	if (
		not target
		or not target.startswith("/")
		or target.startswith(("//", "/\\"))
		or "\\" in target
		or any(ord(ch) < 32 for ch in target)
		or target.split("?")[0].rstrip("/") in ("/login", "/conserp/login")
	):
		return DEFAULT_HOME
	return target


def get_context(context):
	target = safe_target(frappe.form_dict.get("redirect-to"))
	# login อยู่แล้ว (เช่นกดย้อนกลับมา) = ไปต่อเลย
	if frappe.session.user != "Guest":
		frappe.local.flags.redirect_location = target
		raise frappe.Redirect

	context.no_cache = 1
	context.target = target
	context.lang = frappe.local.lang or "th"
	return context
