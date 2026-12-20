# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class LetterOut(Document):
	def validate(self):
		from consbiz.saraban import DONE

		if self.docstatus == 0 and self.document_status == DONE:
			frappe.throw(_("ต้องยืนยันหนังสือก่อน จึงบันทึกว่าเสร็จสิ้นได้"))

	def on_update_after_submit(self):
		# เสร็จสิ้น = ลงวันที่เสร็จสิ้น + ลบไฟล์แนบ (ไฟล์แนบใช้ตรวจสอบระหว่างดำเนินการเท่านั้น)
		from consbiz.saraban import on_done

		on_done(self)
