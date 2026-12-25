"""คำสั่งกลางของหัวฟอร์มในแอป ConsERP (เมนู ⋯ ของ FormHead.vue)

ทำซ้ำ (duplicate) = แบบปุ่ม Duplicate ของระบบเต็ม: คัดลอกช่องที่ไม่ใช่ no_copy เป็นร่างใหม่
ต่างกันที่แอปบันทึกร่างให้ทันที (หน้าฟอร์มของแอปเปิดเอกสารด้วยเลขที่) แล้วพาไปแก้ต่อ
ทำซ้ำได้เฉพาะชนิดใน DUPLICATE (ชนิดที่มีได้ใบเดียวต่อโครงการ/รอบ หรือต้องอ้างเอกสารต้นทาง ไม่ทำซ้ำ)
"""

import frappe
from frappe import _
from frappe.utils import getdate, nowdate

# ชนิดเอกสารที่ทำซ้ำได้ → ช่อง/ตารางที่ล้างเพิ่มจาก no_copy
DUPLICATE = {
	"Material Request": [],
	"Purchase Order": ["payment_schedule"],
	"Purchase Invoice": ["payment_schedule", "due_date", "bill_no", "bill_date"],
	"Quotation": ["payment_schedule"],
	# เลขใบสั่งซื้อของลูกค้าซ้ำไม่ได้ (ERPNext)
	"Sales Order": ["payment_schedule", "po_no", "po_date"],
	"Sales Invoice": ["payment_schedule", "due_date"],
	"Letter Out": [],
	"Transmittal": ["sent_date", "received_date"],
	"Envelope": [],
	"Subcontract Agreement": [],
	"Inspection Request": [],
	"Punch List": [],
	"Concrete Usage": [],
	"Bar Cut Plan": [],
	"Employment Contract": [],
}

# ช่อง no_copy ที่ร่างบันทึกไม่ได้ถ้าว่าง ใช้ค่าเดิมไปก่อน ผู้ใช้แก้ในร่าง (ใบแจ้งหนี้ที่มี VAT ต้องมีเลขใบกำกับ)
KEEP = {"Purchase Invoice": ["tax_invoice_number", "tax_invoice_date"]}

# วันที่ที่ห้ามก่อนวันเอกสาร: ของเดิมผ่านมาแล้ว = วันนี้
FUTURE_DATES = ("schedule_date", "delivery_date", "valid_till", "required_by")


def duplicable():
	"""ชนิดที่ผู้ใช้ทำซ้ำได้ (มีสิทธิ์สร้าง) ใส่ใน boot ของแอป"""
	return [doctype for doctype in DUPLICATE if frappe.has_permission(doctype, "create")]


@frappe.whitelist(methods=["POST"])
def duplicate(doctype, name):
	if doctype not in DUPLICATE:
		frappe.throw(_("เอกสารชนิดนี้ทำซ้ำในแอปไม่ได้"))
	source = frappe.get_doc(doctype, name)
	source.check_permission("read")
	frappe.has_permission(doctype, "create", throw=True)

	# ignore_no_copy=False = ไม่เอาช่อง no_copy (ค่าเริ่มต้นของ Frappe คัดลอกมาด้วย: ขั้นอนุมัติ ลิงก์ผู้รับเหมา ฯลฯ)
	doc = frappe.copy_doc(source, ignore_no_copy=False)
	doc.docstatus = 0
	for row in doc.get_all_children():
		row.docstatus = 0
	if doc.meta.has_field("amended_from"):
		doc.amended_from = None
	for field in DUPLICATE[doctype]:
		df = doc.meta.get_field(field)
		if df and df.fieldtype == "Table":
			doc.set(field, [])
		elif df:
			doc.set(field, None)
	if doctype == "Subcontract Agreement":
		# รายการแนบท้าย (ใบงานเพิ่ม) เป็นของสัญญาเดิม
		doc.set("items", [row for row in doc.get("items") if not row.get("variation")])
	keep_mandatory(doc, source)
	keep_future_dates(doc, source)
	reset_dates(doc)
	reset_status(doc)
	clear_approval(doc)
	doc.insert()
	return {"name": doc.name}


def keep_mandatory(doc, source):
	"""ช่องบังคับกรอกที่เป็น no_copy (เช่น ชื่อเรื่องของใบนำส่ง) ใช้ค่าเดิม ไม่งั้นบันทึกร่างไม่ได้"""
	for field in KEEP.get(doc.get("doctype"), ()):
		if doc.meta.has_field(field):
			doc.set(field, source.get(field))
	for df in doc.meta.fields:
		if df.reqd and df.no_copy and not doc.get(df.fieldname) and source.get(df.fieldname):
			if df.fieldtype not in ("Table", "Table MultiSelect"):
				doc.set(df.fieldname, source.get(df.fieldname))


def keep_future_dates(doc, source):
	"""กำหนดส่ง/ต้องการของ เป็น no_copy ในบางใบของ ERPNext (ใบสั่งขาย) แต่ต้องมีจึงบันทึกได้ (วันที่ผ่านแล้ว reset_dates เลื่อนเป็นวันนี้)"""
	for new, old in ((doc, source), *zip(doc.get_all_children(), source.get_all_children(), strict=False)):
		for field in FUTURE_DATES:
			if new.doctype == old.doctype and new.meta.has_field(field) and not new.get(field):
				new.set(field, old.get(field))


def reset_dates(doc):
	today = getdate(nowdate())
	for df in doc.meta.fields:
		if df.fieldtype == "Date" and (df.default or "").lower() == "today":
			doc.set(df.fieldname, today)
	for row in [doc, *doc.get_all_children()]:
		for field in FUTURE_DATES:
			value = row.get(field)
			if value and getdate(value) < today:
				row.set(field, today)


def clear_approval(doc):
	"""ใบใหม่ยังไม่ได้ส่งใคร ไม่ว่าใบเดิมอยู่ขั้นไหน (ผู้อนุมัติที่เลือกไว้คงเดิม)"""
	from consbiz.doc_cancel import APPROVAL_FIELDS

	for field in (*APPROVAL_FIELDS, "complete_date"):
		if doc.meta.has_field(field):
			doc.set(field, None)


def reset_status(doc):
	# หนังสือออกเก็บสถานะในช่อง document_status
	for field in ("status", "document_status"):
		df = doc.meta.get_field(field)
		if not df or df.fieldtype != "Select":
			continue
		options = [o for o in (df.options or "").split("\n") if o]
		doc.set(field, df.default or ("Draft" if "Draft" in options else (options[0] if options else None)))
