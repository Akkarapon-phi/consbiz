# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

"""สรุปสัญญาจ้างเหมาช่วง: มูลค่าสัญญา งานเพิ่ม เบิกงวดสะสม คงเหลือ เงินประกัน เงินล่วงหน้า และค่าปรับ"""

import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	filters = frappe._dict(filters or {})
	doc_filters = {"docstatus": 1}
	for field in ("company", "project", "supplier"):
		if filters.get(field):
			doc_filters[field] = filters.get(field)

	rows = frappe.get_list(
		"Subcontract Agreement",
		filters=doc_filters,
		fields=[
			"name",
			"project",
			"supplier_name",
			"status",
			"original_amount",
			"variation_amount",
			"total_amount",
			"claimed_amount",
			"progress_percent",
			"retention_held",
			"advance_recovered",
			"penalty_total",
		],
		order_by="contract_date desc, modified desc",
	)
	data = []
	for r in rows:
		total = flt(r.total_amount)
		claimed = flt(r.claimed_amount)
		data.append(
			frappe._dict(
				name=r.name,
				project=r.project,
				supplier_name=r.supplier_name,
				status=r.status,
				original_amount=flt(r.original_amount),
				variation_amount=flt(r.variation_amount),
				total_amount=total,
				claimed_amount=claimed,
				remaining_amount=total - claimed,
				progress_percent=flt(r.progress_percent, 1),
				retention_held=flt(r.retention_held),
				advance_recovered=flt(r.advance_recovered),
				penalty_total=flt(r.penalty_total),
			)
		)
	return get_columns(), data


def get_columns():
	def cur(fieldname, label):
		return {"fieldname": fieldname, "label": label, "fieldtype": "Currency", "width": 120}

	return [
		{"fieldname": "name", "label": _("สัญญา"), "fieldtype": "Link", "options": "Subcontract Agreement", "width": 145},
		{"fieldname": "project", "label": _("โครงการ"), "fieldtype": "Link", "options": "Project", "width": 125},
		{"fieldname": "supplier_name", "label": _("ผู้รับจ้าง"), "fieldtype": "Data", "width": 170},
		{"fieldname": "status", "label": _("สถานะ"), "fieldtype": "Data", "width": 95},
		cur("original_amount", _("มูลค่าเดิม")),
		cur("variation_amount", _("งานเพิ่ม-ลด (VO)")),
		cur("total_amount", _("มูลค่าสุทธิ")),
		cur("claimed_amount", _("เบิกสะสม")),
		cur("remaining_amount", _("คงเหลือเบิก")),
		{"fieldname": "progress_percent", "label": _("ก้าวหน้า (%)"), "fieldtype": "Percent", "width": 95},
		cur("retention_held", _("หักประกัน")),
		cur("advance_recovered", _("คืนล่วงหน้า")),
		cur("penalty_total", _("ค่าปรับ")),
	]
