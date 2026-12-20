# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

"""เนื้อหาสัญญาจ้างเหมาช่วง (ตกลง 2026-12-19) ใช้ชุดเดียวกับสัญญาจ้างพนักงาน (consbiz/contract_terms.py kinds()["subcontract"])

แม่แบบ = Subcontract Agreement Template (ตั้งค่าหมวดจ้างเหมาช่วง แยกตามบริษัท) สัญญาคัดลอกเนื้อหาไปแก้เฉพาะฉบับ (Subcontract Agreement.terms)
ตัวแปร {{ key }} = VARIABLES ค่ามาจากสัญญาในระบบเสมอ (มูลค่า % ค่าปรับ = ตัวเลขที่ใช้หักเงินจริง)
ตัวแปรตาราง (BLOCKS) = ตารางรายการงาน / งวดงานที่ระบบสร้าง วางเป็นย่อหน้าเดี่ยวในเนื้อหา
"""

import json
from html import escape

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, date_diff, flt, fmt_money

from consbiz.utils import thai_baht_text, thai_date

DOCTYPE = "Subcontract Agreement"
TEMPLATE = "Subcontract Agreement Template"
HEADING = "สัญญาจ้างเหมาช่วงงานก่อสร้าง"

# key, ป้ายที่ผู้ใช้เห็น, ตัวอย่าง (หน้าแก้แม่แบบเมื่อยังไม่เลือกสัญญา)
VARIABLES = [
	("contract_no", "เลขที่สัญญา", "SCA-XX260001"),
	("contract_date", "วันที่ทำสัญญา", "15 ธันวาคม 2569"),
	("signed_at", "สถานที่ทำสัญญา (ทำที่)", "บริษัท ตัวอย่างก่อสร้าง จำกัด"),
	("company", "ชื่อผู้ว่าจ้าง (บริษัท)", "บริษัท ตัวอย่างก่อสร้าง จำกัด"),
	("company_address", "ที่อยู่ผู้ว่าจ้าง", "99 ถนนตัวอย่าง แขวงตัวอย่าง เขตตัวอย่าง กรุงเทพมหานคร 10000"),
	("company_tax_id", "เลขผู้เสียภาษีผู้ว่าจ้าง", "0-1055-12345-67-8"),
	("employer_signer", "ผู้ลงนามฝ่ายผู้ว่าจ้าง", "นายใหญ่ ตัวอย่าง"),
	("contractor_name", "ชื่อผู้รับจ้าง", "ห้างหุ้นส่วนจำกัด ช่างดี ก่อสร้าง"),
	("contractor_address", "ที่อยู่ผู้รับจ้าง", "12/3 หมู่ 4 ตำบลบางพูด อำเภอปากเกร็ด จังหวัดนนทบุรี 11120"),
	("contractor_tax_id", "เลขผู้เสียภาษี/บัตรประชาชนผู้รับจ้าง", "0-1035-55555-12-1"),
	("contractor_signer", "ผู้ลงนามฝ่ายผู้รับจ้าง", "นายช่าง ดีมาก"),
	("project_name", "ชื่อโครงการ", "อาคารพักอาศัย 5 ชั้น"),
	("project_location", "สถานที่ก่อสร้าง", "ตำบลบางพูด อำเภอปากเกร็ด จังหวัดนนทบุรี"),
	("project_owner", "เจ้าของโครงการ (ผู้ว่าจ้างหลัก)", "บริษัท เจ้าของงาน จำกัด"),
	("work_title", "งานที่จ้าง", "งานผนังก่ออิฐฉาบปูน อาคาร A"),
	("start_date", "วันเริ่มงาน", "2 มกราคม 2570"),
	("end_date", "วันแล้วเสร็จตามสัญญา", "31 มีนาคม 2570"),
	("duration_days", "ระยะเวลาทำงาน (วัน)", "89"),
	("total_amount", "มูลค่าสัญญา (ตัวเลข)", "1,250,000.00"),
	("total_amount_text", "มูลค่าสัญญา (ตัวอักษร)", "หนึ่งล้านสองแสนห้าหมื่นบาทถ้วน"),
	("items_table", "ตารางรายการงาน", ""),
	("billing_method", "วิธีเบิกเงิน", "เบิกตามงวดงานที่กำหนดในตารางงวดงาน"),
	("milestones_table", "ตารางงวดงาน", ""),
	("advance_percent", "เงินล่วงหน้า (%)", "10"),
	("advance_amount", "เงินล่วงหน้า (ตัวเลข)", "125,000.00"),
	("advance_amount_text", "เงินล่วงหน้า (ตัวอักษร)", "หนึ่งแสนสองหมื่นห้าพันบาทถ้วน"),
	("advance_recovery_percent", "หักคืนเงินล่วงหน้าต่องวด (%)", "10"),
	("retention_percent", "เงินประกันผลงาน (%)", "5"),
	("retention_cap_percent", "เพดานเงินประกันผลงาน (% ของมูลค่าสัญญา)", "5"),
	("wht_percent", "หัก ณ ที่จ่าย (%)", "3"),
	("penalty_per_day", "ค่าปรับต่อวัน (ตัวเลข)", "1,250.00"),
	("penalty_per_day_text", "ค่าปรับต่อวัน (ตัวอักษร)", "หนึ่งพันสองร้อยห้าสิบบาทถ้วน"),
	("warranty_days", "ระยะรับประกันผลงาน (วัน)", "365"),
	# ส่วนเงื่อนไข (contract_terms.apply_conditions): สัญญาไม่มีค่านั้น = ทั้งส่วนพิมพ์เป็น "-ไม่มี-"
	("if_advance", "เริ่มส่วน: ถ้ามีเงินล่วงหน้า", ""),
	("if_retention", "เริ่มส่วน: ถ้ามีเงินประกันผลงาน", ""),
	("if_penalty", "เริ่มส่วน: ถ้ามีค่าปรับ", ""),
	("if_warranty", "เริ่มส่วน: ถ้ามีระยะรับประกัน", ""),
	("end_if", "จบส่วน (ไม่มี = พิมพ์ -ไม่มี-)", ""),
]
# ตัวเริ่มส่วนเงื่อนไข → ตัวแปรที่ต้องมีค่า (ร้อยละ/จำนวน 0 = ค่าว่าง)
CONDITIONS = {
	"if_advance": "advance_percent",
	"if_retention": "retention_percent",
	"if_penalty": "penalty_per_day",
	"if_warranty": "warranty_days",
}
BLOCKS = {"items_table": "ตารางรายการงาน", "milestones_table": "ตารางงวดงาน"}
BILLING = {
	"Measured": "เบิกตามปริมาณงานที่ทำแล้วเสร็จจริงในแต่ละงวด คูณด้วยราคาต่อหน่วยตามตารางรายการงาน",
	"Milestone": "เบิกตามงวดงานที่กำหนดในตารางงวดงาน",
}

SAMPLE_ITEMS = [
	{"wbs": "2.1", "item_name": "ก่ออิฐมอญครึ่งแผ่น", "qty": 1800, "uom": "ตร.ม.", "rate": 350},
	{"wbs": "2.2", "item_name": "ฉาบปูนผนังภายใน", "qty": 3100, "uom": "ตร.ม.", "rate": 200},
]
SAMPLE_MILESTONES = [
	{"description": "งานก่ออิฐชั้น 1-2 แล้วเสร็จ", "percent": 40, "condition": "ผู้ควบคุมงานตรวจรับแล้ว"},
	{"description": "งานก่ออิฐชั้น 3-5 แล้วเสร็จ", "percent": 35, "condition": "ผู้ควบคุมงานตรวจรับแล้ว"},
	{"description": "งานฉาบทั้งหมดแล้วเสร็จ", "percent": 25, "condition": "ส่งมอบงานครบถ้วน"},
]


def number(value):
	"""ร้อยละ/จำนวนวัน: 5.0 → "5" 2.5 → "2.5" """
	value = flt(value)
	return f"{value:,.2f}".rstrip("0").rstrip(".") if value else ""


def money(value):
	return fmt_money(flt(value), 2) if flt(value) else ""


def amount_of(row):
	return flt(row.get("qty")) * flt(row.get("rate"))


def items_table(items):
	"""ตารางรายการงาน: งานหลักก่อน แล้วงานเพิ่มแนบท้ายตามใบงานเพิ่ม รวมก่อน VAT"""
	if not items:
		return ""
	rows, no, group = [], 0, None
	for row in items:
		if row.get("variation") and row.get("variation") != group:
			group = row.get("variation")
			rows.append(f'<tr class="ec-group"><td colspan="6">งานเพิ่มแนบท้าย {escape(group)}</td></tr>')
		no += 1
		rows.append(
			f'<tr><td class="ec-c">{no}</td><td>{escape(row.get("item_name") or "")}</td>'
			f'<td class="ec-num">{escape(number(row.get("qty")))}</td><td class="ec-c">{escape(row.get("uom") or "")}</td>'
			f'<td class="ec-num">{escape(fmt_money(flt(row.get("rate")), 2))}</td>'
			f'<td class="ec-num">{escape(fmt_money(amount_of(row), 2))}</td></tr>'
		)
	total = sum(amount_of(row) for row in items)
	return (
		'<table class="ec-table"><thead><tr><th>ลำดับ</th><th>รายการ</th><th>ปริมาณ</th><th>หน่วย</th>'
		"<th>ราคาต่อหน่วย (บาท)</th><th>จำนวนเงิน (บาท)</th></tr></thead>"
		f'<tbody>{"".join(rows)}</tbody>'
		f'<tfoot><tr><td colspan="5" class="ec-num">รวมเป็นเงิน (ไม่รวมภาษีมูลค่าเพิ่ม)</td>'
		f'<td class="ec-num">{escape(fmt_money(total, 2))}</td></tr></tfoot></table>'
	)


def milestones_table(milestones, base):
	"""ตารางงวดงาน (วิธีเบิกตามงวด) จำนวนเงิน = % x มูลค่างานหลัก (ไม่รวมงานเพิ่มแนบท้าย)"""
	if not milestones:
		return ""
	rows = []
	for i, m in enumerate(milestones, 1):
		rows.append(
			f'<tr><td class="ec-c">{i}</td><td>{escape(m.get("description") or "")}</td>'
			f'<td class="ec-num">{escape(number(m.get("percent")))}</td>'
			f'<td class="ec-num">{escape(fmt_money(base * flt(m.get("percent")) / 100, 2))}</td>'
			f'<td class="ec-c">{escape(thai_date(m.get("target_date")) if m.get("target_date") else "-")}</td>'
			f'<td>{escape(m.get("condition") or "")}</td></tr>'
		)
	percent = sum(flt(m.get("percent")) for m in milestones)
	return (
		'<table class="ec-table"><thead><tr><th>งวดที่</th><th>รายละเอียดงาน</th><th>ร้อยละ</th>'
		"<th>จำนวนเงิน (บาท)</th><th>กำหนดแล้วเสร็จ</th><th>เงื่อนไขการเบิก</th></tr></thead>"
		f'<tbody>{"".join(rows)}</tbody>'
		f'<tfoot><tr><td colspan="2" class="ec-num">รวม</td><td class="ec-num">{escape(number(percent))}</td>'
		f'<td class="ec-num">{escape(fmt_money(base * percent / 100, 2))}</td><td colspan="2"></td></tr></tfoot></table>'
	)


def one_line(text):
	return " ".join(str(text or "").split())


def supplier_address(supplier):
	"""ที่อยู่หลักของผู้รับจ้าง (Address ที่ผูกกับ Supplier) เป็นบรรทัดเดียว"""
	from frappe.contacts.doctype.address.address import get_default_address

	name = get_default_address("Supplier", supplier)
	if not name:
		return ""
	a = frappe.db.get_value("Address", name, ["address_line1", "address_line2", "city", "state", "pincode"], as_dict=True)
	return one_line(" ".join(x for x in (a.address_line1, a.address_line2, a.city, a.state, a.pincode) if x)) if a else ""


def project_location(project, company):
	"""สถานที่ก่อสร้าง = ที่อยู่คลังของโครงการ (หน้า ข้อมูลโครงการ > สถานที่)"""
	from consbiz.site_stock import project_warehouse
	from consbiz.warehouse_delivery import get_warehouse_delivery

	warehouse = project_warehouse(project, company)
	return one_line(" ".join(get_warehouse_delivery(warehouse).place)) if warehouse else ""


def context_of(doc):
	"""ค่าของตัวแปรจากสัญญา (Document หรือ dict จากหน้าแอปที่ยังไม่บันทึก แถวเป็น dict ได้)"""
	from consbiz.contract_terms import format_tax_id, full_company_name

	company = doc.get("company")
	project = doc.get("project")
	items = [r if isinstance(r, dict) else r.as_dict() for r in (doc.get("items") or [])]
	milestones = [m if isinstance(m, dict) else m.as_dict() for m in (doc.get("milestones") or [])]
	total = sum(amount_of(r) for r in items)
	main_total = sum(amount_of(r) for r in items if not r.get("variation"))
	advance = total * flt(doc.get("advance_percent")) / 100
	supplier = frappe._dict()
	if doc.get("supplier"):
		supplier = frappe.db.get_value("Supplier", doc.supplier, ["supplier_name", "tax_id"], as_dict=True) or frappe._dict()
	plan = doc.get("construction_management") or (project and frappe.db.get_value("Construction Management", {"project": project}, "name"))
	name = doc.get("name")
	saved = name and not str(name).startswith("new-")
	days = date_diff(doc.end_date, doc.start_date) + 1 if doc.get("start_date") and doc.get("end_date") else 0
	retention = flt(doc.get("retention_percent"))
	return with_markers({
		"contract_no": doc.get("contract_no") or (name if saved else ""),
		"contract_date": thai_date(doc.get("contract_date")),
		# ทำที่ (ตกลง 2026-12-19 ตามตัวอย่างสัญญาจริง) ว่าง = ชื่อเต็มบริษัทผู้ว่าจ้าง
		"signed_at": doc.get("signed_at") or (company and full_company_name(company)),
		"company": company and full_company_name(company),
		"company_address": company and one_line(frappe.db.get_value("Company", company, "custom_company_address")),
		"company_tax_id": company and format_tax_id(frappe.db.get_value("Company", company, "tax_id")),
		"employer_signer": doc.get("employer_signer"),
		"contractor_name": supplier.supplier_name or doc.get("supplier_name"),
		"contractor_address": doc.get("supplier") and supplier_address(doc.supplier),
		"contractor_tax_id": format_tax_id(supplier.tax_id),
		"contractor_signer": doc.get("contractor_signer"),
		"project_name": project and frappe.db.get_value("Project", project, "project_name"),
		"project_location": project and project_location(project, company),
		"project_owner": plan and frappe.db.get_value("Construction Management", plan, "employer"),
		"work_title": doc.get("title"),
		"start_date": thai_date(doc.get("start_date")),
		"end_date": thai_date(doc.get("end_date")),
		"duration_days": str(days) if days > 0 else "",
		"total_amount": money(total),
		"total_amount_text": thai_baht_text(total) if total else "",
		"items_table": items_table(items),
		"billing_method": BILLING.get(doc.get("billing_method") or "Measured"),
		"milestones_table": milestones_table(milestones, main_total) if doc.get("billing_method") == "Milestone" else "",
		"advance_percent": number(doc.get("advance_percent")),
		"advance_amount": money(advance),
		"advance_amount_text": thai_baht_text(advance) if advance else "",
		"advance_recovery_percent": number(doc.get("advance_recovery_percent")),
		"retention_percent": number(retention),
		# ไม่ตั้งเพดาน = หักไม่เกินร้อยละเดียวกับที่หักต่องวด (ยอดหักรวมไม่เกิน % ของมูลค่าสัญญาอยู่แล้ว)
		"retention_cap_percent": number(doc.get("retention_cap_percent") or retention),
		"wht_percent": number(doc.get("wht_percent")),
		"penalty_per_day": money(doc.get("penalty_per_day")),
		"penalty_per_day_text": thai_baht_text(flt(doc.get("penalty_per_day"))) if flt(doc.get("penalty_per_day")) else "",
		"warranty_days": str(cint(doc.get("warranty_days"))) if cint(doc.get("warranty_days")) else "",
	})


def with_markers(context):
	"""ค่าป้ายตัวคั่นส่วนเงื่อนไขในช่องแก้ (ปุ่ม "แสดงค่าจริง") ตอนพิมพ์ตัวคั่นไม่แสดง"""
	for key, source in CONDITIONS.items():
		context[key] = "มี" if context.get(source) else "ไม่มี → พิมพ์ -ไม่มี-"
	context["end_if"] = "จบส่วน"
	return context


def sample_context():
	out = {key: sample for key, _label, sample in VARIABLES}
	out["items_table"] = items_table(SAMPLE_ITEMS)
	out["milestones_table"] = milestones_table(SAMPLE_MILESTONES, sum(amount_of(r) for r in SAMPLE_ITEMS))
	return with_markers(out)


AGREEMENT_FIELDS = (
	"name", "title", "supplier", "supplier_name", "contract_no", "project", "company", "construction_management", "contract_date",
	"start_date", "end_date", "billing_method", "retention_percent", "retention_cap_percent", "wht_percent", "advance_percent",
	"advance_recovery_percent", "penalty_per_day", "warranty_days", "contractor_signer", "signed_at",
	"contract_template", "heading", "employer_signer", "witnesses", "terms", "layout", "items", "milestones",
)
TEMPLATE_FIELDS = ("company", "heading", "employer_signer", "witnesses", "terms", "layout")


def preview(data):
	"""(doc, context) ของตัวอย่าง: หน้าสัญญา = ข้อมูลที่ยังไม่บันทึก / หน้าแม่แบบ (sample) = ค่าตัวอย่าง หรือสัญญาจริงที่เลือกมาดู"""
	if not data.get("sample"):
		doc = frappe._dict({key: data.get(key) for key in AGREEMENT_FIELDS})
		return doc, context_of(doc)
	doc = frappe._dict({key: data.get(key) for key in TEMPLATE_FIELDS})
	if data.get("agreement"):
		agreement = frappe.get_doc(DOCTYPE, data.agreement)
		agreement.check_permission("read")
		context = context_of(agreement)
		sample = sample_context()
		context = {key: v if v not in (None, "") else sample[key] for key, v in context.items()}
		doc.company = doc.company or agreement.company
	else:
		context = sample_context()
	if doc.employer_signer:
		context["employer_signer"] = doc.employer_signer
	return doc, context


def with_default(doc):
	"""สัญญาที่ยังไม่มีเนื้อหา (เช่น อนุมัติก่อนมีระบบเนื้อหาสัญญา แก้ไม่ได้แล้ว) พิมพ์ด้วยแม่แบบเริ่มต้นของบริษัท ไม่บันทึกลงสัญญา"""
	from consbiz.contract_terms import default_template

	if doc.get("terms"):
		return doc
	name = default_template(doc.get("company"), "subcontract")
	if not name:
		return doc
	t = frappe.db.get_value(TEMPLATE, name, ["heading", "employer_signer", "witnesses", "terms", "layout"], as_dict=True)
	out = frappe._dict(doc.as_dict() if isinstance(doc, Document) else doc)
	out.update({k: out.get(k) or t[k] for k in ("heading", "employer_signer", "terms", "layout")})
	out.witnesses = t.witnesses if out.get("witnesses") is None else out.witnesses
	return out


KIND = frappe._dict(
	key="subcontract",
	doctype=DOCTYPE,
	template=TEMPLATE,
	variables=VARIABLES,
	blocks=BLOCKS,
	heading=HEADING,
	context=context_of,
	sample=sample_context,
	preview=preview,
	prepare=with_default,
	# หัวสัญญาแบบตัวอย่างสัญญาจริง: ชื่อเอกสาร / สัญญาเลขที่ + ทำที่ ชิดขวา / วันที่ กึ่งกลาง
	meta="stacked",
	conditions=CONDITIONS,
	parties=("ผู้ว่าจ้าง", "ผู้รับจ้าง"),
	signers=("employer_signer", "contractor_signer"),
	every_page="both",
	employer_label="ผู้ลงนามฝ่ายผู้ว่าจ้าง",
	footer_hint="ผู้ว่าจ้างและผู้รับจ้างลงชื่อทุกหน้า พยานเฉพาะหน้าสุดท้าย (ปิด = ลงชื่อท้ายเนื้อหาครั้งเดียว)",
	sample_doctype=DOCTYPE,
	write_roles="Purchase Manager / Projects Manager / System Manager",
)


def apply_default(doc):
	"""สัญญาใหม่ที่ยังไม่มีเนื้อหา: คัดลอกแม่แบบเริ่มต้นของบริษัท (ไม่มีแม่แบบ = เว้นว่าง พิมพ์ไม่ได้จนกว่าจะเลือก)"""
	from consbiz.contract_terms import apply_template, default_template

	if doc.get("terms"):
		return
	name = doc.get("contract_template") or default_template(doc.get("company"), "subcontract")
	if name:
		apply_template(doc, name, "subcontract")


def validate(doc):
	"""Subcontract Agreement.validate: ตัวแปรในเนื้อหาต้องรู้จัก หน้ากระดาษเก็บแบบสะอาด"""
	from consbiz.contract_terms import condition_errors, layout_of, unknown_variables

	unknown = unknown_variables(doc.terms, "subcontract")
	if unknown:
		frappe.throw(_("เนื้อหาสัญญามีตัวแปรที่ระบบไม่รู้จัก: {0}").format(", ".join(unknown)))
	error = condition_errors(doc.terms, "subcontract")
	if error:
		frappe.throw(error)
	if doc.terms and doc.layout:
		doc.layout = json.dumps(layout_of(doc.layout))
