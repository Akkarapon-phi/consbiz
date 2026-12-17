# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class DailyWorkDetail(Document):
	pass


def wbs_with_details(doc):
	"""WBS ของงานที่มีงานย่อยกรอกไว้ (ชื่อ, หมายเหตุ หรือปริมาณ) งานเหล่านี้ลงปริมาณ/% เป็น 0 ได้
	(ทำงานย่อยแล้วแต่ยังไม่ถึงปริมาณที่คิดเป็นเงิน) ต้องตรงกับ has_details ใน ReportForm.vue"""
	return {
		(row.wbs or "").strip()
		for row in doc.get("details") or []
		if (row.detail or "").strip() or (row.remarks or "").strip() or flt(row.qty)
	}


def validate_details(doc):
	"""งานย่อยของ Daily Report / Daily Request (details): แถวว่างทิ้ง, wbs ต้องเป็นงานในเอกสาร, key ไม่ซ้ำ
	รูปถ่าย (Daily Report.photos) ที่อ้างงานย่อย (detail_key) ต้องตรงงานย่อยของ wbs เดียวกัน ไม่ตรง = เป็นรูปทั่วไปของงาน"""
	wbs_of_items = {(row.wbs or "").strip() for row in doc.items}
	rows, keys = [], set()
	for row in doc.get("details") or []:
		row.detail = (row.detail or "").strip() or None
		row.uom = (row.uom or "").strip() or None
		row.remarks = (row.remarks or "").strip() or None
		row.wbs = (row.wbs or "").strip()
		if not (row.detail or row.remarks or flt(row.qty)):
			continue
		if row.wbs not in wbs_of_items:
			frappe.throw(_("งานย่อย {0}: งาน WBS {1} ไม่อยู่ในรายงานนี้").format(row.detail or row.remarks, row.wbs))
		if not row.key or row.key in keys:
			row.key = frappe.generate_hash(length=10)
		keys.add(row.key)
		rows.append(row)
	if doc.get("details") is not None:
		doc.details = rows
		for idx, row in enumerate(doc.details, 1):
			row.idx = idx
	owner = {row.key: row.wbs for row in rows}
	for photo in doc.get("photos") or []:
		photo.detail_key = (photo.detail_key or "").strip() or None
		if photo.detail_key and owner.get(photo.detail_key) != photo.wbs:
			photo.detail_key = None
