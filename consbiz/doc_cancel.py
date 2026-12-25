# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

"""ยกเลิกเอกสารจัดซื้อที่อนุมัติ/ลงนามแล้ว + ทำฉบับแก้ไข (Amended) จากในแอป (ตกลง 2026-12-25)
ใบขอซื้อ / ใบสั่งซื้อ / ใบแจ้งหนี้ซื้อ ในหน้าดูเอกสาร (DocView.vue)

- ยกเลิก = Cancel ของ ERPNext: ผู้มีสิทธิ์ Cancel ของ DocType, ต้องมีเหตุผล, มีเอกสารต่อแล้ว (รวมร่าง) = ไม่ได้ บอกเลขที่ที่ติดอยู่
- ฉบับแก้ไข = ร่างใหม่ที่ผูก amended_from (เลขที่เดิมต่อท้าย -1) ขั้นอนุมัติเริ่มใหม่ 1 ใบมีฉบับแก้ไขที่ใช้อยู่ได้ฉบับเดียว
  ผู้ใช้กดเอง ไม่สร้างให้อัตโนมัติ (บางใบยกเลิกแล้วไม่ทำใหม่)"""

import frappe
from frappe import _

from consbiz import doc_approval

KINDS = ("mr", "po", "pi")
# ขั้นอนุมัติของฉบับเดิมไม่ติดไปฉบับแก้ไข (ผู้อนุมัติที่เลือกไว้คงเดิม)
APPROVAL_FIELDS = (
	"custom_approval_status",
	"custom_sent_by",
	"custom_sent_on",
	"custom_review_note",
	"custom_signed_by",
	"custom_signed_on",
	"custom_signed_by_proxy",
	"custom_signed_proof",
)


def amendment_of(doc):
	return frappe.db.get_value(doc.doctype, {"amended_from": doc.name, "docstatus": ("<", 2)}, "name")


def info(doc, kind):
	"""ช่องของหน้าดูเอกสาร (site_docs.get_doc)"""
	out = {"amended_from": doc.get("amended_from"), "can_cancel": False, "can_amend": False}
	if kind not in KINDS:
		return out
	if doc.docstatus == 1:
		out["can_cancel"] = bool(doc.has_permission("cancel"))
	elif doc.docstatus == 2:
		out["amended_to"] = amendment_of(doc)
		out["cancel_reason"] = doc.get("custom_review_note")
		out["can_amend"] = bool(
			not out["amended_to"] and doc.has_permission("amend") and frappe.has_permission(doc.doctype, "create")
		)
	return out


def following(doc):
	"""เลขที่เอกสารที่ทำต่อจากใบนี้แล้ว (ร่าง + ยืนยันแล้ว) ไม่กรองตามสิทธิ์อ่าน: ผู้กดต้องรู้ว่าติดอะไร"""
	from consbiz.site_docs import NEXT_DOCS

	names = []
	for child, field, _parent in NEXT_DOCS.get(doc.doctype, ()):
		names += frappe.get_all(child, filters={field: doc.name, "docstatus": ("<", 2)}, pluck="parent")
	names += frappe.get_all(
		"Payment Entry Reference",
		filters={"reference_doctype": doc.doctype, "reference_name": doc.name, "docstatus": ("<", 2)},
		pluck="parent",
	)
	# เงินล่วงหน้าที่ใบแจ้งหนี้นี้ตัด: จ่ายไว้ก่อนแล้ว ERPNext ใส่เลขใบนี้กลับไปในใบจ่ายเงิน และปลดให้เองตอนยกเลิก
	advances = {row.reference_name for row in doc.get("advances") or []}
	return sorted(set(names) - advances)


def load(kind, name, docstatus, ptype):
	if kind not in KINDS:
		frappe.throw(_("เอกสารชนิดนี้ยกเลิกในแอปไม่ได้"))
	doc = frappe.get_doc(doc_approval.doctype_of(kind), name)
	doc.check_permission("read")
	doc.check_permission(ptype)
	if doc.docstatus != docstatus:
		frappe.throw(_("สถานะของเอกสารเปลี่ยนไปแล้ว โหลดหน้าใหม่แล้วลองอีกครั้ง"))
	return doc


@frappe.whitelist(methods=["POST"])
def cancel(kind, name, reason=None):
	from consbiz.site_docs import get_doc

	doc = load(kind, name, 1, "cancel")
	reason = (reason or "").strip()
	if not reason:
		frappe.throw(_("ระบุเหตุผลที่ยกเลิก"))
	after = following(doc)
	if after:
		frappe.throw(_("ยกเลิกไม่ได้ มีเอกสารต่อจากใบนี้แล้ว: {0} ยกเลิกหรือลบก่อน").format(", ".join(after)))
	# ใบแจ้งหนี้ที่มาจากใบเบิกงวด ผรม.: ใบเบิกอ้างใบนี้อยู่ และใบเบิกก็ยกเลิกก่อนไม่ได้ จึงพักการอ้างไว้ระหว่างยกเลิก
	claim = (
		frappe.db.get_value("Subcontract Claim", {"purchase_invoice": name, "docstatus": 1}, "name")
		if kind == "pi"
		else None
	)
	if claim:
		frappe.db.set_value("Subcontract Claim", claim, "purchase_invoice", None, update_modified=False)
	try:
		doc.cancel()
	except frappe.LinkExistsError as error:
		message = frappe.utils.strip_html(str(error))
		frappe.clear_last_message()
		frappe.throw(_("ยกเลิกไม่ได้ ยังมีเอกสารอื่นใช้ใบนี้อยู่: {0}").format(message))
	if claim:
		frappe.db.set_value("Subcontract Claim", claim, "purchase_invoice", name, update_modified=False)
	doc.db_set("custom_review_note", reason)
	who = frappe.utils.get_fullname()
	doc.add_comment("Info", _("{0} ยกเลิก: {1}").format(who, reason))
	doc_approval.notify(
		[doc.get("custom_sent_by"), doc.get("custom_signed_by"), doc.owner],
		doc,
		_("{0} ยกเลิก {1}: {2}").format(who, doc_approval.doc_title(doc), reason),
	)
	return get_doc(kind, name)


@frappe.whitelist(methods=["POST"])
def amend(kind, name):
	"""ร่างฉบับแก้ไข คืนเลขที่ใหม่ หน้าจอเปิดฟอร์มให้แก้ต่อ"""
	source = load(kind, name, 2, "amend")
	existing = amendment_of(source)
	if existing:
		frappe.throw(_("มีฉบับแก้ไขแล้ว: {0}").format(existing))
	doc = frappe.copy_doc(source)
	doc.docstatus = 0
	for row in doc.get_all_children():
		row.docstatus = 0
	doc.amended_from = source.name
	for field in APPROVAL_FIELDS:
		if doc.meta.has_field(field):
			doc.set(field, None)
	if kind == "mr" and not doc.custom_request_by and frappe.db.exists("Signature", source.owner):
		# ช่องว่าง = Frappe เติมผู้ที่กดให้ (ค่าเริ่มต้น __user) ซึ่งอาจไม่มีลายเซ็น: ผู้ขอคือผู้สร้างใบเดิม
		doc.custom_request_by = source.owner
	if kind == "pi":
		# วันที่เดิม (ไม่งั้น ERPNext เปลี่ยนเป็นวันนี้ แล้วกำหนดจ่ายเดิมอยู่ก่อนวันที่เอกสาร)
		doc.set_posting_time = 1
	doc.insert()
	if kind == "pi":
		frappe.db.set_value("Subcontract Claim", {"purchase_invoice": source.name, "docstatus": 1}, "purchase_invoice", doc.name)
	doc.add_comment("Info", _("{0} ทำฉบับแก้ไขจาก {1}").format(frappe.utils.get_fullname(), source.name))
	return {"name": doc.name}


def unlink_plan(doc, method=None):
	"""on_cancel ของใบขอซื้อ (ทุกทาง): แถวแผนวัสดุปลดเลขใบนี้ ไม่งั้นบันทึกแผนไม่ได้ (Frappe ไม่ให้อ้างใบที่ยกเลิก)
	ช่องนี้ใช้อ้างอิงอย่างเดียว สถานะขอซื้อของแผนคิดจากปริมาณ"""
	frappe.db.set_value("Construction Material Plan Item", {"material_request": doc.name}, "material_request", None)
