# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt, getdate, now_datetime

# ช่องที่เปลี่ยนได้ผ่าน consbiz/project_todo.py เท่านั้น (ตรวจสิทธิ์รายคำสั่งที่นั่น)
# read_only ใน DocType กันเฉพาะหน้าจอ ไม่กัน API ช่องที่ใช้ตัดสินสิทธิ์และเวลาจึงต้องอยู่ในนี้ด้วย (assigned_by = ผู้ตรวจงาน)
GUARDED = (
	"title",
	"project",
	"description",
	"status",
	"start_date",
	"due_date",
	"reference_doctype",
	"reference_name",
	"rework_count",
	"assigned_by",
	"assigned_on",
	"started_on",
	"submitted_by",
	"submitted_on",
	"reviewed_by",
	"done_on",
)


class ProjectTodo(Document):
	def before_insert(self):
		self.status = "Open"
		self.assigned_by = frappe.session.user
		self.assigned_on = now_datetime()
		self.rework_count = 0
		for field in ("started_on", "submitted_by", "submitted_on", "reviewed_by", "done_on"):
			self.set(field, None)

	def validate(self):
		self.guard_direct_edit()
		self.title = (self.title or "").strip()
		if not self.title:
			frappe.throw(_("กรุณาพิมพ์ว่าต้องทำอะไร"))
		seen = set()
		self.assignees = [r for r in self.assignees if r.user and not (r.user in seen or seen.add(r.user))]
		if not self.assignees:
			frappe.throw(_("กรุณาเลือกผู้รับผิดชอบ"))
		if self.start_date and self.due_date and getdate(self.start_date) > getdate(self.due_date):
			frappe.throw(_("วันเริ่มต้องไม่เกินกำหนดเสร็จ"))
		if not self.reference_name:
			self.reference_doctype = None
		self.set_progress()

	def guard_direct_edit(self):
		"""ผู้ใช้ทั่วไปมีสิทธิ์ write เพื่อแนบไฟล์ แต่แก้ช่องตรงๆ ไม่ได้ (ไม่งั้นข้ามขั้นตรวจงานได้)"""
		if self.flags.from_app or self.is_new() or "System Manager" in frappe.get_roles():
			return
		before = self.get_doc_before_save()
		if not before:
			return
		rows = lambda doc: (
			[r.user for r in doc.assignees],
			[(r.name, r.title, cint(r.done), r.done_by, str(r.done_on or "")) for r in doc.get("items")],
		)
		if rows(self) != rows(before) or any(self.has_value_changed(f) for f in GUARDED):
			frappe.throw(_("แก้งานนี้ที่หน้า งาน ใน ConsERP"), frappe.PermissionError)

	def set_progress(self):
		items = self.get("items")
		if items:
			self.progress = flt(sum(1 for r in items if cint(r.done)) / len(items) * 100, 2)
		else:
			self.progress = 100 if self.status == "Done" else 0
