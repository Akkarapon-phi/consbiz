# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

"""อายุเงินประกันผลงาน (Retention Receivable / Retention Payable) แยกช่วงยังไม่ครบกำหนด และเกินกำหนด"""

import frappe
from frappe import _
from frappe.utils import date_diff, flt, getdate, nowdate


def bucket_of(days_overdue):
	if days_overdue <= 0:
		return "not_due"
	if days_overdue <= 30:
		return "d_1_30"
	if days_overdue <= 60:
		return "d_31_60"
	if days_overdue <= 90:
		return "d_61_90"
	return "d_90_plus"


def execute(filters=None):
	filters = frappe._dict(filters or {})
	as_of = getdate(filters.as_of_date or nowdate())
	sides = (
		[("Retention Receivable", "รับคืน (ลูกค้า)", "customer")]
		if filters.side == "Receivable"
		else [("Retention Payable", "จ่ายคืน (ผู้รับจ้าง)", "supplier")]
		if filters.side == "Payable"
		else [
			("Retention Receivable", "รับคืน (ลูกค้า)", "customer"),
			("Retention Payable", "จ่ายคืน (ผู้รับจ้าง)", "supplier"),
		]
	)
	data = []
	for doctype, side_label, party_field in sides:
		if not frappe.has_permission(doctype, "read"):
			continue
		doc_filters = {"docstatus": 1, "outstanding_amount": (">", 0)}
		if filters.company:
			doc_filters["company"] = filters.company
		if filters.project:
			doc_filters["project"] = filters.project
		for r in frappe.get_list(
			doctype,
			filters=doc_filters,
			fields=["name", "project", party_field, "posting_date", "due_date", "outstanding_amount", "status"],
			order_by="due_date asc",
		):
			days_overdue = date_diff(as_of, r.due_date) if r.due_date else 0
			bucket = bucket_of(days_overdue)
			amount = flt(r.outstanding_amount)
			row = frappe._dict(
				side=_(side_label),
				name=r.name,
				project=r.project,
				party=r.get(party_field),
				due_date=r.due_date,
				days_overdue=max(0, days_overdue),
				outstanding_amount=amount,
				not_due=amount if bucket == "not_due" else 0.0,
				d_1_30=amount if bucket == "d_1_30" else 0.0,
				d_31_60=amount if bucket == "d_31_60" else 0.0,
				d_61_90=amount if bucket == "d_61_90" else 0.0,
				d_90_plus=amount if bucket == "d_90_plus" else 0.0,
			)
			data.append(row)
	return get_columns(), data


def get_columns():
	def cur(fieldname, label):
		return {"fieldname": fieldname, "label": label, "fieldtype": "Currency", "width": 115}

	return [
		{"fieldname": "side", "label": _("ฝั่ง"), "fieldtype": "Data", "width": 120},
		{"fieldname": "name", "label": _("เลขที่"), "fieldtype": "Data", "width": 140},
		{"fieldname": "project", "label": _("โครงการ"), "fieldtype": "Link", "options": "Project", "width": 120},
		{"fieldname": "party", "label": _("คู่ค้า"), "fieldtype": "Data", "width": 160},
		{"fieldname": "due_date", "label": _("ครบกำหนด"), "fieldtype": "Date", "width": 100},
		{"fieldname": "days_overdue", "label": _("เกิน (วัน)"), "fieldtype": "Int", "width": 80},
		cur("outstanding_amount", _("คงเหลือ")),
		cur("not_due", _("ยังไม่ครบ")),
		cur("d_1_30", _("1–30 วัน")),
		cur("d_31_60", _("31–60 วัน")),
		cur("d_61_90", _("61–90 วัน")),
		cur("d_90_plus", _("> 90 วัน")),
	]
