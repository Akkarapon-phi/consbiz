# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

"""ข้อมูลโครงการในหมวดโครงการ ใช้เอกสารหลักที่ระบบมีอยู่แล้ว"""

import frappe
from frappe import _

from consbiz import site_app
from consbiz.consbiz.doctype.construction_management.construction_management import contract_days
from consbiz.site_stock import project_warehouse

PROJECT = "Project"
PLAN = "Construction Management"
WAREHOUSE = "Warehouse"
FILE_TITLE = "custom_project_document_title"

# (fieldname, ป้ายช่อง) ตามลำดับที่แสดงในแต่ละการ์ด
FIELDS = {
	"general": {
		PROJECT: (
			("project_name", "ชื่อโครงการ"),
			("name", "รหัสโครงการ"),
			("status", "สถานะ"),
			("company", "บริษัท"),
			("project_type", "ประเภทโครงการ"),
			("notes", "หมายเหตุ"),
		),
	},
	"contract": {
		PLAN: (
			("contract_no", "เลขที่สัญญา"),
			("custom_contract_signed_date", "ลงวันที่"),
			("start_date", "วันเริ่มสัญญา"),
			("finish_date", "วันสิ้นสุดสัญญา"),
			("duration", "ระยะเวลาตามสัญญา"),
			("handover_date", "วันที่ส่งมอบจริง"),
			("revised_finish_date", "วันสิ้นสุดหลังอนุมัติขยายเวลา"),
			("total_amount", "มูลค่าสัญญาเดิม"),
			("penalty_per_day", "ค่าปรับต่อวัน"),
			("penalty_limit_percent", "เพดานค่าปรับ"),
		),
	},
	"team": {
		PLAN: (
			("employer", "ผู้ว่าจ้าง"),
			("supervisor", "ผู้ควบคุมงาน"),
			("contractor", "ผู้รับจ้าง"),
			("custom_contractor_representative", "ตัวแทนผู้รับจ้าง"),
		),
	},
	"location": {
		# Warehouse delivery prints line 2 as stored, then city (district), state and pin.
		WAREHOUSE: (
			("address_line_1", "ที่อยู่"),
			("address_line_2", "แขวง/ตำบล"),
			("city", "เขต/อำเภอ"),
			("state", "จังหวัด"),
			("pin", "รหัสไปรษณีย์"),
			("custom_map", "พิกัด/แผนที่"),
			# ผู้รับของและเบอร์โทรที่แสดงในสถานที่จัดส่งของใบสั่งซื้อ (consbiz/warehouse_delivery.py)
			("custom_receiver_primary", "ผู้รับของ"),
			("mobile_no", "เบอร์โทรผู้รับของ"),
			("custom_receiver_secondary", "ผู้รับของ (สำรอง)"),
			("phone_no", "เบอร์โทรผู้รับของ (สำรอง)"),
		),
	},
	"settings": {
		WAREHOUSE: (("name", "คลังหลักของโครงการ"),),
		PROJECT: (
			("cost_center", "ศูนย์ต้นทุนเริ่มต้น"),
			("custom_issue_priority", "ลำดับการเบิกวัสดุ"),
		),
		PLAN: (("holiday_list", "ปฏิทินวันหยุดของแผนงาน"), ("use_working_days", "วางแผนตามวันทำงาน")),
	},
	"users": {PROJECT: (("users", "ผู้ใช้ในโครงการ"),)},
}
WITHOUT_PLAN = {
	"team": (("customer", "ผู้ว่าจ้าง"),),
	"settings": (("holiday_list", "ปฏิทินวันหยุดของโครงการ"),),
}
READ_ONLY = {"name", "company", "users", "duration", "revised_finish_date", "total_amount"}
MONEY_FIELDS = {"total_amount", "penalty_per_day", "penalty_limit_percent"}


def _documents(project):
	frappe.has_permission(PLAN, "read", throw=True)
	info, plan = site_app.check_project(project)
	warehouse = project_warehouse(info.name, info.company)
	docs = {PROJECT: frappe.get_doc(PROJECT, info.name)}
	for doctype, name in ((PLAN, plan), (WAREHOUSE, warehouse)):
		if name and frappe.has_permission(doctype, "read", name):
			docs[doctype] = frappe.get_doc(doctype, name)
	return docs, bool(plan)


def _field(doc, name, label, writable):
	df = doc.meta.get_field(name)
	if name == "name":
		return {"fieldname": name, "label": label, "value": doc.name, "type": "Data", "editable": False}
	if not df or (df.permlevel and not doc.has_permlevel_access_to(name, df)):
		return None

	value = doc.get(name)
	if name == "duration":
		value = contract_days(doc.start_date, doc.finish_date)
	elif name == "revised_finish_date" and not doc.extension_days:
		return None
	elif name == "users":
		value = [row.full_name or row.user for row in value if row.user]

	field = {
		"fieldname": name,
		"label": label,
		"value": value,
		"type": df.fieldtype,
		"editable": bool(
			writable
			and name not in READ_ONLY
			and not df.read_only
			and not df.set_only_once
			and (not df.permlevel or doc.has_permlevel_access_to(name, df, permission_type="write"))
		),
	}
	if df.fieldtype == "Select":
		field["options"] = (df.options or "").strip("\n").split("\n")
	elif df.fieldtype == "Link":
		field["target"] = df.options
	return field


def _project_info(docs, has_plan):
	project = docs[PROJECT]
	plan = docs.get(PLAN)
	# Same gate as construction_management.dashboard.get_dashboard (get_pm_summary).
	show_values = bool(plan and plan.has_permlevel_access_to("budget_cost"))
	writable = {dt: bool(frappe.has_permission(dt, "write", doc.name)) for dt, doc in docs.items()}
	groups = {}
	for group, sources in FIELDS.items():
		fields = []
		if not has_plan and group in WITHOUT_PLAN:
			sources = {**sources, PROJECT: sources.get(PROJECT, ()) + WITHOUT_PLAN[group]}
		for dt, definitions in sources.items():
			if dt not in docs:
				continue
			for name, label in definitions:
				if name in MONEY_FIELDS and not show_values:
					continue
				if field := _field(docs[dt], name, label, writable[dt]):
					if dt == PLAN and name == "employer":
						field["fallback"] = plan.customer
					elif dt == PLAN and name == "contractor":
						field["fallback"] = project.company
					fields.append({**field, "doctype": dt})
		if group == "team" and not any(field["fieldname"] == "contractor" for field in fields):
			fields.append(
				{
					"fieldname": "contractor",
					"label": "ผู้รับจ้าง",
					"type": "Data",
					"value": project.company,
				}
			)
		groups[group] = fields

	return {
		"groups": groups,
		"can_edit": {
			**{group: any(field.get("editable") for field in fields) for group, fields in groups.items()},
			"attachments": writable[PROJECT],
		},
		"show_values": show_values,
		"currency": frappe.get_cached_value("Company", plan.company, "default_currency")
		if show_values and plan.company
		else None,
		"modified": {dt: str(doc.modified) for dt, doc in docs.items()},
		"files": _project_files(project.name),
	}


def _project_files(project):
	files = frappe.get_all(
		"File",
		filters={"attached_to_doctype": PROJECT, "attached_to_name": project, "is_folder": 0},
		fields=["name", "file_name", "file_url", "owner", "creation", FILE_TITLE],
		order_by="creation desc",
	)
	for file in files:
		file["title"] = file.pop(FILE_TITLE) or file.file_name
		file["uploaded_by"] = frappe.get_cached_value("User", file.owner, "full_name") or file.owner
	return files


@frappe.whitelist(methods=["GET"])
def get_project_info(project):
	return _project_info(*_documents(project))


@frappe.whitelist(methods=["POST"])
def save_project_info(project, changes, modified):
	docs, has_plan = _documents(project)
	try:
		changes, modified = frappe.parse_json(changes), frappe.parse_json(modified)
	except TypeError, ValueError:
		frappe.throw(_("ข้อมูลที่ส่งมาไม่ถูกต้อง"))
	if not isinstance(changes, dict) or not isinstance(modified, dict):
		frappe.throw(_("ข้อมูลที่ส่งมาไม่ถูกต้อง"))

	info = _project_info(docs, has_plan)
	allowed = {
		(field["doctype"], field["fieldname"])
		for fields in info["groups"].values()
		for field in fields
		if field.get("editable")
	}
	updates = []
	for dt, values in changes.items():
		if dt not in docs:
			frappe.throw(_("ไม่มีสิทธิ์แก้ไขข้อมูลส่วนนี้"), frappe.PermissionError)
		doc = docs[dt]
		frappe.has_permission(dt, "write", doc.name, throw=True)
		if not isinstance(values, dict):
			frappe.throw(_("ข้อมูลที่ส่งมาไม่ถูกต้อง"))
		if any((dt, name) not in allowed for name in values):
			frappe.throw(_("ไม่มีสิทธิ์แก้ไขช่องข้อมูลที่ส่งมา"), frappe.PermissionError)
		if any(
			value is not None and not isinstance(value, (str, int, float, bool)) for value in values.values()
		):
			frappe.throw(_("ข้อมูลที่ส่งมาไม่ถูกต้อง"))
		if modified.get(dt) != str(doc.modified):
			frappe.throw(_("ข้อมูลโครงการมีการเปลี่ยนแปลง กรุณาโหลดหน้าใหม่"), frappe.TimestampMismatchError)
		if dt == PROJECT and (cost_center := values.get("cost_center")):
			if not frappe.db.exists(
				"Cost Center", {"name": cost_center, "company": doc.company, "is_group": 0}
			):
				frappe.throw(_("เลือกศูนย์ต้นทุนของบริษัทโครงการ"))
		if values:
			updates.append((doc, values))
	for doc, values in updates:
		doc.update(values)
		doc.save()
	return get_project_info(project)


def _check_attachment_write(project):
	frappe.has_permission(PLAN, "read", throw=True)
	site_app.check_project(project)
	frappe.has_permission(PROJECT, "write", project, throw=True)


def _project_file(project, file):
	_check_attachment_write(project)
	try:
		doc = frappe.get_doc("File", file, for_update=True)
	except frappe.DoesNotExistError:
		frappe.throw(_("ไม่พบไฟล์แนบ"))
	if doc.is_folder or doc.attached_to_doctype != PROJECT or doc.attached_to_name != project:
		frappe.throw(_("ไม่พบไฟล์แนบ"))
	return doc


def _document_title(title):
	title = title.strip() if isinstance(title, str) else ""
	if not title or len(title) > 140:
		frappe.throw(_("กรอกชื่อเอกสาร 1 ถึง 140 ตัวอักษร"))
	return title


@frappe.whitelist(methods=["POST"])
def upload_project_attachment():
	# Called by Frappe's multipart upload handler after it validates the incoming upload.
	form = frappe.form_dict
	content = getattr(frappe.local, "uploaded_file", None)
	if form.doctype != PROJECT or not form.docname or content is None:
		frappe.throw(_("กรุณาเลือกไฟล์แนบของโครงการ"))
	_check_attachment_write(form.docname)
	title = _document_title(form.title)
	frappe.get_doc(
		{
			"doctype": "File",
			"attached_to_doctype": PROJECT,
			"attached_to_name": form.docname,
			"folder": "Home/Attachments",
			"file_name": frappe.local.uploaded_filename,
			"content": content,
			"is_private": 1,
			FILE_TITLE: title,
		}
	).insert()
	return _project_files(form.docname)


@frappe.whitelist(methods=["POST"])
def rename_project_attachment(project, file, title):
	doc = _project_file(project, file)
	doc.set(FILE_TITLE, _document_title(title))
	doc.save()
	return _project_files(project)


@frappe.whitelist(methods=["POST"])
def remove_project_attachment(project, file):
	doc = _project_file(project, file)
	doc.delete(delete_permanently=True)
	return _project_files(project)
