# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


def find_duplicate_no(document_no, company, name=None):
	"""หนังสือเข้าอื่นของบริษัทเดียวกันที่ใช้เลขที่หนังสือนี้ (ไม่นับที่ยกเลิก และไม่ดูตัวพิมพ์เล็ก-ใหญ่/ช่องว่างหัวท้าย)"""
	document_no = (document_no or "").strip()
	if not document_no:
		return None
	filters = {"document_no": document_no, "company": company, "docstatus": ("<", 2)}
	if name:
		filters["name"] = ("!=", name)
	return frappe.db.get_value(
		"Letter In", filters, ["name", "title", "document_date", "docstatus"], as_dict=True
	)


def suggest_document_no(document_no, company, name=None):
	"""เลขที่ที่ยังว่าง: ต่อท้าย -2, -3, ... (ผู้ใช้เลือกใช้หรือกำหนดเองก็ได้)"""
	base = (document_no or "").strip()
	for i in range(2, 100):
		candidate = f"{base}-{i}"
		if not find_duplicate_no(candidate, company, name):
			return candidate
	return None


class LetterIn(Document):
	def before_insert(self):
		# ฉบับแก้ไข/สำเนาของหนังสือที่ปิดเรื่องแล้ว (มีวันที่เสร็จสิ้นติดมา) = เริ่มเรื่องใหม่
		if self.status == "เสร็จสิ้น" and (self.complete_date or self.amended_from):
			self.status = "รอเสนอ"
			self.complete_date = None

	def on_update_after_submit(self):
		# เสร็จสิ้น = ลงวันที่เสร็จสิ้น + ลบไฟล์แนบ (ตั้งสถานะจากแอปหรือระบบเต็มก็ได้ผลเหมือนกัน)
		from consbiz.saraban import on_done

		on_done(self)

	def validate(self):
		if self.docstatus == 0 and self.status == "เสร็จสิ้น":
			frappe.throw(_("ต้องลงรับหนังสือก่อน จึงบันทึกว่าเสร็จสิ้นได้"))
		self.document_no = (self.document_no or "").strip()
		# เลขที่หนังสือห้ามซ้ำในบริษัทเดียวกัน ตรวจเมื่อสร้างใหม่หรือเปลี่ยนเลข/บริษัท
		# (เอกสารเก่าที่ซ้ำอยู่แล้วยังแก้กำหนดตอบ/เสนออนุมัติได้)
		if self.is_new() or self.has_value_changed("document_no") or self.has_value_changed("company"):
			duplicate = find_duplicate_no(self.document_no, self.company, self.name)
			if duplicate:
				frappe.throw(
					_("เลขที่หนังสือ {0} ซ้ำกับ {1} ({2}) กรุณากำหนดเลขให้ต่างกัน เช่น {3}").format(
						frappe.bold(self.document_no),
						duplicate.name,
						duplicate.title or "-",
						suggest_document_no(self.document_no, self.company, self.name) or "-",
					),
					title=_("เลขที่หนังสือซ้ำ"),
				)
