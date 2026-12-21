# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

"""เปรียบเทียบงบประมาณ BOQ กับยอดสั่งซื้อ (PO) และยอดตั้งหนี้/ต้นทุนจริง (PI) รายโครงการ"""

import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	filters = frappe._dict(filters or {})
	boq_filters = {"docstatus": 1}
	if filters.company:
		boq_filters["company"] = filters.company
	if filters.boq:
		boq_filters["name"] = filters.boq

	boqs = frappe.get_list(
		"BOQ",
		filters=boq_filters,
		fields=["name", "company", "project", "customer", "total_material_cost", "total_labour_cost", "grand_total"],
		order_by="date desc, modified desc",
	)
	if not boqs:
		return get_columns(), []

	project_map = {}
	for p in frappe.get_all("Project", fields=["name", "project_name"]):
		project_map[p.name] = p.name
		if p.project_name:
			project_map[p.project_name.strip()] = p.name

	data = []
	for boq in boqs:
		linked_project = project_map.get((boq.project or "").strip())
		if filters.project and linked_project != filters.project:
			continue
		po_total = sum_by_project("Purchase Order", linked_project, "grand_total") if linked_project else 0.0
		pi_total = sum_by_project("Purchase Invoice", linked_project, "grand_total") if linked_project else 0.0
		budget = flt(boq.grand_total)
		variance = budget - pi_total
		pct_used = (pi_total / budget * 100.0) if budget else 0.0
		data.append(
			frappe._dict(
				boq=boq.name,
				project=linked_project or boq.project or "-",
				company=boq.company,
				material_budget=flt(boq.total_material_cost),
				labour_budget=flt(boq.total_labour_cost),
				budget=budget,
				ordered=po_total,
				actual=pi_total,
				variance=variance,
				pct_used=round(pct_used, 1),
			)
		)
	return get_columns(), data


def sum_by_project(doctype, project, field):
	if not project or not frappe.has_permission(doctype, "read"):
		return 0.0
	rows = frappe.get_list(
		doctype,
		filters={"docstatus": 1, "project": project},
		fields=[field],
		limit_page_length=0,
	)
	return flt(sum(flt(r.get(field)) for r in rows))


def get_columns():
	def cur(fieldname, label):
		return {"fieldname": fieldname, "label": label, "fieldtype": "Currency", "width": 130}

	return [
		{"fieldname": "boq", "label": _("BOQ"), "fieldtype": "Link", "options": "BOQ", "width": 150},
		{"fieldname": "project", "label": _("โครงการ"), "fieldtype": "Data", "width": 180},
		{"fieldname": "company", "label": _("บริษัท"), "fieldtype": "Link", "options": "Company", "width": 140},
		cur("material_budget", _("งบค่าวัสดุ")),
		cur("labour_budget", _("งบค่าแรง")),
		cur("budget", _("งบรวม BOQ")),
		cur("ordered", _("สั่งซื้อ (PO)")),
		cur("actual", _("ตั้งหนี้จริง (PI)")),
		cur("variance", _("งบคงเหลือ")),
		{"fieldname": "pct_used", "label": _("ใช้ไป (%)"), "fieldtype": "Percent", "width": 95},
	]
