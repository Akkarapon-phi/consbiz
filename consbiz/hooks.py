app_name = "consbiz"
app_title = "ConsBiz"
app_publisher = "Siricons"
app_description = "Construction Business ERP"
app_email = "info@siricons.com"
app_license = "mit"
app_logo_url = "/assets/consbiz/images/logo.png"

add_to_apps_screen = [
    {
        "name": "consbiz",
        "logo": "/assets/consbiz/images/logo.png",
        "title": "ConsBiz",
        "route": "/app/consbiz",
        # คนนอก (Website User เช่น ผู้รับเหมา) เข้า desk ไม่ได้: ไม่ให้ login พาไป /app/consbiz (ไปตาม role_home_page แทน)
        "has_permission": "erpnext.check_app_permission",
    }
]

# ของที่สร้างผ่านหน้าเว็บ ให้ตั้ง Module = ConsBiz แล้วรัน
# bench --site <site> export-fixtures --app consbiz
# (ไม่กรอง is_system_generated เพราะ Property Setter ที่ระบบสร้างแทนเรา เช่น default_print_format ก็ต้องตามไปด้วย)
fixtures = [
    {"doctype": "Custom Field", "filters": [["module", "=", "ConsBiz"]]},
    {"doctype": "Property Setter", "filters": [["module", "=", "ConsBiz"]]},
    {"doctype": "Client Script", "filters": [["module", "=", "ConsBiz"]]},
    {"doctype": "Print Format", "filters": [["module", "=", "ConsBiz"], ["standard", "=", "No"]]},
    {"doctype": "Report", "filters": [["name", "in", ["Salary Slip Report"]]]},
    # หน้าแรก (Workspace ConsBiz) มีแค่ตัวเรียก consbiz.render_home ใน public/js/home.js
    {"doctype": "Custom HTML Block", "filters": [["name", "in", ["ConsBiz Home"]]]},
    # ผู้บริหาร: อนุมัติเบิกเงินเดือนล่วงหน้าที่เกินวงเงิน (consbiz/self_advance.py)
    {"doctype": "Role", "filters": [["name", "in", ["Executive Approver"]]]},
]


app_include_css = "/assets/consbiz/css/style.css"
app_include_js = [
    "/assets/consbiz/js/utils.js",
    "/assets/consbiz/js/company_switcher.js",
    "/assets/consbiz/js/home.js",
    "/assets/consbiz/js/retention.js",
    "/assets/consbiz/js/transmittal.js"
]


# แอป ConsERP: ทุกหมวดอยู่ระดับเดียวกันใต้ /conserp/<หมวด> (PWA ตัวเดียว scope /conserp)
# หน้างาน + ออฟฟิศ = bundle เดียว (www/site.html, รวม 2026-11-17) Self Service แยก bundle (www/self.html)
# bundle self_app (www/self.html): Self Service ของพนักงานทุกคน (consbiz/self_service.py)
# อนุมัติ (/conserp/approve) อยู่ bundle หลัก (2026-12-25) เปิดจาก Home ไม่ต้องโหลดหน้าใหม่
_SELF_SECTIONS = ("self",)
website_route_rules = [
	# หน้าเข้าสู่ระบบในแอป (ต้องอยู่ก่อน /conserp/<path:app_path>)
	{"from_route": "/conserp/login", "to_route": "conserp_login"},
	# แอพพนักงาน (PWA แยก scope /staff, 2026-12-25) หน้าเดียวกับ /conserp/self
	{"from_route": "/staff/login", "to_route": "conserp_login"},
	{"from_route": "/staff/install", "to_route": "staff_install"},
	{"from_route": "/staff", "to_route": "self"},
	{"from_route": "/staff/<path:app_path>", "to_route": "self"},
	*(
		rule
		for section in _SELF_SECTIONS
		for rule in (
			{"from_route": f"/conserp/{section}", "to_route": "self"},
			{"from_route": f"/conserp/{section}/<path:app_path>", "to_route": "self"},
		)
	),
	# แอปผู้รับเหมาช่วง (คนนอก, www/contractor.html) แยกจาก ConsERP
	{"from_route": "/contractor/<path:app_path>", "to_route": "contractor"},
	{"from_route": "/conserp", "to_route": "site"},
	{"from_route": "/conserp/<path:app_path>", "to_route": "site"},
]


def _redirect(source, target):
	return {"source": source, "target": target, "redirect_http_status": 302, "forward_query_parameters": True}


# URL เดิมยังใช้ได้ (ข้อแรกที่ตรงชนะ เรียงเฉพาะเจาะจงก่อน)
# /office/... และ /conserp/office/... (ออฟฟิศเดิม: buy/sell, ภาพรวมเลิกใช้แล้ว)
# /site/sell, /site/buy/(po|pi) (เคยอยู่แอปหน้างาน), /site/..., /store/... (แอปสโตร์เดิม)
website_redirects = [
	_redirect(r"(?:conserp/)?office/buy(/.*)?", r"/conserp/purchase\1"),
	_redirect(r"(?:conserp/)?office/sell(/.*)?", r"/conserp/sales\1"),
	_redirect(r"(?:conserp/)?office(/.*)?", r"/conserp/purchase"),
	# การเงินเคยเป็นหมวดของตัวเอง ย้ายเป็นเมนูในแผนงาน (ต้นทุน/EV เป็น tab)
	_redirect(r"(?:conserp|site)/finance/finance-cost", r"/conserp/pm/finance/cost"),
	_redirect(r"(?:conserp|site)/finance/finance-evm", r"/conserp/pm/finance/evm"),
	_redirect(r"(?:conserp|site)/finance(/.*)?", r"/conserp/pm/finance"),
	# ทรัพยากรเคยเป็นหมวดของตัวเอง ย้ายเป็นเมนูในแผนงาน (ยอดวัสดุ/คน-เครื่อง/... เป็น tab)
	_redirect(r"(?:conserp|site)/resources/(resource-[a-z]+)", r"/conserp/pm/\1"),
	_redirect(r"(?:conserp|site)/resources(/.*)?", r"/conserp/pm/resources"),
	# คนงานเคยเป็นหมวด admin ของ bundle หน้างาน ย้ายไป bundle ออฟฟิศชื่อหมวด labour
	_redirect(r"conserp/admin(/.*)?", r"/conserp/labour\1"),
	# ตัดเหล็กเคยเป็นเมนูในควบคุมงาน ย้ายเป็นหมวดแผนการตัด
	_redirect(r"(?:conserp|site)/work/(rebar(?:-plan)?(?:/.*)?)", r"/conserp/rebar/\1"),
	_redirect(r"site/sell(/.*)?", r"/conserp/sales\1"),
	_redirect(r"site/buy/(po|pi)(/.*)?", r"/conserp/purchase/\1\2"),
	_redirect(r"site/buy/(buy-doc|buy-form)/(po|pi)(/.*)?", r"/conserp/purchase/\1/\2\3"),
	_redirect(r"site(/.*)?", r"/conserp\1"),
	_redirect(r"store(/.*)?", r"/conserp/store\1"),
]

naming_series_variables = {
    "ABBR": "consbiz.utils.parse_naming_series_variable"
}

doctype_js = {
    "Quotation": "public/js/quotation_cal.js",
    "Sales Order": "public/js/sales_order_cal.js",
    "Sales Invoice": "public/js/sales_invoice_cal.js",
    "Purchase Order": "public/js/purchase_order.js",
    "Purchase Invoice": "public/js/purchase_invoice.js",
    "Payment Entry": "public/js/payment_entry_deduction.js",
    "Material Request": "public/js/material_request.js",
    "Employee": "public/js/employee.js",
    "Item": "public/js/item.js",
    "Stock Entry": "public/js/stock_entry.js",
    "Project": "public/js/project.js"
}

# ----------------------------------------
# Auto Cancel Exemption (สำคัญมาก)
# ----------------------------------------
# บอกระบบว่าไม่ต้อง Block ถ้ามีเอกสารเหล่านี้ Link อยู่ (เราจะจัดการ Cancel เองใน Code)
auto_cancel_exempted_doctypes = ["Retention Receivable", "Retention Payable"]


# ไอคอน ConsERP / ConsOffice ใน Desktop ของ desk เห็นเฉพาะผู้ที่มีหมวดในแอปนั้น (consbiz/site_app.py)
boot_session = ["consbiz.site_app.hide_desktop_icons"]

doc_events = {
    # แจ้งเตือนขึ้นมือถือ/คอมพิวเตอร์ (Web Push, consbiz/web_push.py): ทุกรายการในกระดิ่ง
    "Notification Log": {"after_insert": "consbiz.web_push.on_notification_log"},
    "Payment Entry": {
        "on_submit": [
            "consbiz.api.update_si_tax",
            # จ่ายใบเบิกจากแอป Self Service: หักเงินเดือนล่วงหน้าเป็นงวด / ตั้งกำหนดเคลียร์เงินทดรองจ่าย
            "consbiz.self_advance.on_payment_entry_submit"
        ]
    },

    # ใบเบิกจากแอปต้องผ่านผู้อนุมัติ (Expense Approver) เกินวงเงินต้องผู้บริหาร (consbiz/self_advance.py)
    "Employee Advance": {
        "before_submit": "consbiz.self_advance.guard_advance_submit"
    },

    # เงินประกันผลงาน (consbiz/retention.py): JE ที่ผูกกับ Retention Invoice / Release (ช่อง journal_entry)
    "Journal Entry": {
        "on_submit": "consbiz.retention.on_journal_entry_change",
        "before_cancel": "consbiz.retention.before_journal_entry_cancel",
        "on_cancel": "consbiz.retention.on_journal_entry_change",
        "on_trash": "consbiz.retention.on_journal_entry_trash"
    },

    "Purchase Invoice": {
        # ตัดสต็อกในใบเดียว (update_stock): คลังวัสดุผู้ว่าจ้างรับของบริษัทไม่ได้ (consbiz/site_stock.py)
        "validate": [
            "consbiz.site_stock.validate_warehouses",
            "consbiz.doc_approval.guard_pending"
        ],
        # ส่งลงนาม/ลงนาม (consbiz/doc_approval.py): Submit ต้องมี Role ผู้ลงนามที่ตั้งในแอป
        "before_submit": "consbiz.doc_approval.guard_submit",
        "on_submit": [
            "consbiz.retention.create_from_invoice",
            # แจ้งผู้ส่งว่าลงนามแล้ว (ทุกทาง รวมยืนยันหลายใบ)
            "consbiz.doc_approval.after_submit"
        ],
        "before_cancel": "consbiz.retention.cancel_from_invoice"
    },

    # โครงการที่หัวเอกสาร (custom_project) ลงทุกรายการ ให้ PO / PR ที่สร้างต่อได้โครงการไปด้วย (แผนวัสดุนับยอดตามโครงการ)
    # ผู้ว่าจ้างจัดหา (Customer Provided): เลขชุด OPO- และสลับรายการเป็น Item คู่ (consbiz/employer_supplied.py)
    "Material Request": {
        "before_insert": "consbiz.employer_supplied.set_request_series",
        "before_validate": "consbiz.employer_supplied.swap_request_items",
        "validate": [
            "consbiz.consbiz.doctype.construction_material_plan.construction_material_plan.set_item_project",
            "consbiz.site_stock.validate_wbs",
            # ยอดเงิน/ภาษีของ MR สูตรเดียวกับ material_request.js (แอปหน้างานใช้ค่าจากที่นี่)
            "consbiz.request_totals.calculate",
            "consbiz.doc_approval.guard_pending"
        ],
        # ส่งอนุมัติ/อนุมัติ (consbiz/doc_approval.py): Submit ต้องมี Role ผู้อนุมัติที่ตั้งในแอป
        "before_submit": "consbiz.doc_approval.guard_submit",
        "on_submit": "consbiz.doc_approval.after_submit",
        # แถวแผนวัสดุปลดเลขใบที่ยกเลิก (consbiz/doc_cancel.py)
        "on_cancel": "consbiz.doc_cancel.unlink_plan",
        # ใบที่ไม่อนุมัติแล้วเก็บเป็นประวัติ
        "on_trash": "consbiz.doc_approval.guard_trash"
    },

    # ส่งลงนาม/ลงนาม (consbiz/doc_approval.py)
    "Purchase Order": {
        "validate": "consbiz.doc_approval.guard_pending",
        "before_submit": "consbiz.doc_approval.guard_submit",
        "on_submit": "consbiz.doc_approval.after_submit"
    },

    # ส่งอนุมัติ/อนุมัติ ใบเบิกงวดและใบงานเพิ่ม ผรม. (consbiz/doc_approval.py, ตกลง 2026-12-25)
    "Subcontract Claim": {
        "validate": "consbiz.doc_approval.guard_pending",
        "before_submit": "consbiz.doc_approval.guard_submit",
        "on_submit": "consbiz.doc_approval.after_submit"
    },
    "Subcontract Variation": {
        "validate": "consbiz.doc_approval.guard_pending",
        "before_submit": "consbiz.doc_approval.guard_submit",
        "on_submit": "consbiz.doc_approval.after_submit"
    },

    # สต็อกหน้างาน (consbiz/site_stock.py): คลังวัสดุผู้ว่าจ้างแยกจากคลังบริษัท, เบิกตัดคลังผู้ว่าจ้างก่อน, WBS ของรายการ
    "Stock Entry": {
        "before_validate": "consbiz.site_stock.split_employer_stock",
        "validate": [
            "consbiz.site_stock.validate_warehouses",
            "consbiz.site_stock.validate_wbs"
        ]
    },

    "Purchase Receipt": {
        "validate": "consbiz.site_stock.validate_warehouses"
    },

    # ทุกโครงการมีคลังของตัวเอง: All Warehouses / โครงการ / <โครงการ>
    "Project": {
        "validate": "consbiz.site_stock.validate_project_warehouse_name",
        "after_insert": "consbiz.site_stock.create_project_warehouse"
    },

    # Item คู่ของวัสดุผู้ว่าจ้างจัดหา ใช้ค่าจาก Item หลักเสมอ และตาม Item หลักเมื่อแก้/merge
    "Item": {
        "before_validate": "consbiz.employer_supplied.enforce_base_values",
        "on_update": "consbiz.employer_supplied.sync_employer_item",
        "before_rename": "consbiz.employer_supplied.merge_employer_items",
        "after_rename": "consbiz.employer_supplied.sync_after_rename"
    },

    "Sales Invoice": {
        "on_submit": "consbiz.retention.create_from_invoice",
        "before_cancel": "consbiz.retention.cancel_from_invoice"
    },

    # พนักงานลงเวลาเองได้ผ่านแอป Self Service เท่านั้น (GPS + เซลฟี่) HR แก้ได้ตามปกติ (consbiz/self_service.py)
    "Employee Checkin": {
        "validate": "consbiz.self_service.guard_checkin"
    }
}

scheduler_events = {
    "daily": [
        # เงินประกันผลงาน: Active → Overdue เมื่อเลยวันครบกำหนด
        "consbiz.retention.update_overdue",
        # ลบรูปเซลฟี่ของการลงเวลาเมื่อ Salary Slip ของงวดนั้นผ่านไป 90 วัน (ยกเว้นติ๊กเก็บหลักฐาน)
        "consbiz.self_service.purge_selfies",
        # เงินทดรองจ่ายเลยกำหนดเคลียร์: แจ้งเตือนพนักงาน
        "consbiz.self_advance.remind_overdue_clearing",
        # แจ้งเตือนรายวัน: หนังสือเข้า อุปกรณ์ยืม เงินประกัน สัญญาใกล้หมด รายงานประจำวันค้าง และ QA ค้างนาน
        "consbiz.reminders.send_daily_reminders"
    ]
}

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "consbiz",
# 		"logo": "/assets/consbiz/logo.png",
# 		"title": "ConsBiz",
# 		"route": "/consbiz",
# 		"has_permission": "consbiz.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/consbiz/css/consbiz.css"
# app_include_js = "/assets/consbiz/js/consbiz.js"

# include js, css files in header of web template
# web_include_css = "/assets/consbiz/css/consbiz.css"
# web_include_js = "/assets/consbiz/js/consbiz.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "consbiz/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "consbiz/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# ผู้รับเหมา (Website User ใน Portal Users ของ Supplier) เข้าระบบ/เปิดหน้าแรกแล้วไปแอปผู้รับเหมา
# ห้ามใช้ role_home_page ของ Role Supplier: Administrator/System Manager มีทุก Role จะถูกพาไป /contractor ด้วย
get_website_user_home_page = "consbiz.contractor_app.website_user_home_page"

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
jinja = {
	"methods": [
		"consbiz.utils.thai_date",
		"consbiz.utils.bank_account_text",
		"consbiz.consbiz.doctype.bar_cut_plan.bar_cut_plan.shape_svg",
		"consbiz.utils.name_with_title",
		"consbiz.utils.thai_baht_text",
		"consbiz.utils.image_data_uri",
		"consbiz.contract_terms.render_contract",
		"consbiz.purchase_order_print.render_purchase_order",
		"consbiz.print_settings.sheet_css",
		"consbiz.print_settings.paginate_script",
	]
}
# jinja = {
# 	"methods": "consbiz.utils.jinja_methods",
# 	"filters": "consbiz.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "consbiz.install.before_install"
after_install = "consbiz.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "consbiz.uninstall.before_uninstall"
# after_uninstall = "consbiz.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "consbiz.utils.before_app_install"
# after_app_install = "consbiz.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "consbiz.utils.before_app_uninstall"
# after_app_uninstall = "consbiz.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "consbiz.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# งานที่มอบหมายในโครงการ: เห็นเฉพาะผู้สั่ง ผู้รับผิดชอบ และคนที่อ่านโครงการได้ (consbiz/project_todo.py)
permission_query_conditions = {"Project Todo": "consbiz.project_todo.query_conditions"}
has_permission = {"Project Todo": "consbiz.project_todo.has_permission"}

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"consbiz.tasks.all"
# 	],
# 	"daily": [
# 		"consbiz.tasks.daily"
# 	],
# 	"hourly": [
# 		"consbiz.tasks.hourly"
# 	],
# 	"weekly": [
# 		"consbiz.tasks.weekly"
# 	],
# 	"monthly": [
# 		"consbiz.tasks.monthly"
# 	],
# }

# Testing
# -------

# บริษัททดสอบ (_Test Company) เมื่อไซต์ทดสอบยังไม่ผ่าน setup wizard (รันเฉพาะ bench run-tests)
# ภาษีไทยต้องมาก่อน: ข้อมูลทดสอบของ ERPNext สร้างใบแจ้งหนี้ของบริษัททดสอบทันทีที่โหลด
before_tests = [
	"erpnext_thailand.tests.utils.before_tests",
	"hrms.tests.test_utils.before_tests",
]

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "consbiz.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "consbiz.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "consbiz.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["consbiz.utils.before_request"]
# after_request = ["consbiz.utils.after_request"]

# Job Events
# ----------
# before_job = ["consbiz.utils.before_job"]
# after_job = ["consbiz.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"consbiz.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

