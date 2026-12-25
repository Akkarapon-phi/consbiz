# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

"""แอป ConsERP (/conserp/<หมวด>, www/site.html + public/js/site_app/site_app.bundle.js) หน้างาน + ออฟฟิศใน bundle เดียว
สลับทุกหมวดในหน้าเดียว (รวม 2026-11-17) boot_data = หมวดของทั้งสองแอป หมวดของออฟฟิศอยู่ office_sections / add_office_boot

- store (สโตร์): รับของ / เบิก / ยืม-คืน / คลัง  API อยู่ที่ consbiz/store_app.py
- buy (ขอซื้อ): หน้างานขอวัสดุ/สิ่งของไปยังออฟฟิศ หน้าใบขอซื้อชุดเดียวกับหมวดจัดซื้อ (purchase) ของออฟฟิศ
- pm (แผนงาน): ภาพรวมสัญญา/ความล่าช้า, แผนงาน (Gantt ดูอย่างเดียว), Look-ahead, เอกสารโครงการ,
  การเงิน (Cash Flow, ต้นทุนตามหมวด, Earned Value) เฉพาะผู้ที่เห็นงบต้นทุน (budget_cost permlevel 1)
  ข้อมูลชุดเดียวกับ Tab ของ Construction Management (dashboard.py / lookahead.py) แก้แผนที่หน้า Gantt ในระบบเต็ม
- work (ควบคุมงาน): โฟร์แมน/วิศวกร ความคืบหน้า + S-Curve, ปฏิทินรายงานประจำวัน, บันทึกคอนกรีต (API ที่ store_app.py),
  กรอก/ส่ง Daily Report และขอ/อนุมัติ Daily Request ในแอป (ทีละขั้น), ดูขอตรวจงาน / Punch List
  API อยู่ในไฟล์นี้ (ฟอร์มขอตรวจงาน / Punch List / งานลด-เพิ่ม / EOT อยู่ project_docs.py)
  เมนูทรัพยากร (วัสดุที่ต้องสั่ง/ยอดวัสดุ/คนและเครื่องจักร) ทุกคนที่เข้าหมวดหน้างานได้ ไม่มีมูลค่างาน
  ผู้ที่อ่านแผนงานไม่ได้ เห็นหมวดโครงการเฉพาะเมนูทรัพยากร (boot can.view_plan)
- rebar (แผนการตัด): แผนตัดเหล็ก (consbiz/bar_cut_app.py)
- admin (คนงาน, กลุ่มธุรการโครงการในหน้า Desktop): ลงเวลาคนงานรายวัน เบิกล่วงหน้า ทะเบียนคนงาน
หมวดที่ผู้ใช้เห็น = หมวดที่มีสิทธิ์อ่าน/สร้างเอกสารอย่างน้อย 1 ชนิด (SECTIONS) ทุก API ยังตรวจสิทธิ์ของเอกสารเอง
"""

import json
import re

import frappe
from frappe import _
from frappe.query_builder import Case
from frappe.query_builder.functions import Count, Sum
from frappe.utils import add_days, cint, flt, getdate, nowdate

from consbiz import app_settings, project_todo, row_social, store_app
from consbiz.site_stock import construction_management_of

LIST_LIMIT = 60
WORK_DOCTYPES = ("Daily Report", "Daily Request", "Inspection Request", "Punch List")


# แอปหน้าจอของ consbiz (ตัวสลับแอป) ลำดับตามที่แสดง เพิ่มแอปใหม่ที่นี่ + ฟังก์ชันหมวดของแอปนั้นใน APP_SECTIONS
APPS = (
	{"key": "site", "title": "ConsERP", "label": "หน้างาน", "url": "/conserp", "icon": "hardhat"},
	{"key": "office", "title": "ConsOffice", "label": "ออฟฟิศ", "url": "/conserp", "icon": "briefcase"},
	{"key": "self", "title": "Self Service", "label": "พนักงาน", "url": "/conserp", "icon": "user"},
)
BUY_DOCTYPES = ("Material Request", "Purchase Order", "Purchase Invoice")
SELL_DOCTYPES = ("Quotation", "Sales Order", "Sales Invoice")


def readable_any(doctypes):
	return any(frappe.has_permission(doctype, "read") for doctype in doctypes)


def office_sections():
	"""หมวดของแอปออฟฟิศ (/conserp/purchase, /conserp/sales) ที่ผู้ใช้มีสิทธิ์
	ชื่อหมวดต้องตรงกับ website_route_rules ใน hooks.py (server เลือก bundle ออฟฟิศตามชื่อหมวด)
	ลำดับ = ลำดับในหน้า Desktop/Dock (GROUPS ใน shared/modules.js เรียงอีกชั้น สารบรรณ/ผู้รับเหมา อยู่กลุ่มธุรการโครงการ)"""
	from consbiz import accounting_app, hr_attendance, master_data, saraban, subcontract_app

	sections = []
	# จัดซื้อ = ฝ่ายจัดซื้อ (สั่งซื้อ/แจ้งหนี้) คนที่อ่านได้แค่ใบขอซื้อใช้หมวดขอซื้อของหน้างาน
	if readable_any(("Purchase Order", "Purchase Invoice")):
		sections.append("purchase")
	if readable_any(SELL_DOCTYPES):
		sections.append("sales")
	# บัญชี: รับ/จ่ายชำระ ภาษี หัก ณ ที่จ่าย (consbiz/accounting_app.py) + เงินประกันผลงาน (consbiz/retention_app.py)
	if accounting_app.can_account():
		sections.append("accounting")
	# บุคคล: สรุปวันทำงาน / Attendance (consbiz/hr_attendance.py) เฉพาะ HR
	sections += hr_attendance.hr_sections()
	if frappe.has_permission("BOQ", "read"):
		sections.append("boq")
	# สารบรรณ: หนังสือเข้า-ออก ใบนำส่ง ใบปะหน้า (consbiz/saraban.py) เห็นเมื่ออ่านได้อย่างน้อย 1 ชนิด
	if saraban.saraban_kinds():
		sections.append("saraban")
	# ผู้รับเหมาช่วง: สัญญา + ใบเบิกงวด (consbiz/subcontract_app.py)
	if subcontract_app.readable_kinds():
		sections.append("subcontract")
	# คนงาน (กลุ่มธุรการโครงการ, เดิมหมวด admin ของหน้างาน): ลงเวลาคนงานรายวัน / เบิกล่วงหน้า / ทะเบียนคนงาน
	# ทุกหน้าของหมวดคนงานต้องมีโครงการ (needs_project)
	if readable_any(LABOUR_DOCTYPES) and readable("Project"):
		sections.append("labour")
	# ข้อมูลหลัก: พนักงาน สินค้า ลูกค้า ผู้ขาย โครงการ (consbiz/master_data.py) เห็นเมื่ออ่านได้อย่างน้อย 1 ชนิด
	if master_data.readable_kinds():
		sections.append("master")
	return sections


LABOUR_DOCTYPES = ("Labour Timesheet", "Daily Worker", "Labour Advance")


def labour_permissions():
	"""เมนูของหมวดคนงาน (office_app/sections.js)"""
	return {
		"view_labour": readable("Labour Timesheet"),
		"view_workers": readable("Daily Worker"),
		"view_advances": readable("Labour Advance"),
	}


def can_view_finance():
	"""เมนูการเงินของหมวดโครงการใช้เกณฑ์เดียวกับ EVM/งบต้นทุน: ต้องเห็นช่อง budget_cost (permlevel 1 ของ Construction Management)"""
	if not frappe.has_permission("Construction Management", "read"):
		return False
	meta = frappe.get_meta("Construction Management")
	return meta.get_field("budget_cost").permlevel in meta.get_permlevel_access("read")


def site_sections(can=None):
	"""หมวดของแอปหน้างาน (/site) ที่ผู้ใช้มีสิทธิ์ can = สิทธิ์สโตร์จาก store_app.boot_data"""
	# ทุกหมวดของหน้างานต้องเลือกโครงการ: อ่าน Project ไม่ได้ = เปิดใช้ไม่ได้ ไม่ต้องเห็น
	# ยกเว้นงานที่มอบหมาย (consbiz/project_todo.py): ผู้รับผิดชอบเห็นงานของตัวเองได้
	if not readable("Project"):
		return ["todo"] if project_todo.is_member() else []
	can = can if can is not None else store_app.boot_data()["can"]
	sections = []
	can_buy = frappe.has_permission("Material Request", "read")
	can_store = any(can.get(key) for key in ("receive", "receive_employer", "issue", "borrow"))
	can_work = readable_any(WORK_DOCTYPES) or can.get("concrete")
	# แผนงาน: อ่านแผนงานได้ หรือเข้าหน้างานได้ (เมนูทรัพยากรดูได้ทุกคนของหน้างาน API ไม่ส่งมูลค่างาน)
	if frappe.has_permission("Construction Management", "read") or can_store or can_work or can_buy:
		sections.append("pm")
	if can_work:
		sections.append("work")
	if can_store:
		sections.append("store")
	# ขอซื้อ: หน้างานขอวัสดุ/สิ่งของไปยังออฟฟิศ (หน้าใบขอซื้อชุดเดียวกับหมวดจัดซื้อ)
	if can_buy:
		sections.append("buy")
	# แผนการตัด: แผนตัดเหล็ก (consbiz/bar_cut_app.py) can ของ store_app ไม่มี bar_cut (เรียกจากแอปอื่น)
	if can["bar_cut"] if "bar_cut" in can else frappe.has_permission("Bar Cut Plan", "read"):
		sections.append("rebar")
	sections.append("todo")
	return sections


def self_sections():
	from consbiz.self_service import self_sections

	return self_sections()


APP_SECTIONS = {"site": site_sections, "office": office_sections, "self": self_sections}


def sections_by_app(current=None):
	"""{แอป: หมวดที่ผู้ใช้มีสิทธิ์} current = หมวดที่คำนวณแล้ว ไม่ต้องคำนวณซ้ำ:
	(แอป, หมวด) หรือ {แอป: หมวด} (ConsERP รวมหน้างาน + ออฟฟิศใน bundle เดียว)"""
	known = dict([current]) if isinstance(current, tuple) else dict(current or {})
	return {
		config["key"]: known[config["key"]] if config["key"] in known else APP_SECTIONS[config["key"]]()
		for config in APPS
	}


def available_apps(by_app):
	"""แอปที่ผู้ใช้เปิดได้ (มีอย่างน้อย 1 หมวด)"""
	return [dict(config) for config in APPS if by_app[config["key"]]]


def app_modules(by_app):
	"""หมวดของทุกแอปเรียงตาม APPS (หน้า Desktop / Dock ของแอป ConsERP ที่ติดตั้งตัวเดียว)"""
	modules = []
	for config in APPS:
		for section in by_app[config["key"]]:
			modules.append({"app": config["key"], "section": section, "url": f"{config['url']}/{section}"})
	return modules


# ไอคอนแอปในหน้า Desktop ของ desk (Desktop Icon ชนิด App ของ consbiz) → แอปที่ต้องมีหมวดอย่างน้อย 1 หมวด
# Frappe ตรวจไอคอนชนิด App ด้วย has_permission ของ add_to_apps_screen (สิทธิ์ ERPNext) เท่านั้น
DESKTOP_ICON_APPS = {"ConsERP": ("office", "site", "self"), "ConsOffice": ("office",)}


def hide_desktop_icons(bootinfo):
	"""boot_session: ไม่แสดงไอคอน ConsERP / ConsOffice เมื่อผู้ใช้ไม่มีหมวดที่เปิดได้ (ไม่มีสิทธิ์ = ไม่เห็น)"""
	icons = bootinfo.get("desktop_icons")
	if not icons:
		return
	cache = {}

	def has_sections(app):
		if app not in cache:
			cache[app] = bool(APP_SECTIONS[app]())
		return cache[app]

	bootinfo.desktop_icons = [
		icon
		for icon in icons
		if icon.get("app") != "consbiz"
		or icon.get("label") not in DESKTOP_ICON_APPS
		or any(has_sections(app) for app in DESKTOP_ICON_APPS[icon["label"]])
	]


def add_apps(boot, current):
	from consbiz.site_docs import doc_permissions

	by_app = sections_by_app(current)
	boot["docs"] = doc_permissions()
	boot["can"]["settings"] = app_settings.can_manage()
	# หัวข้อ "ค่าแรงคนงาน" ของหน้าตั้งค่า (บัญชี/ฝ่ายบริหาร ไม่ต้องเป็น System Manager)
	boot["can"]["labour_settings"] = bool(frappe.has_permission("Labour Settings", "read"))
	# ตัวกรองโครงการของออฟฟิศ: อ่าน Project ไม่ได้ = ไม่แสดงปุ่ม (get_projects คืนรายการว่าง)
	boot["can"]["project"] = readable("Project")
	boot["apps"] = available_apps(by_app)
	boot["modules"] = app_modules(by_app)


PROFILE_FIELDS = (
	"first_name",
	"middle_name",
	"last_name",
	"email",
	"username",
	"language",
	"time_zone",
	"gender",
	"birth_date",
	"phone",
	"mobile_no",
	"location",
	"interest",
	"bio",
)


@frappe.whitelist()
def get_my_profile():
	"""ข้อมูลส่วนตัวของผู้ใช้ที่ล็อกอิน (popup จาก avatar) ไม่รับชื่อผู้ใช้จากภายนอก จึงอ่านได้แค่ของตัวเอง"""
	profile = frappe.db.get_value("User", frappe.session.user, PROFILE_FIELDS, as_dict=True)
	if profile.language:
		profile.language = (
			frappe.db.get_value("Language", profile.language, "language_name") or profile.language
		)
	return profile


@frappe.whitelist(methods=["POST"])
def update_my_profile(first_name, middle_name=None, last_name=None):
	"""แก้ชื่อของผู้ใช้ที่ล็อกอิน (avatar > ตั้งค่า > ข้อมูลส่วนตัว) แก้ได้เฉพาะของตัวเองและเฉพาะช่องชื่อ
	รหัสผ่านเปลี่ยนผ่าน frappe.core.doctype.user.user.update_password (ตรวจรหัสเดิม + ความยาก) ไม่ผ่านที่นี่"""
	if frappe.session.user == "Guest":
		frappe.throw(_("กรุณาเข้าสู่ระบบ"), frappe.PermissionError)
	first_name = (first_name or "").strip()
	if not first_name:
		frappe.throw(_("กรุณากรอกชื่อ"))
	user = frappe.get_doc("User", frappe.session.user)
	user.first_name = first_name
	user.middle_name = (middle_name or "").strip()
	user.last_name = (last_name or "").strip()
	# User เขียนได้เฉพาะ System Manager ตามสิทธิ์ปกติ ผู้ใช้แก้ชื่อตัวเองได้ (เหมือนหน้า Settings ของ Frappe)
	user.save(ignore_permissions=True)
	return {"full_name": user.full_name}


def office_boot_data():
	"""เดิมเป็น boot ของ bundle ออฟฟิศ รวมเข้า ConsERP แล้ว (2026-11-17) คงชื่อไว้ให้ที่เรียกเดิม"""
	return boot_data()


def add_office_boot(boot, sections):
	"""ข้อมูลตั้งต้นของหมวดออฟฟิศ (จัดซื้อ ขาย บัญชี บุคคล BOQ สารบรรณ ผู้รับเหมา คนงาน ข้อมูลหลัก)"""
	boot.update(
		{
			# ตัวเลือกบริษัท (กรองรายการ/ตัวเลข + บริษัทของเอกสารใหม่) เฉพาะบริษัทที่ผู้ใช้มีสิทธิ์
			# (พนักงานที่อ่าน Company ไม่ได้ยังเปิด Home / อนุมัติได้)
			"companies": frappe.get_list(
				"Company", fields=["name", "abbr", "company_logo"], order_by="name asc", limit_page_length=0
			)
			if readable("Company")
			else [],
			"default_company": frappe.defaults.get_user_default("Company"),
		}
	)
	from consbiz import hr_payroll

	boot["can"]["payroll"] = "hr" in sections and hr_payroll.can_manage()
	boot["can"].update(labour_permissions())
	from consbiz import hr_docs

	# สัญญาจ้าง / 50 ทวิ พนักงาน (เมนูในหมวดบุคคล) ตามสิทธิ์ของ DocType
	boot["hr_docs"] = hr_docs.boot_permissions() if "hr" in sections else {}
	from consbiz import saraban

	boot["saraban"] = saraban.boot_permissions()
	from consbiz import subcontract_app

	boot["subcontract"] = subcontract_app.boot_permissions()
	from consbiz import retention_app

	# เงินประกันผลงาน: หมวดบัญชี (2 ฝั่ง) + เมนูในหมวดขาย (ฝั่งรับ) / จัดซื้อ (ฝั่งจ่าย)
	boot["retention"] = retention_app.boot_permissions()
	from consbiz import accounting_app

	# รับ/จ่ายชำระ หนังสือรับรองหัก ณ ที่จ่าย ภาษีซื้อ-ขาย รายงานภาษี (เมนูในหมวดบัญชี + ปุ่มรับ/จ่ายชำระในหน้าใบแจ้งหนี้)
	boot["accounting"] = accounting_app.boot_permissions()
	boot["accounting"]["expense_advances"] = readable("Employee Advance")
	from consbiz import master_data

	boot["master"] = master_data.boot_permissions()


def boot_data():
	from consbiz.self_service import approve_rights

	boot = store_app.boot_data()
	can_work = {doctype: bool(frappe.has_permission(doctype, "read")) for doctype in WORK_DOCTYPES}
	boot["can"].update(
		{
			"daily_report": bool(frappe.has_permission("Daily Report", "create")),
			"daily_request": bool(frappe.has_permission("Daily Request", "create")),
			"view_daily_report": can_work["Daily Report"],
			"view_daily_request": can_work["Daily Request"],
			"inspection": can_work["Inspection Request"],
			"punch_list": can_work["Punch List"],
			"finance": can_view_finance(),
			"create_inspection": bool(frappe.has_permission("Inspection Request", "create")),
			"create_punch_list": bool(frappe.has_permission("Punch List", "create")),
		}
	)
	# แผนตัดเหล็ก (consbiz/bar_cut_app.py)
	from consbiz import bar_cut_app

	boot["can"].update(bar_cut_app.boot_permissions())
	# แผนงาน: เมนูภาพรวม/แผนงาน/Look-ahead/เอกสาร (ไม่มีสิทธิ์ = เห็นแค่ทรัพยากร)
	boot["can"]["view_plan"] = readable("Construction Management")
	# ConsERP = หน้างาน + ออฟฟิศ ใน bundle เดียว (www/site.html, 2026-11-17) หมวดของทั้งสองแอปอยู่ใน boot เดียว
	sections = site_sections(boot["can"])
	office = office_sections()
	add_office_boot(boot, office)
	# อนุมัติ: หมวดของกลุ่มพนักงานที่อยู่ใน bundle นี้ (shared/approvals/section.js)
	staff = self_sections()
	boot["can"].update(approve_rights())
	boot["sections"] = sections + office + [s for s in staff if s == "approve"]
	add_apps(boot, {"site": sections, "office": office, "self": staff})
	boot["desk"] = boot["desk"] or any(can_work.values()) or bool(office)
	# เมนู ⋯ > ทำซ้ำ ของหัวฟอร์ม (consbiz/form_actions.py)
	from consbiz import form_actions

	boot["duplicate"] = form_actions.duplicable()
	boot["home_shortcuts"] = home_shortcuts()
	return boot


# ---------------------------------------------------------------- ทางลัดบน Home มือถือ (shared/mobile/home.js)

HOME_SHORTCUTS_KEY = "consbiz_home_shortcuts"
MAX_HOME_SHORTCUTS = 4


def home_shortcuts():
	"""ทางลัดที่ผู้ใช้เลือกไว้ (None = ยังไม่เคยเลือก หน้าเว็บใช้ค่าเริ่มต้น) สิทธิ์ของแต่ละหน้าตรวจตอนแสดงและตอนเปิด"""
	saved = frappe.defaults.get_user_default(HOME_SHORTCUTS_KEY)
	return frappe.parse_json(saved) if saved else None


@frappe.whitelist(methods=["POST"])
def save_home_shortcuts(keys=None):
	"""เก็บทางลัดของผู้ใช้ที่ล็อกอิน keys ว่าง = กลับเป็นค่าเริ่มต้น"""
	if frappe.session.user == "Guest":
		frappe.throw(_("กรุณาเข้าสู่ระบบ"), frappe.PermissionError)
	keys = frappe.parse_json(keys) if keys else None
	if keys is None:
		frappe.defaults.clear_user_default(HOME_SHORTCUTS_KEY)
		return None
	valid = isinstance(keys, list) and all(
		isinstance(key, str) and re.fullmatch(r"[a-z]+/[a-z0-9_-]{1,40}", key) for key in keys
	)
	if not valid or len(keys) > MAX_HOME_SHORTCUTS or len(set(keys)) != len(keys):
		frappe.throw(_("ทางลัดไม่ถูกต้อง"))
	frappe.defaults.set_user_default(HOME_SHORTCUTS_KEY, json.dumps(keys))
	return keys


def check_project(project):
	info = store_app.check_project(project)
	return info, construction_management_of(project)


def readable(doctype):
	return bool(frappe.has_permission(doctype, "read"))


# เอกสารที่หน้าในแอปผูกกับโครงการ (ตรงกับ APP_PAGES ที่ project = true ใน shared/notifications.js)
PROJECT_PAGE_DOCTYPES = (
	"Daily Report",
	"Daily Request",
	"Variation Order",
	"Extension of Time",
	"Inspection Request",
	"Punch List",
	"Concrete Usage",
	"Equipment Borrowing",
)


@frappe.whitelist()
def get_doc_project(doctype, name):
	"""โครงการของเอกสาร ให้แอปสลับไปโครงการนั้นก่อนเปิด (กดการแจ้งเตือน)
	None = แอปเลือกโครงการนั้นไม่ได้ (ไม่อยู่ในรายการของ get_projects) ให้เปิดระบบเต็มแทน"""
	if doctype not in PROJECT_PAGE_DOCTYPES:
		frappe.throw(_("ไม่รองรับ {0}").format(doctype))
	frappe.has_permission(doctype, "read", name, throw=True)
	project = frappe.db.get_value(doctype, name, "project")
	if not project:
		return None
	names = frappe.get_list("Project", filters={"name": project, "status": "Open"}, pluck="name", limit_page_length=1)
	return names[0] if names else None


# ---------------------------------------------------------------- ค้นหาทั้งระบบ (ปุ่มค้นหาบนแถบบน, Ctrl/⌘ + G)
# เอกสารที่ค้นหาได้ เรียงตามลำดับกลุ่มที่แสดง ค้นจากเลขที่และ title_field ของแต่ละ doctype
# เพิ่ม doctype ที่นี่ได้เลย เปิดผลลัพธ์ด้วย open_document() ใน shared/notifications.js (ไม่มีหน้าในแอป = เปิดระบบเต็ม)
GLOBAL_SEARCH_DOCTYPES = (
	("Project Todo", "งานที่มอบหมาย"),
	("Daily Report", "รายงานประจำวัน"),
	("Daily Request", "ขออนุมัติล่วงหน้า"),
	("Inspection Request", "ใบขอตรวจงาน"),
	("Punch List", "Punch List"),
	("Concrete Usage", "เทคอนกรีต"),
	("Variation Order", "งานเพิ่ม-ลด (VO)"),
	("Extension of Time", "ขยายเวลา (EOT)"),
	("BOQ", "BOQ"),
	("Material Request", "ใบขอซื้อ"),
	("Purchase Order", "ใบสั่งซื้อ"),
	("Purchase Receipt", "ใบรับของ"),
	("Purchase Invoice", "ใบแจ้งหนี้ซื้อ"),
	("Quotation", "ใบเสนอราคา"),
	("Sales Order", "ใบสั่งขาย"),
	("Sales Invoice", "ใบแจ้งหนี้ขาย"),
	("Subcontract Claim", "ใบเบิกงวดผู้รับเหมา"),
	("Equipment Borrowing", "ยืมเครื่องมือ"),
	("Leave Application", "ใบลา"),
	("Employee Advance", "เงินทดรองจ่าย"),
	("Expense Claim", "เบิกค่าใช้จ่าย"),
)
GLOBAL_SEARCH_LIMIT = 5


@frappe.whitelist()
def global_search(txt):
	"""เอกสารที่เลขที่หรือชื่อเรื่องมีคำค้น เฉพาะ doctype ที่ผู้ใช้อ่านได้ (get_list ตรวจสิทธิ์รายใบให้)
	คืน [{doctype, label, rows: [{name, title, project, docstatus}]}] กลุ่มละไม่เกิน GLOBAL_SEARCH_LIMIT ใบ ใบที่แก้ล่าสุดก่อน"""
	txt = (txt or "").strip()
	if len(txt) < 2:
		return []
	like = f"%{txt}%"
	groups = []
	for doctype, label in GLOBAL_SEARCH_DOCTYPES:
		if not frappe.db.exists("DocType", doctype) or not readable(doctype):
			continue
		meta = frappe.get_meta(doctype)
		title = meta.title_field if meta.title_field and meta.has_field(meta.title_field) else None
		fields = ["name", "docstatus"]
		or_filters = [["name", "like", like]]
		if title:
			fields.append(f"`{title}` as title")
			or_filters.append([title, "like", like])
		if meta.has_field("project"):
			fields.append("project")
		rows = frappe.get_list(
			doctype,
			fields=fields,
			or_filters=or_filters,
			order_by="modified desc",
			limit_page_length=GLOBAL_SEARCH_LIMIT,
		)
		if rows:
			groups.append({"doctype": doctype, "label": label, "rows": rows})
	return groups


# ---------------------------------------------------------------- หน้าหลักของหมวดควบคุมงาน


@frappe.whitelist()
def get_work_summary(project):
	info, cm = check_project(project)
	day = getdate(nowdate())
	result = {
		"project": project,
		"project_name": info.project_name,
		"construction_management": cm,
		"progress": None,
		"curve": [],
		"late_tasks": [],
		"late_count": 0,
		"categories": [],
		"reports_today": 0,
		"report_drafts": 0,
		"reports_sent_today": 0,
		"last_draft": None,
		"requests_pending": 0,
		"requests_ready": [],
		"inspections_pending": 0,
		"inspections_failed": 0,
		"punch_open": 0,
	}
	if not cm:
		return result

	if frappe.has_permission("Construction Management", "read", cm):
		result.update(plan_status(cm, day))

	if readable("Daily Report"):
		todays = frappe.get_list(
			"Daily Report",
			filters={"construction_management": cm, "date": day, "docstatus": ("<", 2)},
			pluck="docstatus",
			limit_page_length=0,
		)
		result["reports_today"] = len(todays)
		result["reports_sent_today"] = sum(1 for docstatus in todays if docstatus == 1)
		drafts = frappe.get_list(
			"Daily Report",
			filters={"construction_management": cm, "docstatus": 0},
			fields=["name", "date"],
			order_by="date desc, creation desc",
			limit_page_length=0,
		)
		result["report_drafts"] = len(drafts)
		result["last_draft"] = drafts[0] if drafts else None
	if readable("Daily Request"):
		# Daily Request: docstatus 0 = ร่าง (Draft) / รออนุมัติ (Pending) / ไม่อนุมัติ (Rejected), Submit = อนุมัติ
		result["requests_pending"] = len(
			frappe.get_list(
				"Daily Request",
				filters={"construction_management": cm, "docstatus": 0, "status": "Pending"},
				pluck="name",
				limit_page_length=0,
			)
		)
		# อนุมัติแล้ว ยังไม่มี Daily Report (Daily Request สร้าง Daily Report ต่อได้ 1 ฉบับ)
		result["requests_ready"] = row_social.get_list(
			"Daily Request",
			filters={"construction_management": cm, "docstatus": 1, "status": "Approved"},
			fields=["name", "date", "requested_by", "planned_progress", "expected_progress", "modified"],
			order_by="date asc",
			limit_page_length=5,
		)
	if readable("Inspection Request"):
		for row in frappe.get_list(
			"Inspection Request",
			filters={"construction_management": cm, "docstatus": 1, "result": ("in", ("Pending", "Failed"))},
			fields=["result"],
			limit_page_length=0,
		):
			key = "inspections_pending" if row.result == "Pending" else "inspections_failed"
			result[key] += 1
	if readable("Punch List"):
		result["punch_open"] = sum(
			cint(v)
			for v in frappe.get_list(
				"Punch List",
				filters={"construction_management": cm, "docstatus": 1, "status": "Open"},
				pluck="open_items",
				limit_page_length=0,
			)
		)
	return result


def plan_status(cm, day):
	"""% แผน/จริง ณ วันนี้ และงานที่ช้ากว่าแผน (ชุดเดียวกับ Tab ภาพรวมของ CM)"""
	from consbiz.consbiz.doctype.construction_management.construction_management import (
		actual_progress_at,
		target_progress,
	)
	from consbiz.consbiz.doctype.construction_management.dashboard import (
		category_progress,
		late_tasks,
		progress_curve,
	)
	from consbiz.consbiz.doctype.construction_management.delay import analyse

	doc = frappe.get_doc("Construction Management", cm)
	delay = analyse(doc, day)
	plan, basis = target_progress(doc, day)
	late = late_tasks(delay["tasks"])
	return {
		"curve": progress_curve(doc, day),
		"progress": {
			"plan": flt(plan, 2),
			"actual": flt(actual_progress_at(doc, day)[1], 2),
			"basis": basis,
			"finish_date": doc.revised_finish_date or doc.finish_date,
		},
		"categories": category_progress(doc, day),
		"late_count": len(late),
		"late_tasks": late,
	}


# ---------------------------------------------------------------- รายการเอกสาร


EMPLOYER_STATUS = {
	"Pending": ("รออนุมัติ", "amber"),
	"Approved": ("อนุมัติแล้ว", "green"),
	"Rejected": ("ไม่อนุมัติ", "rose"),
}
# สถานะของแต่ละชนิด → (ป้าย, tone ของแอป)
STATUS_LABELS = {
	"Daily Request": {
		"Draft": ("ร่าง", "gray"),
		"Pending": ("รออนุมัติ", "amber"),
		"Approved": ("อนุมัติแล้ว", "blue"),
		"Completed": ("ทำรายงานแล้ว", "green"),
		"Rejected": ("ไม่อนุมัติ", "rose"),
	},
	"Inspection Request": {
		"Pending": ("รอตรวจ", "amber"),
		"Passed": ("ผ่าน", "green"),
		"Passed with Comments": ("ผ่าน (มีข้อแนะนำ)", "teal"),
		"Failed": ("ไม่ผ่าน", "rose"),
	},
	"Punch List": {
		"Open": ("ยังแก้ไม่ครบ", "amber"),
		"Closed": ("ปิดแล้ว", "green"),
	},
	"Variation Order": EMPLOYER_STATUS,
	"Extension of Time": EMPLOYER_STATUS,
}


# สถานะมีความหมายตั้งแต่ Draft (Daily Request: docstatus 0 = ร่าง / รออนุมัติ / ไม่อนุมัติ)
DRAFT_HAS_STATUS = ("Daily Request",)


def with_status(doctype, rows, status_field=None):
	labels = STATUS_LABELS.get(doctype, {})
	for row in rows:
		if cint(row.docstatus) == 0 and doctype not in DRAFT_HAS_STATUS:
			label, tone = "ร่าง", "gray"
		else:
			label, tone = labels.get(row.get(status_field) if status_field else None, ("ส่งแล้ว", "green"))
		row.status_label, row.status_tone = _(label), tone
	return rows


# ชนิดเอกสารที่แสดงเป็นรายการ -> (ช่องของรายการ, ช่องสถานะ, ช่องวันที่ที่ใช้เรียง)
DOCUMENT_LISTS = {
	"Variation Order": (("title", "reference_no", "date", "extension_days", "employer_status"), "employer_status", "date"),
	"Extension of Time": (
		("title", "cause", "date", "requested_days", "approved_days", "revised_finish_date", "employer_status"),
		"employer_status",
		"date",
	),
	"Inspection Request": (
		("title", "wbs", "item_name", "location", "request_date", "inspection_date", "inspector", "result"),
		"result",
		"request_date",
	),
	"Punch List": (("title", "date", "status", "open_items", "inspection_request"), "status", "date"),
	"Daily Report": (("date", "supervisor_name", "today_progress", "cumulative_progress"), None, "date"),
	"Daily Request": (("date", "requested_by", "status"), "status", "date"),
	"Construction Baseline": (("title", "baseline_date"), None, "baseline_date"),
}


def document_rows(cm, doctype):
	"""รายการเอกสารของแผนงาน ล่าสุดก่อน มูลค่างานเพิ่ม-ลดเฉพาะผู้ที่เห็นงบต้นทุน (เกณฑ์เดียวกับเมนูการเงิน)"""
	fields, status_field, date_field = DOCUMENT_LISTS[doctype]
	fields = ["name", "docstatus", "modified", *fields]
	if doctype == "Variation Order" and can_view_finance():
		fields.append("net_amount")
	rows = row_social.get_list(
		doctype,
		filters={"construction_management": cm, "docstatus": ("<", 2)},
		fields=fields,
		order_by=f"{date_field} desc, creation desc",
		limit_page_length=LIST_LIMIT,
	)
	return with_status(doctype, rows, status_field) if frappe.get_meta(doctype).is_submittable else rows


@frappe.whitelist()
def get_pm_document_rows(project, doctype):
	"""tab ของเมนูเอกสาร (หมวดโครงการ) 1 tab = 1 ชนิดเอกสาร"""
	if doctype not in DOCUMENT_LISTS:
		frappe.throw(_("ไม่รองรับเอกสารชนิดนี้"), frappe.PermissionError)
	_info, cm = check_project(project)
	if not cm or not readable(doctype):
		return []
	return document_rows(cm, doctype)


@frappe.whitelist()
def get_inspections(project, kind="inspection"):
	"""kind = inspection (Inspection Request) / punch (Punch List) ล่าสุดก่อน"""
	_info, cm = check_project(project)
	doctype = "Punch List" if kind == "punch" else "Inspection Request"
	if not cm or not readable(doctype):
		return []
	return document_rows(cm, doctype)


# ---------------------------------------------------------------- ปฏิทินรายงานประจำวัน


@frappe.whitelist()
def get_calendar(project, month):
	"""Daily Report / Daily Request รายวันของเดือน (ชุดเดียวกับปฏิทินหน้างานใน Tab ภาพรวมของ CM)"""
	from consbiz.consbiz.doctype.construction_management.dashboard import get_site_calendar

	_info, cm = check_project(project)
	if not cm:
		return None
	data = get_site_calendar(cm, month)
	with_status("Daily Report", data["reports"])
	with_status("Daily Request", data["requests"], "status")
	for row in data["reports"] + data["requests"]:
		row.owner_name = frappe.utils.get_fullname(row.owner)
	data["construction_management"] = cm
	return data


REPORT_KINDS = {"dr": "Daily Report", "drq": "Daily Request"}
REPORT_LIST_FIELDS = {
	"Daily Report": ("today_progress", "cumulative_progress", "weather", "problems"),
	"Daily Request": ("status", "expected_progress", "requested_by"),
}
# ไฟล์เดียวสร้างในคำขอเดียว ต้องเสร็จก่อน web worker หมดเวลา
BULK_PRINT_LIMIT = 50


def bulk_print_limit():
	from frappe.utils.print_format import get_max_bulk_print_docs

	return min(BULK_PRINT_LIMIT, get_max_bulk_print_docs())


@frappe.whitelist()
def get_report_list(project, kind):
	"""ตารางรายงานประจำวัน / ขออนุมัติปฏิบัติงานของโครงการ (ครบทุกฉบับ แอปแบ่งหน้าและกรองในเครื่อง)"""
	_info, cm = check_project(project)
	if not cm:
		return None
	doctype = REPORT_KINDS.get(kind)
	if not doctype:
		frappe.throw(_("ไม่รองรับ {0}").format(kind))
	rows = []
	if readable(doctype):
		rows = row_social.get_list(
			doctype,
			filters={"construction_management": cm, "docstatus": ("<", 2)},
			fields=["name", "date", "docstatus", "owner", "modified", *REPORT_LIST_FIELDS[doctype]],
			order_by="date desc, creation desc",
			limit_page_length=0,
		)
	with_status(doctype, rows, "status" if doctype == "Daily Request" else None)
	for row in rows:
		row.owner_name = frappe.utils.get_fullname(row.owner)
	return {
		"rows": rows,
		"can_print_draft": bool(cint(frappe.db.get_single_value("Print Settings", "allow_print_for_draft"))),
		"print_limit": bulk_print_limit(),
	}


@frappe.whitelist()
def reports_pdf(doctype, names):
	"""รวมเอกสารหลายฉบับเป็น PDF ไฟล์เดียว ใช้ Print Format และตัวสร้าง PDF ชุดเดียวกับ pdf_url
	(download_multi_pdf ของ Frappe ไม่รับตัวสร้าง PDF จึงไม่ตรงกับปุ่มพิมพ์ทีละฉบับ)"""
	from io import BytesIO

	from frappe.utils.print_format import validate_print_permission
	from pypdf import PdfWriter

	from consbiz.consbiz.doctype.construction_management.print_pdf import render_pdf
	from consbiz.print_settings import HTML_FORMATS, standalone_html

	check_doctype(doctype)
	names = frappe.parse_json(names)
	if not isinstance(names, list) or not names:
		frappe.throw(_("กรุณาเลือกเอกสาร"))
	limit = bulk_print_limit()
	if len(names) > limit:
		frappe.throw(_("พิมพ์ได้ครั้งละไม่เกิน {0} รายการ").format(limit))
	print_format, generator = print_options(doctype)
	writer = PdfWriter()
	for name in names:
		doc = frappe.get_doc(doctype, name)
		validate_print_permission(doc)
		if print_format in HTML_FORMATS:  # แบ่งหน้าเองด้วย paginate.js: ทางเดียวกับ site_docs.html_format_pdf
			writer.append(BytesIO(render_pdf(standalone_html(doctype, name, print_format), 210, 297, 0)))
			continue
		frappe.get_print(
			doctype, name, print_format, doc=doc, as_pdf=True, output=writer, pdf_generator=generator
		)
	frappe.local.response.filename = f"{doctype.replace(' ', '-')}.pdf"
	output = BytesIO()
	writer.write(output)
	frappe.local.response.filecontent = output.getvalue()
	frappe.local.response.type = "pdf"


# ---------------------------------------------------------------- ฟอร์มรายงาน / ขออนุมัติ (กรอกในแอป)

# ช่องที่แอปแก้ได้ (ที่เหลือระบบคำนวณใน validate ของเอกสาร)
FORM_FIELDS = {
	"Daily Report": (
		"date",
		"weather",
		"has_weather_impact",
		"weather_lost_hours",
		"weather_impact",
		"supervisor_name",
		"problems",
		"remarks",
		"daily_request",
	),
	"Daily Request": (
		"date",
		"requested_by",
		"approver",
		"start_time",
		"end_time",
		"materials",
		"safety_measures",
		"remarks",
	),
}
ITEM_FIELDS = {
	"Daily Report": ("wbs", "qty", "percent", "location", "remarks"),
	"Daily Request": ("wbs", "qty", "percent", "location", "remarks"),
}
# ค่าที่แสดงอย่างเดียว (คำนวณแล้ว)
VIEW_FIELDS = {
	"Daily Report": (
		"today_progress",
		"cumulative_progress",
		"baseline_progress",
		"progress_variance",
		"plan_basis",
	),
	"Daily Request": (
		"status",
		"approver_name",
		"approved_by",
		"approved_on",
		"rejection_reason",
		"planned_progress",
		"current_progress",
		"expected_progress",
		"baseline_progress",
		"progress_variance",
		"plan_basis",
	),
}
ROW_VIEW_FIELDS = (
	"item_name",
	"uom",
	"group_path",
	"boq_qty",
	"previous_qty",
	"previous_percent",
	"remaining_qty",
)


def print_options(doctype):
	"""Print Format ชื่อเดียวกับ DocType และตัวสร้าง PDF แบบปุ่ม PDF ของหน้าพิมพ์ในระบบเต็ม
	(ของ Print Format ถ้าตั้งไว้ ไม่งั้นของ Print Settings) แบบที่ตั้งในแอป (print_settings, เช่น ตั้งค่าจัดซื้อ) มาก่อน"""
	from consbiz.print_settings import chosen_format

	print_format = chosen_format(doctype) or (doctype if frappe.db.exists("Print Format", doctype) else None)
	generator = (
		(print_format and frappe.db.get_value("Print Format", print_format, "pdf_generator"))
		or frappe.db.get_single_value("Print Settings", "pdf_generator")
		or "wkhtmltopdf"
	)
	return print_format, generator


def pdf_url(doctype, name):
	from urllib.parse import urlencode

	print_format, generator = print_options(doctype)
	params = {"doctype": doctype, "name": name, "no_letterhead": 0, "pdf_generator": generator}
	if print_format:
		params["format"] = print_format
	return "/api/method/frappe.utils.print_format.download_pdf?" + urlencode(params)


def check_doctype(doctype):
	if doctype not in FORM_FIELDS:
		frappe.throw(_("ไม่รองรับ {0}").format(doctype))


def hhmmss(value):
	return store_app.hhmm(value) if value else None


def serialize(doc, defaults=None):
	"""เอกสารเป็น dict ของแอป ร่าง: เติมรายชื่อคน/เครื่องจักรตั้งต้นที่ยังไม่มี (จำนวน 0) ให้กรอกแค่จำนวน"""
	data = {"name": doc.name if not doc.is_new() else None, "docstatus": doc.docstatus}
	for field in FORM_FIELDS[doc.doctype] + VIEW_FIELDS[doc.doctype]:
		data[field] = doc.get(field)
	for field in ("start_time", "end_time"):
		if field in data:
			data[field] = hhmmss(data[field])
	data["items"] = [
		{field: row.get(field) for field in ITEM_FIELDS[doc.doctype] + ROW_VIEW_FIELDS + ("project_percent",)}
		for row in doc.items
	]
	labour = [{"role": r.role, "qty": cint(r.qty), "remarks": r.remarks} for r in doc.labour]
	equipment = [
		{"equipment": r.equipment, "qty": cint(r.qty), "hours": flt(r.hours), "remarks": r.remarks}
		for r in doc.equipment
	]
	if doc.docstatus == 0 and defaults:
		have = {r["role"] for r in labour}
		labour += [{"role": role, "qty": 0} for role in defaults["labour"] if role not in have]
		have = {r["equipment"] for r in equipment}
		equipment += [{"equipment": e, "qty": 0, "hours": 0} for e in defaults["equipment"] if e not in have]
	data["labour"], data["equipment"] = labour, equipment
	# งานย่อยของแต่ละงาน (ชื่อ, STA, ปริมาณ) + ชื่อย่อของงานจากแผน (abbr) ใช้ในข้อความรายงานไลน์
	data["details"] = [
		{f: r.get(f) for f in ("wbs", "key", "detail", "qty", "uom", "remarks")} for r in doc.get("details") or []
	]
	abbrs = frappe.get_all(
		"Construction Management Task",
		filters={"parent": doc.construction_management, "abbr": ("is", "set")},
		fields=["wbs", "abbr"],
	)
	data["abbrs"] = {r.wbs: r.abbr for r in abbrs}
	if doc.doctype == "Daily Report":
		data["weather_periods"] = [
			{
				"start_time": store_app.hhmm(r.start_time),
				"end_time": store_app.hhmm(r.end_time),
			}
			for r in doc.get("weather_periods") or []
		]
	if doc.doctype == "Daily Report":
		data["photos"] = [
			{"image": r.image, "wbs": r.wbs, "detail_key": r.detail_key, "caption": r.caption}
			for r in doc.get("photos") or []
		]
	return data


def legacy_photos(doc):
	"""รูปที่แนบกับเอกสารเป็นไฟล์ลอย (จากระบบเต็ม) ที่ยังไม่อยู่ในตารางรูปถ่าย"""
	used = {r.image for r in doc.get("photos") or []}
	files = frappe.get_all(
		"File",
		filters={
			"attached_to_doctype": doc.doctype,
			"attached_to_name": doc.name,
			"file_type": ("in", ("JPG", "JPEG", "PNG", "GIF", "WEBP")),
		},
		fields=["file_name", "file_url"],
		order_by="creation asc",
	)
	return [{"image": f.file_url, "caption": f.file_name} for f in files if f.file_url not in used]


def get_approvers():
	"""ผู้ที่อนุมัติ Daily Request ได้ (สิทธิ์ Submit) ต้องตรงกับ DailyRequest.validate_approver"""
	from frappe.permissions import get_doctype_roles

	roles = [r for r in get_doctype_roles("Daily Request", "submit") if r not in ("Administrator", "All")]
	if not roles:
		return []
	users = frappe.get_all("Has Role", filters={"role": ("in", roles), "parenttype": "User"}, pluck="parent")
	return frappe.get_all(
		"User",
		filters={"name": ("in", list(set(users)) or [""]), "enabled": 1, "user_type": "System User"},
		fields=["name as value", "full_name as label"],
		order_by="full_name asc",
	)


def request_flags(doc):
	"""ปุ่มของ Daily Request: ส่งขออนุมัติ (ร่าง), อนุมัติ/ไม่อนุมัติ (ผู้อนุมัติ) และทำรายงานต่อ (อนุมัติแล้ว)"""
	from consbiz.consbiz.doctype.daily_request.daily_request import get_daily_report

	is_approver = frappe.session.user == doc.approver or "System Manager" in frappe.get_roles()
	report = get_daily_report(doc.name) if doc.docstatus == 1 else None
	return {
		"can_send": bool(doc.docstatus == 0 and doc.status == "Draft" and doc.has_permission("write")),
		"can_approve": bool(
			doc.docstatus == 0
			and doc.status == "Pending"
			and is_approver
			and frappe.has_permission(doc.doctype, "submit", doc)
		),
		"report": report,
		"can_make_report": bool(
			doc.docstatus == 1
			and doc.status == "Approved"
			and not report
			and frappe.has_permission("Daily Report", "create")
		),
	}


@frappe.whitelist()
def get_report_form(project, doctype, name=None, date=None, from_request=None, view=0):
	"""ข้อมูลของฟอร์มกรอกในแอป: เอกสาร (ใหม่ / ร่างเดิม / จากคำขอที่อนุมัติแล้ว) งานให้เลือก ผู้อนุมัติ ฯลฯ
	view = 1: ดูอย่างเดียว ไม่ต้องโหลดรายการงาน"""
	from consbiz.consbiz.doctype.daily_report.daily_report import (
		get_default_resources,
		get_same_day_documents,
		get_tasks,
	)

	check_doctype(doctype)
	_info, cm = check_project(project)
	if not cm:
		frappe.throw(_("โครงการนี้ยังไม่มีแผนงานก่อสร้าง"))

	if name:
		doc = frappe.get_doc(doctype, name)
		doc.check_permission("read")
		if doc.construction_management != cm:
			frappe.throw(_("{0} ไม่ใช่เอกสารของโครงการนี้").format(name))
	elif from_request:
		from consbiz.consbiz.doctype.daily_request.daily_request import make_daily_report

		frappe.has_permission("Daily Report", "create", throw=True)
		doc = make_daily_report(from_request)
		doc.date = doc.date or nowdate()
	else:
		frappe.has_permission(doctype, "create", throw=True)
		doc = frappe.new_doc(doctype)
		doc.construction_management = cm
		doc.date = getdate(date or nowdate())
		fullname = frappe.utils.get_fullname(frappe.session.user)
		if doctype == "Daily Report":
			doc.supervisor_name = fullname
		else:
			from consbiz.consbiz.doctype.daily_request.daily_request import get_last_approver

			doc.requested_by = fullname
			doc.approver = get_last_approver(cm)

	editable = doc.docstatus == 0 and (doc.is_new() or doc.has_permission("write"))
	result = {
		"doctype": doctype,
		"construction_management": cm,
		"doc": serialize(doc, get_default_resources(doctype, cm) if editable and not cint(view) else None),
		"editable": editable,
		"can_submit": bool(
			doctype == "Daily Report" and doc.docstatus == 0 and frappe.has_permission(doctype, "submit")
		),
		"owner_name": frappe.utils.get_fullname(doc.owner) if not doc.is_new() else None,
		"current_progress": flt(frappe.db.get_value("Construction Management", cm, "actual_progress")),
	}
	if not doc.is_new():
		result["pdf_url"] = pdf_url(doctype, doc.name)
		from consbiz.site_docs import print_html_of

		result["print_html"] = print_html_of(doctype)
		result["can_delete"] = store_app.can_delete(doc)
		if doctype == "Daily Report":
			result["extra_photos"] = legacy_photos(doc)
	if doctype == "Daily Request" and not doc.is_new():
		result.update(request_flags(doc))
	if cint(view):
		return result

	# ตำแหน่ง/เครื่องจักรจากข้อมูลหลัก (ไม่รวมที่ปิดใช้งาน) ให้เลือกในขั้นบุคลากร/เครื่องจักร
	result["resource_options"] = {
		"labour": frappe.get_all(
			"Labour Role", filters={"disabled": 0}, order_by="sort_order asc, creation asc", pluck="name"
		),
		"equipment": frappe.get_all(
			"Equipment Type", filters={"disabled": 0}, order_by="sort_order asc, creation asc", pluck="name"
		),
	}
	result["tasks"] = [
		{
			"wbs": t["wbs"],
			"item_name": t["item_name"],
			"group_path": t["group_path"],
			"uom": t["uom"],
			"quantity": flt(t["quantity"]),
			"weight": flt(t["weight"]),
			"previous_qty": flt(t["previous_qty"]),
			"previous_percent": flt(t["previous_percent"]),
			"in_plan": t["in_plan"],
		}
		for t in get_tasks(
			cm, doc.date, report=doc.name if doctype == "Daily Report" and not doc.is_new() else None
		)
	]
	result["weather_options"] = [
		o for o in (frappe.get_meta("Daily Report").get_field("weather").options or "").split("\n") if o
	]
	result["same_day"] = get_same_day_documents(cm, doc.date, exclude=None if doc.is_new() else doc.name)
	if doctype == "Daily Request":
		result["approvers"] = get_approvers()
	return result


@frappe.whitelist()
def last_crew(project, date):
	"""คนและเครื่องจักรจาก Daily Report ล่าสุดก่อนวันที่ระบุ (ปุ่ม "ใช้จำนวนของวันก่อน" ผู้ใช้กดเองเท่านั้น)"""
	_info, cm = check_project(project)
	if not cm or not readable("Daily Report"):
		return None
	last = frappe.get_list(
		"Daily Report",
		filters={"construction_management": cm, "date": ("<", getdate(date)), "docstatus": ("<", 2)},
		order_by="date desc, docstatus desc, creation desc",
		pluck="name",
		limit_page_length=1,
	)
	if not last:
		return None
	doc = frappe.get_doc("Daily Report", last[0])
	return {
		"name": doc.name,
		"date": doc.date,
		"labour": [{"role": r.role, "qty": cint(r.qty)} for r in doc.labour if cint(r.qty)],
		"equipment": [
			{"equipment": r.equipment, "qty": cint(r.qty), "hours": flt(r.hours)} for r in doc.equipment if cint(r.qty)
		],
	}


@frappe.whitelist(methods=["POST"])
def save_report(project, doctype, data, submit=0):
	"""บันทึกจากฟอร์มในแอป (ใหม่หรือร่างเดิม) Daily Report submit=1 = ส่งรายงาน
	Daily Request submit=1 = ส่งขออนุมัติ (ระบบมอบหมายให้ผู้อนุมัติ) submit=0 = บันทึกร่าง (status Draft)"""
	check_doctype(doctype)
	data = store_app.parse(data)
	_info, cm = check_project(project)
	if data.get("name"):
		doc = frappe.get_doc(doctype, data["name"])
		if doc.docstatus != 0:
			frappe.throw(_("{0} ส่งแล้ว แก้ไขไม่ได้").format(doc.name))
		if doc.construction_management != cm:
			frappe.throw(_("{0} ไม่ใช่เอกสารของโครงการนี้").format(doc.name))
	else:
		doc = frappe.new_doc(doctype)
		doc.construction_management = cm

	for field in FORM_FIELDS[doctype]:
		if field in data:
			doc.set(field, data[field] or None)
	doc.set(
		"items",
		[{f: row.get(f) for f in ITEM_FIELDS[doctype]} for row in data.get("items") or [] if row.get("wbs")],
	)
	# แถวที่ไม่ได้กรอกจำนวนถูกตัดใน validate ของเอกสาร (remove_empty_resources)
	doc.set(
		"labour",
		[
			{"role": r.get("role"), "qty": cint(r.get("qty")), "remarks": r.get("remarks")}
			for r in data.get("labour") or []
			if r.get("role")
		],
	)
	doc.set(
		"equipment",
		[
			{
				"equipment": r.get("equipment"),
				"qty": cint(r.get("qty")),
				"hours": flt(r.get("hours")),
				"remarks": r.get("remarks"),
			}
			for r in data.get("equipment") or []
			if r.get("equipment")
		],
	)
	doc.set(
		"details",
		[
			{
				"wbs": r.get("wbs"),
				"key": r.get("key"),
				"detail": r.get("detail"),
				"qty": flt(r.get("qty")),
				"uom": r.get("uom"),
				"remarks": r.get("remarks"),
			}
			for r in data.get("details") or []
		],
	)
	if doctype == "Daily Report":
		doc.set(
			"weather_periods",
			[
				{
					"start_time": r.get("start_time") or None,
					"end_time": r.get("end_time") or None,
				}
				for r in data.get("weather_periods") or []
				if r.get("start_time") or r.get("end_time")
			],
		)
		doc.set(
			"photos",
			[
				{
					"image": r.get("image"),
					"wbs": r.get("wbs") or None,
					"detail_key": r.get("detail_key") or None,
					"caption": r.get("caption"),
				}
				for r in data.get("photos") or []
				if r.get("image")
			],
		)
	if doctype == "Daily Request":
		doc.status = "Pending" if cint(submit) else "Draft"
	doc.save()
	if cint(submit) and doctype == "Daily Report":
		doc.submit()
	return {"name": doc.name, "docstatus": doc.docstatus, "status": doc.get("status")}


@frappe.whitelist(methods=["POST"])
def delete_report(doctype, name):
	check_doctype(doctype)
	store_app.delete_document(frappe.get_doc(doctype, name))


@frappe.whitelist(methods=["POST"])
def submit_report(name):
	doc = frappe.get_doc("Daily Report", name)
	doc.submit()
	return {"name": doc.name, "docstatus": doc.docstatus}


@frappe.whitelist(methods=["POST"])
def send_request(name):
	"""ส่งขออนุมัติคำขอที่บันทึกร่างไว้ (Draft -> Pending + มอบหมายผู้อนุมัติ)"""
	doc = frappe.get_doc("Daily Request", name)
	doc.check_permission("write")
	if doc.docstatus != 0 or doc.status != "Draft":
		frappe.throw(_("{0} ส่งขออนุมัติไปแล้ว").format(doc.name))
	doc.status = "Pending"
	doc.save()
	return {"name": doc.name, "status": doc.status}


@frappe.whitelist(methods=["POST"])
def approve_request(name):
	"""อนุมัติ = Submit (DailyRequest.before_submit ตรวจว่าเป็นผู้อนุมัติที่ระบุ)"""
	doc = frappe.get_doc("Daily Request", name)
	doc.submit()
	return {"name": doc.name, "status": doc.status}


@frappe.whitelist(methods=["POST"])
def reject_request(name, reason):
	from consbiz.consbiz.doctype.daily_request.daily_request import reject

	reject(name, reason)
	return {"name": name, "status": "Rejected"}


# ---------------------------------------------------------------- แผนงาน (ดูอย่างเดียว)


def plan_of(project):
	_info, cm = check_project(project)
	if not cm:
		return None
	frappe.has_permission("Construction Management", "read", cm, throw=True)
	return cm


@frappe.whitelist()
def get_pm_summary(project):
	"""ภาพรวม = Tab ภาพรวมของ CM (dashboard.get_dashboard)"""
	from consbiz.consbiz.doctype.construction_management.dashboard import MATERIAL_DUE_DAYS, get_dashboard

	info, cm = check_project(project)
	if not cm:
		return None
	data = get_dashboard(cm)
	data["project_name"] = info.project_name
	data["construction_management"] = cm
	data["can_edit_plan"] = bool(frappe.has_permission("Construction Management", "write", cm))
	data["can_view_vo"] = readable("Variation Order")
	data["can_view_eot"] = readable("Extension of Time")
	data["daily_reports"] = pm_daily_report_totals(project, data["date"])
	data["vo"] = pm_variation_totals(cm, data["show_values"])
	if data["materials"] is None:
		data["materials"] = {"days": MATERIAL_DUE_DAYS, "due": 0, "late": 0}
	return data


def pm_daily_report_totals(project, day):
	report = frappe.qb.DocType("Daily Report")
	return (
		frappe.qb.from_(report)
		.select(
			Count("*").as_("total"),
			Count(Case().when(report.date[day.replace(day=1) : day], 1)).as_("this_month"),
			Count(Case().when(report.date[add_days(day, -6) : day], 1)).as_("last_7_days"),
		)
		.where((report.project == project) & (report.docstatus != 2))
		.run(as_dict=True)[0]
	)


def pm_variation_totals(cm, show_values):
	order = frappe.qb.DocType("Variation Order")
	submitted = order.docstatus == 1
	query = (
		frappe.qb.from_(order)
		.select(
			Count("*").as_("count"),
			Count(Case().when(submitted & (order.employer_status == "Approved"), 1)).as_("approved"),
			Count(Case().when(submitted & (order.employer_status == "Pending"), 1)).as_("pending"),
			Count(Case().when(order.docstatus == 0, 1)).as_("draft"),
		)
		.where((order.construction_management == cm) & (order.docstatus != 2))
	)
	if show_values:
		query = query.select(Sum(order.net_amount).as_("net_amount"))
	totals = query.run(as_dict=True)[0]
	if show_values:
		totals["net_amount"] = flt(totals["net_amount"])
	return totals


@frappe.whitelist()
def get_plan(project):
	"""แถวของ Gantt: หัวข้อ + งานย่อย พร้อม % แผน (แผนปัจจุบัน) / % จริง ณ วันนี้ และงานวิกฤต
	หัวข้อรวมจากงานย่อยตามน้ำหนัก (weight) ชุดเดียวกับ % ความคืบหน้าโครงการ"""
	from consbiz.consbiz.doctype.construction_management.construction_management import total_float
	from consbiz.consbiz.doctype.construction_management.delay import (
		STATUS,
		actual_by_task,
		task_plan_percent,
		task_status,
	)

	cm = plan_of(project)
	if not cm:
		return None
	doc = frappe.get_doc("Construction Management", cm)
	day = getdate(nowdate())
	holidays = doc.get_holidays() if doc.use_working_days else set()
	actual = actual_by_task(doc.name, day)
	floats = total_float(doc.tasks, holidays)

	rows = []
	for row in doc.tasks:
		item = {
			"name": row.name,
			"wbs": row.wbs,
			"item_name": row.item_name,
			"indent": cint(row.indent),
			"is_group": cint(row.is_group),
			"start": row.start_date,
			"end": row.end_date,
			"baseline_start": row.baseline_start_date,
			"baseline_end": row.baseline_end_date,
			"weight": flt(row.weight),
			"uom": row.uom,
			"quantity": flt(row.quantity),
			"is_variation": cint(row.is_variation),
		}
		if not row.is_group and row.start_date and row.end_date:
			done = flt(actual.get(row.name, {}).get("percent"))
			plan = task_plan_percent(row, day, holidays, baseline=False)
			status = task_status(
				getdate(row.start_date), getdate(row.end_date), day, plan, done, row.name in actual
			)
			item.update(
				{
					"actual": flt(done, 2),
					"plan": flt(plan, 2),
					"status": status,
					"status_label": _(STATUS[status][0]),
					"critical": floats.get(row.name, 1) <= 0 and status != "done",
				}
			)
		rows.append(item)

	# หัวข้อ: วันเริ่ม-จบ และ % จากงานย่อยภายใต้หัวข้อ (แถวถัดไปที่ indent มากกว่า)
	for i, row in enumerate(rows):
		if not row["is_group"]:
			continue
		children = []
		for child in rows[i + 1 :]:
			if child["indent"] <= row["indent"]:
				break
			if not child["is_group"] and child.get("start"):
				children.append(child)
		weight = sum(c["weight"] for c in children)
		row["start"] = min((c["start"] for c in children), default=None)
		row["end"] = max((c["end"] for c in children), default=None)
		if weight:
			row["actual"] = flt(sum(c["actual"] * c["weight"] for c in children) / weight, 2)
			row["plan"] = flt(sum(c["plan"] * c["weight"] for c in children) / weight, 2)
	return {
		"construction_management": cm,
		"today": day,
		"start_date": doc.start_date,
		"finish_date": doc.finish_date,
		"revised_finish_date": doc.revised_finish_date,
		"holidays": sorted(holidays),
		"rows": rows,
		"can_edit_plan": bool(frappe.has_permission("Construction Management", "write", cm)),
	}


@frappe.whitelist()
def get_lookahead(project, date=None, weeks=3):
	from consbiz.consbiz.doctype.construction_management.lookahead import get_lookahead as lookahead

	cm = plan_of(project)
	if not cm:
		return None
	data = lookahead(cm, date=date, weeks=weeks, include_last_week=1)
	data["construction_management"] = cm
	return data


@frappe.whitelist()
def get_pm_documents(project):
	"""เอกสารโครงการแยกกลุ่ม (ชุดเดียวกับ Tab เอกสารโครงการของ CM)"""
	from consbiz.consbiz.doctype.construction_management.dashboard import get_documents

	cm = plan_of(project)
	if not cm:
		return None
	data = get_documents(cm)
	data["construction_management"] = cm
	return data


BOARD_TASK_FIELDS = ("name", "wbs", "item_name", "is_group", "indent", "start_date", "end_date", "duration", "plan_distribution")


@frappe.whitelist()
def get_resource_board(project):
	"""หมวดทรัพยากร: ข้อมูลรูปแบบเดียวกับ get_schedule_data แต่มีแค่รายการและวันที่
	ผู้ใช้อาจไม่มีสิทธิ์อ่านแผนงาน จึงใช้สิทธิ์เข้าหมวดแทน และไม่ส่งมูลค่างาน/น้ำหนัก"""
	from consbiz.consbiz.doctype.construction_management.construction_management import (
		get_holiday_dates,
		schedule_version,
	)
	from consbiz.consbiz.doctype.construction_management.resources import (
		material_plan_data,
		resource_plan_data,
	)

	_info, cm = check_project(project)
	if not cm:
		return None
	if "pm" not in site_sections():
		frappe.throw(_("ไม่มีสิทธิ์ดูทรัพยากร"), frappe.PermissionError)
	doc = frappe.get_doc("Construction Management", cm)
	return {
		"name": doc.name,
		"project": doc.project,
		"finish_date": doc.finish_date,
		"revised_finish_date": doc.revised_finish_date,
		"use_working_days": doc.use_working_days,
		"week_by_month": doc.week_by_month,
		"holidays": get_holiday_dates(doc.holiday_list),
		"modified": str(doc.modified),
		"version": schedule_version(doc.name),
		"can_write": False,
		# ฟอร์มขอซื้ออยู่หมวดจัดซื้อ (purchase) ต้องเปิดหมวดนั้นได้ด้วย
		"can_request": bool(
			frappe.has_permission("Material Request", "create") and frappe.has_permission("Material Request", "read")
		),
		"baselines": [],
		"active_baseline": None,
		"progress_entries": [],
		"tasks": [{field: row.get(field) for field in BOARD_TASK_FIELDS} for row in doc.tasks],
		"resource_plan": resource_plan_data(cm, ignore_permissions=True),
		"material_plan": material_plan_data(cm, ignore_permissions=True),
	}


@frappe.whitelist()
def get_project_finance(project, date=None):
	"""เมนูการเงิน = Tab การเงินของ CM (finance.get_finance) เฉพาะผู้ที่เห็นงบต้นทุน"""
	from consbiz.consbiz.doctype.construction_management.finance import get_finance

	if not can_view_finance():
		frappe.throw(_("ไม่มีสิทธิ์ดูข้อมูลการเงินของโครงการ"), frappe.PermissionError)
	cm = plan_of(project)
	if not cm:
		return None
	data = get_finance(cm, date)
	data["construction_management"] = cm
	return data
