"""ตำแหน่งบุคลากร/เครื่องจักรในรายงานประจำวัน-ใบขออนุมัติล่วงหน้า เดิมเป็นข้อความ -> ข้อมูลหลัก Labour Role / Equipment Type
สร้างรายการมาตรฐาน (ติ๊กแสดงในรายงานใหม่) และรวมชื่อที่เคยพิมพ์ไว้ ชื่อเดิม = ชื่อข้อมูลหลัก รายงานเก่าจึงไม่ต้องแก้ ผ่านซ้ำได้"""

import frappe

from consbiz.consbiz.doctype.daily_report.daily_report import DEFAULT_EQUIPMENT, DEFAULT_LABOUR

SOURCES = (
	("Labour Role", "role_name", DEFAULT_LABOUR, "Daily Report Labour", "role"),
	("Equipment Type", "equipment_name", DEFAULT_EQUIPMENT, "Daily Report Equipment", "equipment"),
)


def execute():
	for master, name_field, defaults, child, column in SOURCES:
		if not frappe.db.exists("DocType", master):
			continue
		for idx, name in enumerate(defaults, 1):
			if not frappe.db.exists(master, name):
				frappe.get_doc({"doctype": master, name_field: name, "is_default": 1, "sort_order": idx}).insert(
					ignore_permissions=True
				)
		used = frappe.db.sql_list(f"select distinct `{column}` from `tab{child}` where ifnull(`{column}`, '') != ''")
		for name in used:
			name = name.strip()
			if name and not frappe.db.exists(master, name):
				frappe.get_doc({"doctype": master, name_field: name}).insert(ignore_permissions=True)
