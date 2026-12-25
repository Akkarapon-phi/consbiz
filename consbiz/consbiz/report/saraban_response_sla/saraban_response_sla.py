# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

"""ติดตามกำหนดตอบกลับหนังสือเข้า (Letter In SLA): แสดงวันคงเหลือ/เกินกำหนด"""

import frappe
from frappe import _
from frappe.utils import cint, date_diff, getdate, nowdate

from consbiz.saraban import LI_CLOSED


def execute(filters=None):
	filters = frappe._dict(filters or {})
	today = getdate(filters.as_of_date or nowdate())
	doc_filters = {
		"docstatus": 1,
		"status": ("not in", LI_CLOSED),
		"due_date": ("is", "set"),
	}
	for field in ("company", "project"):
		if filters.get(field):
			doc_filters[field] = filters.get(field)

	rows = frappe.get_list(
		"Letter In",
		filters=doc_filters,
		fields=["name", "document_no", "title", "project", "receiver_name", "receive_date", "due_date", "status"],
		order_by="due_date asc",
	)
	data = []
	for r in rows:
		days_left = date_diff(r.due_date, today)
		if cint(filters.only_overdue) and days_left >= 0:
			continue
		sla = (
			_("เกินกำหนด")
			if days_left < 0
			else _("ครบวันนี้")
			if days_left == 0
			else _("ใกล้ครบกำหนด")
			if days_left <= 3
			else _("ปกติ")
		)
		data.append(
			frappe._dict(
				name=r.name,
				document_no=r.document_no,
				title=r.title,
				project=r.project,
				receiver_name=r.receiver_name,
				receive_date=r.receive_date,
				due_date=r.due_date,
				days_left=days_left,
				status=r.status,
				sla=sla,
			)
		)
	return get_columns(), data


def get_columns():
	return [
		{"fieldname": "name", "label": _("เลขทะเบียน"), "fieldtype": "Link", "options": "Letter In", "width": 135},
		{"fieldname": "document_no", "label": _("เลขที่หนังสือ"), "fieldtype": "Data", "width": 135},
		{"fieldname": "title", "label": _("เรื่อง"), "fieldtype": "Data", "width": 230},
		{"fieldname": "project", "label": _("โครงการ"), "fieldtype": "Link", "options": "Project", "width": 120},
		{"fieldname": "receiver_name", "label": _("ผู้รับผิดชอบ"), "fieldtype": "Data", "width": 140},
		{"fieldname": "receive_date", "label": _("วันที่รับ"), "fieldtype": "Date", "width": 100},
		{"fieldname": "due_date", "label": _("กำหนดตอบ"), "fieldtype": "Date", "width": 100},
		{"fieldname": "days_left", "label": _("เหลือ (วัน)"), "fieldtype": "Int", "width": 85},
		{"fieldname": "status", "label": _("สถานะ"), "fieldtype": "Data", "width": 100},
		{"fieldname": "sla", "label": _("SLA"), "fieldtype": "Data", "width": 100},
	]
