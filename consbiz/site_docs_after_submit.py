# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

"""แก้ไขช่อง Allow on Submit ของเอกสารจัดซื้อ/ขายหลังส่งแล้ว (แยกจาก consbiz/site_docs.py)"""

import frappe
from frappe import _
from frappe.utils import cint, getdate

# ช่องที่แอปให้แก้หลังส่งได้ (หัวเอกสาร, รายการ) ใช้ได้จริงเฉพาะช่องที่ระบบตั้ง Allow on Submit ไว้ด้วย
# ช่องบัญชี/ศูนย์ต้นทุน/หัวกระดาษ ฯลฯ แก้ในระบบเต็ม ช่องที่เปิด Allow on Submit เพิ่มทีหลัง (Customize Form) เพิ่มชื่อที่นี่
AFTER_SUBMIT = {
	"mr": (("title", "schedule_date", "custom_remark"), ("schedule_date",)),
	"po": (("schedule_date", "order_confirmation_no", "order_confirmation_date"), ("schedule_date",)),
	"pi": (("tax_invoice_number", "tax_invoice_date"), ()),
	"qtn": (("title",), ()),
	"so": (("delivery_date", "po_no", "po_date"), ("delivery_date",)),
	"si": (
		(
			"tax_invoice_number",
			"tax_invoice_date",
			"custom_wht_certificate_no",
			"custom_wht_certificate_date",
			"po_no",
			"po_date",
		),
		(),
	),
}
AFTER_SUBMIT_LABELS = {
	"title": "เรื่อง",
	"schedule_date": "วันที่ต้องการ",
	"delivery_date": "กำหนดส่ง",
	"custom_remark": "หมายเหตุ",
	"order_confirmation_no": "เลขที่ผู้ขายยืนยัน",
	"order_confirmation_date": "วันที่ผู้ขายยืนยัน",
	"tax_invoice_number": "เลขที่ใบกำกับภาษี",
	"tax_invoice_date": "วันที่ใบกำกับภาษี",
	"custom_wht_certificate_no": "เลขที่หนังสือรับรองหัก ณ ที่จ่าย",
	"custom_wht_certificate_date": "วันที่หนังสือรับรองหัก ณ ที่จ่าย",
	"po_no": "เลขที่ใบสั่งซื้อลูกค้า",
	"po_date": "วันที่ใบสั่งซื้อลูกค้า",
}
# ใบสั่งซื้อเรียก schedule_date ว่ากำหนดส่ง (ตรงกับคอลัมน์ในแอป)
AFTER_SUBMIT_KIND_LABELS = {"po": {"schedule_date": "กำหนดส่ง"}}

# วันที่ที่ต้องไม่ก่อนวันที่เอกสาร (ระบบเต็มตรวจตอน validate ซึ่งไม่รันหลังส่ง)
NOT_BEFORE_DOC_DATE = ("schedule_date", "delivery_date")


def field_label(kind, meta, field):
	label = AFTER_SUBMIT_KIND_LABELS.get(kind, {}).get(field) or AFTER_SUBMIT_LABELS.get(field)
	return _(label or meta.get_label(field))


def after_submit_fields(doc, kind):
	"""(ช่องหัวเอกสาร, ช่องรายการ) ที่ผู้ใช้คนนี้แก้ได้ตอนนี้: เอกสารส่งแล้ว + มีสิทธิ์เขียน + ระบบตั้ง Allow on Submit"""
	if doc.docstatus != 1 or not frappe.has_permission(doc.doctype, "write", doc):
		return (), ()
	header, items = AFTER_SUBMIT.get(kind, ((), ()))

	def allowed(meta, fieldname):
		df = meta.get_field(fieldname)
		return bool(df and df.allow_on_submit and not df.read_only and not df.hidden)

	item_meta = frappe.get_meta(doc.meta.get_field("items").options)
	return (
		tuple(f for f in header if allowed(doc.meta, f)),
		tuple(f for f in items if allowed(item_meta, f)),
	)


def after_submit_info(doc, kind):
	from consbiz import site_docs

	header, items = after_submit_fields(doc, kind)
	if not header and not items:
		return None
	return {
		"fields": [
			{
				"fieldname": f,
				"label": field_label(kind, doc.meta, f),
				"fieldtype": doc.meta.get_field(f).fieldtype,
				"value": doc.get(f),
			}
			for f in header
		],
		"items": list(items),
		# ช่องที่หน้าดูแสดงอยู่แล้วในตำแหน่งของมันเอง (วันครบกำหนด/หมายเหตุ) ที่เหลือแสดงต่อท้ายช่องข้อมูล
		"due_field": site_docs.config_of(kind)["due"],
		"remarks_field": site_docs.FORM[kind].get("remarks") or "remarks",
		"modified": str(doc.modified),
	}


def after_submit_value(df, value, doc):
	from consbiz import site_docs

	value = None if value in ("", None) else value
	if value is None:
		if df.reqd or df.fieldname in NOT_BEFORE_DOC_DATE:
			frappe.throw(
				_("กรอก {0}").format(field_label(site_docs.KIND_OF.get(doc.doctype), doc.meta, df.fieldname))
			)
		return None
	if df.fieldtype == "Date":
		value = str(getdate(value))
		date_field = site_docs.config_of(site_docs.KIND_OF[doc.doctype])["date"]
		if df.fieldname in NOT_BEFORE_DOC_DATE and getdate(value) < getdate(doc.get(date_field)):
			frappe.throw(
				_("{0} ต้องไม่ก่อนวันที่เอกสาร").format(
					field_label(site_docs.KIND_OF[doc.doctype], doc.meta, df.fieldname)
				)
			)
	elif df.fieldtype in ("Data", "Small Text", "Text"):
		value = str(value).strip() or None
	return value


@frappe.whitelist(methods=["POST"])
def save_after_submit(kind, name, values=None, items=None, apply_items=0, modified=None):
	"""แก้ช่อง Allow on Submit ของเอกสารที่ส่งแล้ว (ดินสอในหน้าดู)
	values = {fieldname: ค่า} ของหัวเอกสาร, items = [{name: แถว, fieldname: ค่า}]
	apply_items = ใช้วันที่หัวเอกสารกับทุกรายการที่มีช่องชื่อเดียวกัน (กำหนดส่ง/วันที่ต้องการ)"""
	from consbiz import site_docs

	config = site_docs.config_of(kind)
	doc = frappe.get_doc(config["doctype"], name)
	if doc.docstatus != 1:
		frappe.throw(_("แก้ได้เฉพาะเอกสารที่ส่งแล้ว เอกสารร่างใช้ปุ่มแก้ไข"))
	doc.check_permission("write")
	if modified and str(doc.modified) != str(modified):
		frappe.throw(_("เอกสารนี้ถูกแก้โดยคนอื่นแล้ว โหลดใหม่แล้วลองอีกครั้ง"), frappe.TimestampMismatchError)
	header, item_fields = after_submit_fields(doc, kind)
	values = site_docs.parse(values)
	rows = frappe.parse_json(items) if isinstance(items, str) else items or []

	for field, value in values.items():
		if field not in header:
			frappe.throw(_("แก้ช่อง {0} หลังส่งในแอปไม่ได้").format(field))
		doc.set(field, after_submit_value(doc.meta.get_field(field), value, doc))
		if cint(apply_items) and field in item_fields:
			for row in doc.items:
				row.set(field, doc.get(field))

	by_name = {row.name: row for row in doc.items}
	for change in rows:
		row = by_name.get(change.get("name"))
		if not row:
			frappe.throw(_("ไม่พบรายการที่จะแก้"))
		for field, value in change.items():
			if field == "name":
				continue
			if field not in item_fields:
				frappe.throw(_("แก้ช่อง {0} หลังส่งในแอปไม่ได้").format(field))
			row.set(field, after_submit_value(row.meta.get_field(field), value, doc))

	doc.save()
	return site_docs.get_doc(kind, name)
