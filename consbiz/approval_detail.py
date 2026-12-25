# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

"""รายละเอียดเอกสารในหน้าอนุมัติ (/conserp/approve, shared/approvals/ReviewBody.vue) ให้ตัดสินใจได้โดยไม่ต้องเปิดเอกสารเต็ม
เฉพาะเอกสารจัดซื้อ ใบเบิกงวด ใบงานเพิ่ม หนังสือเข้า (ใบลา ลงเวลา ใบเบิก ใช้ข้อมูลในแถวของ approvals.get_inbox + get_context)

คืนรูปแบบเดียวกันทุกชนิด: facts / help = [{label, value, date?}], items = [{title, note, amount}], totals = [{label, amount}],
files = [{name, file_name, file_url}], warning ป้ายข้อความเป็นไทย วันที่ส่งเป็นค่าดิบ หน้าเว็บจัดรูปแบบเอง"""

import frappe
from frappe import _
from frappe.utils import flt, strip_html

from consbiz import doc_approval

MAX_ITEMS = 100


def fact(label, value, date=False):
	return {"label": label, "value": value, "date": 1 if date else 0} if value not in (None, "") else None


def clean(rows):
	return [r for r in rows if r]


def qty(value):
	return f"{flt(value, 3):,.3f}".rstrip("0").rstrip(".")


def line(title, count, uom, rate, amount):
	return {"title": title, "note": f"{qty(count)} {uom or ''} × {flt(rate):,.2f}".replace("  ", " "), "amount": flt(amount)}


def totals(*rows):
	return [{"label": label, "amount": flt(amount)} for label, amount in rows if flt(amount)]


def project_name(project):
	return (frappe.db.get_value("Project", project, "project_name") or project) if project else None


def source_of(doc, field):
	"""เลขที่เอกสารต้นทางจากแถวรายการ (ไม่ซ้ำ)"""
	return ", ".join(dict.fromkeys(r.get(field) for r in doc.items if r.get(field)))


def purchase(doc):
	mr = doc.doctype == "Material Request"
	pi = doc.doctype == "Purchase Invoice"
	if mr:
		amounts = totals((_("ยอดก่อน VAT"), doc.get("custom_net_total")), (_("VAT"), doc.get("custom_vat")))
		total = doc.get("custom_grand_total")
	else:
		amounts = totals(
			(_("ยอดก่อน VAT"), doc.net_total),
			(_("VAT"), doc.total_taxes_and_charges),
		)
		total = doc.grand_total
	return {
		"total": flt(total),
		"facts": clean(
			[
				fact(_("ผู้ขาย"), None if mr else doc.supplier_name),
				fact(_("โครงการ"), project_name(doc.get("project") or doc.get("custom_project"))),
				fact(_("วันที่เอกสาร"), doc.get("posting_date") or doc.get("transaction_date"), True),
				fact(_("กำหนดจ่าย") if pi else _("ต้องการของ"), doc.get("due_date") if pi else doc.get("schedule_date"), True),
			]
		),
		"items": [line(r.item_name, r.qty, r.uom, r.rate, r.amount) for r in doc.items],
		"totals": amounts,
		"help": clean(
			[
				fact(_("ใบขอซื้อ"), None if mr else source_of(doc, "material_request")),
				fact(_("ใบสั่งซื้อ"), source_of(doc, "purchase_order") if pi else None),
				fact(_("เลขที่ใบแจ้งหนี้ผู้ขาย"), doc.get("bill_no") if pi else None),
				fact(_("เงื่อนไขชำระเงิน"), doc.get("payment_terms_template")),
				fact(_("หัก ณ ที่จ่าย"), money(doc.get("custom_wht_amount"))),
				fact(_("เงินประกันผลงาน"), money(doc.get("custom_retention_amount"))),
			]
		),
	}


def money(value):
	return f"{flt(value):,.2f}" if flt(value) else None


def claim(doc):
	over = [r.item_name for r in doc.items if r.qty and r.actual_progress is not None and r.wbs and flt(r.claimed_progress) > flt(r.actual_progress) + 0.01]
	agreement = frappe.db.get_value(
		"Subcontract Agreement", doc.subcontract_agreement, ["total_amount", "claimed_amount", "progress_percent"], as_dict=True
	)
	return {
		"total": flt(doc.net_amount),
		"total_label": _("ยอดจ่ายสุทธิ (ก่อน VAT)"),
		"facts": clean(
			[
				fact(_("งวดที่"), str(doc.claim_no or "")),
				fact(_("งวดงาน"), doc.milestone_description),
				fact(_("โครงการ"), project_name(doc.project)),
				fact(_("วันที่เบิก"), doc.posting_date, True),
				fact(_("งานตั้งแต่"), doc.period_from, True),
				fact(_("ถึง"), doc.period_to, True),
				fact(_("หมายเหตุ"), doc.remarks),
			]
		),
		"items": [line(r.item_name, r.qty, r.uom, r.rate, r.amount) for r in doc.items if flt(r.qty)],
		"totals": totals(
			(_("มูลค่างวดนี้"), doc.gross_amount),
			(_("หักคืนเงินล่วงหน้า"), -flt(doc.advance_recovery)),
			(_("หักเงินประกันผลงาน"), -flt(doc.retention_amount)),
			(_("หัก ณ ที่จ่าย"), -flt(doc.wht_amount)),
			(_("ค่าปรับ"), -flt(doc.penalty_amount)),
		),
		"help": clean(
			[
				fact(_("สัญญา"), doc.subcontract_agreement),
				fact(_("มูลค่าสัญญา"), money(agreement.total_amount)),
				fact(_("เบิกแล้วก่อนงวดนี้"), f"{flt(agreement.claimed_amount):,.2f} ({flt(agreement.progress_percent):.0f}%)"),
			]
		),
		"warning": _("เบิกเกินความคืบหน้าจริงในแผนงาน: {0}").format(", ".join(over)) if over else None,
	}


def variation(doc):
	return {
		"total": flt(doc.addition_amount),
		"total_label": _("มูลค่างานเพิ่ม"),
		"facts": clean(
			[
				fact(_("เหตุผล"), doc.reason),
				fact(_("แก้ไขครั้งที่"), str(doc.revision_no or "")),
				fact(_("โครงการ"), project_name(doc.project)),
				fact(_("วันที่"), doc.posting_date, True),
			]
		),
		"items": [line(r.item_name, r.qty, r.uom, r.rate, r.amount) for r in doc.items],
		"totals": [],
		"help": clean(
			[
				fact(_("สัญญา"), doc.subcontract_agreement),
				fact(_("มูลค่าสัญญาเดิม"), money(doc.previous_amount)),
				fact(_("มูลค่าสัญญาหลังเพิ่ม"), money(doc.revised_amount)),
				fact(_("งานเพิ่ม-ลดผู้ว่าจ้าง (VO)"), doc.variation_order),
				fact(_("ใบสั่งซื้อที่จะถูกแก้"), doc.purchase_order),
			]
		),
	}


def letter(doc):
	return {
		"facts": clean(
			[
				fact(_("เลขที่หนังสือ"), doc.document_no),
				fact(_("ลงวันที่"), doc.document_date, True),
				fact(_("วันที่รับ"), doc.receive_date, True),
				fact(_("ต้องตอบภายใน"), doc.due_date, True),
				fact(_("โครงการ"), project_name(doc.project)),
			]
		),
		"items": [],
		"totals": [],
		"help": [],
	}


BUILDERS = {
	"mr": purchase,
	"po": purchase,
	"pi": purchase,
	"sc_claim": claim,
	"sc_variation": variation,
	"letter": letter,
}


@frappe.whitelist()
def get_detail(kind, name):
	"""ผู้ที่อ่านเอกสารนั้นได้เท่านั้น สิทธิ์อนุมัติตรวจตอนกดในโมดูลเจ้าของ"""
	if kind not in BUILDERS:
		frappe.throw(_("ไม่รองรับเอกสารชนิดนี้"))
	doc = frappe.get_doc(doc_approval.INBOX_KINDS.get(kind) or "Letter In", name)
	doc.check_permission("read")
	out = {"total": 0, "total_label": None, "warning": None, **BUILDERS[kind](doc)}
	out["more_items"] = max(0, len(out["items"]) - MAX_ITEMS)
	out["items"] = out["items"][:MAX_ITEMS]
	for row in out["facts"]:
		if isinstance(row["value"], str):
			row["value"] = strip_html(row["value"])
	out["files"] = frappe.get_all(
		"File",
		filters={"attached_to_doctype": doc.doctype, "attached_to_name": doc.name, "is_folder": 0},
		fields=["name", "file_name", "file_url"],
		order_by="creation asc",
	)
	return out
