# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

"""หมวดจัดซื้อ (buy) และขาย (sell) ของแอปหน้างาน (/site/buy, /site/sell) ใช้เอกสารมาตรฐานของ ERPNext

- จัดซื้อ: ขอซื้อ (Material Request ประเภท Purchase) → สั่งซื้อ (Purchase Order) → ใบแจ้งหนี้ซื้อ (Purchase Invoice)
- ขาย: ใบเสนอราคา (Quotation) → ใบสั่งขาย (Sales Order) → ใบแจ้งหนี้ขาย (Sales Invoice)
แอปทำได้: ดูรายการ/รายละเอียด, ติดตามเอกสารต้นทาง-ปลายทาง, ส่งเอกสารร่าง (Submit), PDF
สร้าง/แก้ไขร่าง และสร้างเอกสารถัดไป (ขอซื้อ → สั่งซื้อ → แจ้งหนี้, เสนอราคา → สั่งขาย → แจ้งหนี้) ด้วย mapper ของ ERPNext
(ช่องที่แอปไม่แสดง เช่น หัก ณ ที่จ่าย/เงินประกัน คงค่าจาก mapper หรือแก้ในระบบเต็ม)
ขอบเขต: โครงการที่เลือก (ช่องโครงการของเอกสาร) หรือทุกโครงการ (Quotation ไม่มีช่องโครงการ = ทุกโครงการเสมอ)
สิทธิ์ตามเอกสารแต่ละชนิด (get_list / get_doc ตรวจสิทธิ์ของผู้ใช้เอง)
"""

import re

import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, getdate, nowdate

from consbiz import advanced_filter, row_social, store_app
from consbiz.utils import parse_json_arg
from consbiz.warehouse_delivery import get_doc_delivery

PAGE = 30
SOON_DAYS = 7

PO_RECEIVE = {"docstatus": 1, "status": ("in", ("To Receive and Bill", "To Receive"))}
SO_DELIVER = {"docstatus": 1, "status": ("in", ("To Deliver and Bill", "To Deliver"))}

# kind → ค่าของเอกสาร (todo = รอดำเนินการ ต่อจากเอกสารนี้)
# tabs = แท็บเพิ่มของรายการแบบมือถือใหม่ (late = เพิ่มเงื่อนไขเลยกำหนดให้เอง ใน list_filters)
DOCS = {
	"mr": {
		"doctype": "Material Request",
		"section": "buy",
		"project": "custom_project",
		"party": None,
		"date": "transaction_date",
		"due": "schedule_date",
		"amount": "custom_grand_total",
		"progress": ("per_ordered", "per_received"),
		"extra": ("material_request_type",),
		# ซื้อเอง + ผู้ว่าจ้างจัดหา (วัตถุประสงค์อื่น เช่น โอน/เบิก ไม่ใช่งานจัดซื้อ)
		"base": {"material_request_type": ("in", ("Purchase", "Customer Provided"))},
		"todo": {"docstatus": 1, "status": ("in", ("Pending", "Partially Ordered"))},
	},
	"po": {
		"doctype": "Purchase Order",
		"section": "buy",
		"project": "project",
		"party": "supplier_name",
		"date": "transaction_date",
		"due": "schedule_date",
		"amount": "grand_total",
		"progress": ("per_received", "per_billed"),
		"todo": {"docstatus": 1, "status": ("in", ("To Receive and Bill", "To Receive", "To Bill"))},
		"tabs": {"late": PO_RECEIVE, "recv": PO_RECEIVE, "bill": {"docstatus": 1, "status": "To Bill"}},
	},
	"pi": {
		"doctype": "Purchase Invoice",
		"section": "buy",
		"project": "project",
		"party": "supplier_name",
		"date": "posting_date",
		"due": "due_date",
		"amount": "grand_total",
		"outstanding": "outstanding_amount",
		"extra": ("bill_no",),
		"todo": {"docstatus": 1, "outstanding_amount": (">", 0)},
		"tabs": {"late": {"docstatus": 1, "outstanding_amount": (">", 0)}},
	},
	"qtn": {
		"doctype": "Quotation",
		"section": "sell",
		"project": None,
		"party": "customer_name",
		"date": "transaction_date",
		"due": "valid_till",
		"amount": "grand_total",
		"todo": {"docstatus": 1, "status": ("in", ("Open", "Replied", "Partially Ordered"))},
	},
	"so": {
		"doctype": "Sales Order",
		"section": "sell",
		"project": "project",
		"party": "customer_name",
		"date": "transaction_date",
		"due": "delivery_date",
		"amount": "grand_total",
		"progress": ("per_delivered", "per_billed"),
		"todo": {"docstatus": 1, "status": ("in", ("To Deliver and Bill", "To Deliver", "To Bill"))},
		"tabs": {"late": SO_DELIVER},
	},
	"si": {
		"doctype": "Sales Invoice",
		"section": "sell",
		"project": "project",
		"party": "customer_name",
		"date": "posting_date",
		"due": "due_date",
		"amount": "grand_total",
		"outstanding": "outstanding_amount",
		"todo": {"docstatus": 1, "outstanding_amount": (">", 0)},
		"tabs": {"late": {"docstatus": 1, "outstanding_amount": (">", 0)}},
	},
}
KIND_OF = {config["doctype"]: kind for kind, config in DOCS.items()}
# ชนิดที่มีขั้นอนุมัติ/ลงนาม (consbiz/doc_approval.py FLOWS) = แท็บ "รออนุมัติ/รอลงนาม" ในรายการ
APPROVAL_DOCTYPES = ("Material Request", "Purchase Order", "Purchase Invoice")
# ช่องลิงก์คู่ค้า (กรองตามผู้ขาย/ลูกค้าที่เลือก) config["party"] เป็นชื่อสำหรับแสดง
PARTY_LINK = {
	"Purchase Order": "supplier",
	"Purchase Invoice": "supplier",
	"Quotation": "party_name",
	"Sales Order": "customer",
	"Sales Invoice": "customer",
}

# สถานะของ ERPNext → (ป้าย, tone ของแอป) ชนิดที่ความหมายต่างกันระบุแยก
STATUS = {
	"Draft": ("ร่าง", "gray"),
	"Cancelled": ("ยกเลิก", "gray"),
	"Pending": ("รอสั่งซื้อ", "amber"),
	"Partially Ordered": ("สั่งบางส่วน", "blue"),
	"Ordered": ("สั่งครบแล้ว", "green"),
	"Partially Received": ("รับบางส่วน", "blue"),
	"Received": ("รับครบแล้ว", "green"),
	"Stopped": ("หยุด", "gray"),
	"Issued": ("เบิกแล้ว", "green"),
	"Transferred": ("โอนแล้ว", "green"),
	"On Hold": ("พักไว้", "gray"),
	"To Pay": ("รอชำระ", "amber"),
	"To Receive and Bill": ("รอรับของ/วางบิล", "amber"),
	"To Receive": ("รอรับของ", "amber"),
	"To Bill": ("รอวางบิล", "amber"),
	"To Deliver and Bill": ("รอส่งมอบ/วางบิล", "amber"),
	"To Deliver": ("รอส่งมอบ", "amber"),
	"Completed": ("เสร็จสิ้น", "green"),
	"Closed": ("ปิดแล้ว", "gray"),
	"Delivered": ("ส่งตรงแล้ว", "green"),
	"Submitted": ("ส่งแล้ว", "green"),
	"Paid": ("ชำระแล้ว", "green"),
	"Partly Paid": ("ชำระบางส่วน", "blue"),
	"Unpaid": ("ยังไม่ชำระ", "amber"),
	"Overdue": ("เกินกำหนด", "rose"),
	"Return": ("ใบลดหนี้", "gray"),
	"Debit Note Issued": ("ออกใบลดหนี้แล้ว", "gray"),
	"Credit Note Issued": ("ออกใบลดหนี้แล้ว", "gray"),
	"Unpaid and Discounted": ("ยังไม่ชำระ (ขายลด)", "amber"),
	"Partly Paid and Discounted": ("ชำระบางส่วน (ขายลด)", "blue"),
	"Overdue and Discounted": ("เกินกำหนด (ขายลด)", "rose"),
	"Internal Transfer": ("โอนภายใน", "gray"),
	"Open": ("รอตอบรับ", "amber"),
	"Replied": ("ลูกค้าตอบแล้ว", "blue"),
	"Lost": ("ไม่ได้งาน", "rose"),
	"Expired": ("หมดอายุ", "gray"),
}


def doc_permissions():
	"""สิทธิ์ต่อชนิดเอกสารของผู้ใช้ (boot.docs) หน้าจอซ่อนเมนู/ปุ่มตามนี้ ส่วน API ตรวจซ้ำทุกคำขอ"""
	doctypes = {**{kind: config["doctype"] for kind, config in DOCS.items()}, "boq": "BOQ"}
	return {
		kind: {
			ptype: bool(frappe.has_permission(doctype, ptype))
			for ptype in ("read", "create", "submit", "export")
		}
		for kind, doctype in doctypes.items()
	}


def status_of(status, docstatus):
	if cint(docstatus) == 0:
		return STATUS["Draft"]
	if cint(docstatus) == 2:
		return STATUS["Cancelled"]
	label, tone = STATUS.get(status, (status or "ส่งแล้ว", "gray"))
	return _(label), tone


def approval_status(row, doctype):
	"""ร่างที่รออนุมัติ/ลงนาม หรือถูกส่งกลับ (consbiz/doc_approval.py) = ป้ายของขั้นนั้นแทน "ร่าง" """
	from consbiz.doc_approval import status_label

	if doctype == "Material Request" and row.get("material_request_type") not in (
		None,
		"Purchase",
		"Customer Provided",
	):
		return None
	return status_label(row.status, row.docstatus, row.get("approval"), doctype)


def config_of(kind):
	if kind not in DOCS:
		frappe.throw(_("ไม่รองรับเอกสาร {0}").format(kind))
	return DOCS[kind]


def scope_filters(config, project, scope, company=None):
	"""ขอบเขตโครงการที่เลือก: ช่องโครงการของเอกสาร (ไม่มีช่อง = ทุกโครงการ) + บริษัท (แอปออฟฟิศ ว่าง = ทุกบริษัท)"""
	filters = {"company": company} if company else {}
	if scope == "project" and project and config["project"]:
		store_app.check_project(project)
		filters[config["project"]] = project
	return filters


def list_fields(config):
	fields = ["name", "status", "docstatus", "title", "currency", "modified", "_assign", "_liked_by"]
	fields += [f"{config['date']} as date", f"{config['due']} as due"]
	if config["party"]:
		fields.append(f"{config['party']} as party")
	if config["amount"]:
		fields.append(f"{config['amount']} as amount")
	if config.get("outstanding"):
		fields.append(f"{config['outstanding']} as outstanding")
	if config["project"]:
		fields.append(f"{config['project']} as project")
	fields += list(config.get("progress", ())) + list(config.get("extra", ()))
	if frappe.get_meta(config["doctype"]).has_field("custom_approval_status"):
		fields.append("custom_approval_status as approval")
	return fields


PURPOSE = {"Purchase": "ซื้อ", "Customer Provided": "ผู้ว่าจ้างจัดหา"}


def employer_supplied(doc):
	"""ใบขอซื้อผู้ว่าจ้างจัดหา: ไม่มีขั้นสั่งซื้อ ERPNext นับของที่รับเข้า (Stock Entry) ใน per_ordered / ordered_qty
	ไม่ใช่ per_received / received_qty (update_completed_qty ของ Material Request)"""
	return doc.get("material_request_type") == "Customer Provided"


def received_as_received(values):
	"""ย้ายยอดรับของผู้ว่าจ้างจัดหาจากช่อง ordered ไปช่อง received (ช่อง ordered = None: ไม่แสดงสั่งซื้อ)"""
	for ordered, received in (("per_ordered", "per_received"), ("ordered_qty", "received_qty")):
		if ordered in values:
			values[received], values[ordered] = values[ordered], None
	return values


def user_list(value):
	"""ช่อง _assign / _liked_by (JSON รายชื่อผู้ใช้)"""
	try:
		return [u for u in frappe.parse_json(value or "[]") if u]
	except Exception:
		return []


def people(users):
	return [{"user": u, "name": frappe.utils.get_fullname(u)} for u in users]


def decorate(rows, config):
	today = getdate(nowdate())
	projects = {r.get("project") for r in rows if r.get("project")}
	project_names = (
		dict(
			frappe.get_all(
				"Project",
				filters={"name": ("in", list(projects))},
				fields=["name", "project_name"],
				as_list=True,
			)
		)
		if projects
		else {}
	)
	me = frappe.session.user
	for row in rows:
		row.project_name = project_names.get(row.get("project"))
		row.assigned = people(user_list(row.pop("_assign", None)))
		liked = user_list(row.get("_liked_by"))
		row.liked = me in liked
		row.likes = len(liked)
		if row.get("material_request_type"):
			row.purpose = _(PURPOSE.get(row.material_request_type, row.material_request_type))
			if employer_supplied(row):
				received_as_received(row)
		row.status_label, row.status_tone = approval_status(row, config["doctype"]) or status_of(
			row.status, row.docstatus
		)
		row.overdue = bool(
			row.docstatus == 1
			and row.get("due")
			and getdate(row.due) < today
			and (flt(row.get("outstanding")) > 0 if config.get("outstanding") else row.status_tone == "amber")
		)
	return rows


# คอลัมน์ที่เรียงได้ (key ของแอป → ช่องของเอกสาร ตาม config)
SORTS = ("date", "due", "name", "party", "amount", "outstanding", "status", "modified")
PAGE_SIZES = (30, 50, 100)
# ช่องภาษีรวมต่อชนิด None = ช่องมาตรฐานของ ERPNext (ก่อนภาษี = ยอดรวม - ภาษี รวมสินค้าที่ไม่คิดภาษีด้วย)
TAX_FIELD = {"mr": "custom_vat", None: "total_taxes_and_charges"}
EXPORT_LIMIT = 5000


def sort_field(config, sort):
	field = {
		"date": config["date"],
		"due": config["due"],
		"name": "name",
		"party": config["party"],
		"amount": config["amount"],
		"outstanding": config.get("outstanding"),
		"status": "status",
		"modified": "modified",
	}.get(sort)
	return field or config["date"]


def list_filters(
	config,
	project,
	scope,
	filter,
	date_from=None,
	date_to=None,
	party=None,
	overdue=0,
	company=None,
	advanced=None,
):
	"""ตัวกรองของรายการ (ไม่รวมคำค้น) filter = todo / draft / done / all"""
	doctype = config["doctype"]
	filters = {**config.get("base", {}), **scope_filters(config, project, scope, company)}
	if date_from and date_to:
		filters[config["date"]] = ("between", (getdate(date_from), getdate(date_to)))
	elif date_from:
		filters[config["date"]] = (">=", getdate(date_from))
	elif date_to:
		filters[config["date"]] = ("<=", getdate(date_to))
	if party and doctype in PARTY_LINK:
		filters[PARTY_LINK[doctype]] = party
	if cint(overdue):
		filters.update(config["todo"])
		filters[config["due"]] = ("<", getdate(nowdate()))
	if filter == "todo":
		filters.update(config["todo"])
	elif filter in config.get("tabs", {}):
		filters.update(config["tabs"][filter])
		if filter == "late":
			filters[config["due"]] = ("<", getdate(nowdate()))
	elif filter == "draft":
		filters["docstatus"] = 0
	elif filter == "pending":
		# รออนุมัติ/รอลงนาม (consbiz/doc_approval.py)
		filters["docstatus"] = 0
		filters["custom_approval_status"] = "Pending"
	elif filter == "done":
		filters["docstatus"] = 1
		todo_names = frappe.get_list(
			doctype, filters={**filters, **config["todo"]}, pluck="name", limit_page_length=0
		)
		if todo_names:
			filters["name"] = ("not in", todo_names)
	else:
		filters["docstatus"] = ("<", 2)
	if advanced:
		# แบบ list เพื่อให้เงื่อนไขช่องเดียวกับของแท็บ (เช่น status) ใช้ร่วมกันได้ ไม่เขียนทับ
		return [
			[field, *value] if isinstance(value, tuple) else [field, "=", value]
			for field, value in filters.items()
		] + advanced
	return filters


# เอกสารที่มีสินค้าตรงคำค้นสูงสุดกี่ใบ (ค้นในตารางรายการก่อน แล้วกรองเอกสารด้วยชื่อ)
ITEM_SEARCH_LIMIT = 500


def search_filters(config, search):
	"""ค้นหา: เลขที่ / เรื่อง / คู่ค้า / เลขที่บิลผู้ขาย (PI) / ชื่อหรือรหัสสินค้าในรายการ (คำบางส่วนได้)"""
	if not search or not search.strip():
		return None
	like = f"%{search.strip()}%"
	doctype = config["doctype"]
	meta = frappe.get_meta(doctype)
	or_filters = [["name", "like", like], ["title", "like", like]]
	if config["party"]:
		or_filters.append([config["party"], "like", like])
	if meta.has_field("bill_no"):
		or_filters.append(["bill_no", "like", like])
	# สินค้า: หาเอกสารแม่จากตารางรายการ (get_all ไม่ตรวจสิทธิ์ แต่รายการเอกสารยังผ่าน get_list ที่ตรวจสิทธิ์)
	item_doctype = meta.get_field("items").options
	parents = frappe.get_all(
		item_doctype,
		filters={"parenttype": doctype},
		or_filters=[["item_code", "like", like], ["item_name", "like", like]],
		pluck="parent",
		distinct=True,
		order_by="creation desc",
		limit=ITEM_SEARCH_LIMIT,
	)
	if parents:
		or_filters.append(["name", "in", parents])
	return or_filters


def count(doctype, filters, or_filters):
	return cint(
		frappe.get_list(
			doctype,
			filters=filters,
			or_filters=or_filters,
			fields=[{"COUNT": "name", "as": "n"}],
			order_by=None,
		)[0].n
	)


@frappe.whitelist()
def get_filter_fields(kind):
	"""ฟิลด์ของตัวกรองละเอียดในรายการ"""
	doctype = config_of(kind)["doctype"]
	frappe.has_permission(doctype, "read", throw=True)
	return advanced_filter.filter_fields(doctype)


@frappe.whitelist()
def get_docs(
	kind,
	project=None,
	scope="project",
	filter="todo",
	search=None,
	start=0,
	sort=None,
	order="desc",
	date_from=None,
	date_to=None,
	party=None,
	overdue=0,
	page_size=PAGE,
	export=0,
	company=None,
	advanced=None,
	detail=0,
):
	"""รายการเอกสาร ล่าสุดก่อน (เรียงตาม sort/order ได้)
	คืน rows + total (จำนวนตามตัวกรอง) + sums (ยอดรวมทั้งชุด) + counts (จำนวนของแต่ละแท็บ)
	detail = 1: เพิ่มยอดก่อนภาษี/ภาษีใน sums และจำนวนของแท็บใน DOCS[].tabs (รายการแบบมือถือใหม่)
	export = 1: คืนทุกแถว (ไม่เกิน EXPORT_LIMIT) สำหรับส่งออก CSV"""
	from urllib.parse import quote_plus

	from consbiz.site_app import pdf_url

	config = config_of(kind)
	doctype = config["doctype"]
	frappe.has_permission(doctype, "read", throw=True)
	extra = {
		"date_from": date_from,
		"date_to": date_to,
		"party": party,
		"overdue": overdue,
		"company": company,
		"advanced": advanced_filter.build(doctype, advanced),
	}
	filters = list_filters(config, project, scope, filter, **extra)
	or_filters = search_filters(config, search)
	page_size = cint(page_size) if cint(page_size) in PAGE_SIZES else PAGE
	order = "asc" if order == "asc" else "desc"
	field = sort_field(config, sort if sort in SORTS else None)
	rows = row_social.get_list(
		doctype,
		filters=filters,
		or_filters=or_filters,
		fields=list_fields(config),
		order_by=f"`tab{doctype}`.`{field}` {order}, `tab{doctype}`.creation desc",
		start=0 if cint(export) else cint(start),
		limit_page_length=EXPORT_LIMIT if cint(export) else page_size,
	)
	decorate(rows, config)
	base_pdf = pdf_url(doctype, "__NAME__")
	html_print = print_html_of(doctype)
	for row in rows:
		row.pdf_url = base_pdf.replace("__NAME__", quote_plus(row.name))
		row.print_html = html_print
	if cint(export):
		frappe.has_permission(doctype, "export", throw=True)
		return {"rows": rows}

	tax_field = TAX_FIELD.get(kind, TAX_FIELD[None]) if cint(detail) else None
	sum_fields = [f for f in (config["amount"], config.get("outstanding"), tax_field) if f]
	sums = {}
	if sum_fields:
		result = frappe.get_list(
			doctype,
			filters=filters,
			or_filters=or_filters,
			fields=[{"SUM": f, "as": f} for f in sum_fields],
			order_by=None,
		)[0]
		sums = {
			"amount": flt(result.get(config["amount"])) if config["amount"] else None,
			"outstanding": flt(result.get(config.get("outstanding"))) if config.get("outstanding") else None,
		}
		if tax_field:
			sums["tax"] = flt(result.get(tax_field))
			sums["net"] = flt(sums["amount"]) - sums["tax"]
	tabs = ("todo", "draft", "done", "all", *(config.get("tabs", ()) if cint(detail) else ()))
	counts = {
		tab: count(doctype, list_filters(config, project, scope, tab, **extra), or_filters) for tab in tabs
	}
	if doctype in APPROVAL_DOCTYPES:
		counts["pending"] = count(
			doctype, list_filters(config, project, scope, "pending", **extra), or_filters
		)
	total = counts[filter] if filter in counts else count(doctype, filters, or_filters)
	return {
		"rows": rows,
		"total": total,
		"more": cint(start) + len(rows) < total,
		"sums": sums,
		"counts": counts,
	}


@frappe.whitelist(methods=["POST"])
def delete_doc(kind, name):
	"""ลบเอกสาร (ร่าง/ยกเลิกแล้ว) แถวแผนวัสดุเก็บเลขใบขอซื้อไว้อ้างอิง (Link) ล้างก่อน ไม่งั้นลบไม่ได้"""
	doc = doc_for(kind, name)
	if kind == "mr" and store_app.can_delete(doc):
		frappe.db.set_value(
			"Construction Material Plan Item", {"material_request": doc.name}, "material_request", None
		)
	store_app.delete_document(doc)


@frappe.whitelist(methods=["POST"])
def submit_docs(kind, names):
	"""ส่งเอกสารร่างหลายใบ (เลือกจากรายการ) ใบที่ไม่ผ่านย้อนกลับเฉพาะใบนั้น (savepoint) คืนผลรายใบ"""
	from consbiz import doc_approval

	config = config_of(kind)
	names = frappe.parse_json(names) if isinstance(names, str) else names
	results = []
	for name in (names or [])[:100]:
		frappe.db.savepoint("site_bulk_submit")
		try:
			doc = frappe.get_doc(config["doctype"], name)
			if doc.docstatus != 0:
				frappe.throw(_("ส่งแล้ว"))
			doc_approval.submit(doc)
			results.append({"name": name, "ok": True})
		except Exception as error:
			frappe.db.rollback(save_point="site_bulk_submit")
			message = frappe.utils.strip_html(str(error)) or _("ส่งไม่สำเร็จ")
			results.append({"name": name, "ok": False, "error": message[:200]})
		frappe.local.message_log = []
	return results


def to_approve(scoped):
	from consbiz.doc_approval import has_role, settings_of

	out = {}
	for kind in ("mr", "po", "pi"):
		doctype = DOCS[kind]["doctype"]
		if frappe.get_meta(doctype).has_field("custom_approval_status") and has_role(
			settings_of(doctype)["roles"]
		):
			out[kind] = count_and_sum(
				kind, scoped(kind, {"docstatus": 0, "custom_approval_status": "Pending"})
			)["count"]
	return out


def count_and_sum(kind, filters, field=None, progress=None, oldest=None):
	"""จำนวน + ยอดรวม (field) ของชุดเอกสาร
	progress = ช่อง % (เช่น per_received) เฉลี่ยถ่วงด้วยยอด, oldest = ช่องวันที่ คืนวันที่เก่าสุด
	(ใช้เป็นบริบทของตัวเลขบนหน้าหลักหมวด)"""
	config = DOCS[kind]
	if not frappe.has_permission(config["doctype"], "read"):
		return {"count": 0, "amount": 0}
	fields = [field or "name"] + [f for f in (progress, oldest) if f]
	rows = frappe.get_list(
		config["doctype"],
		filters={**config.get("base", {}), **filters},
		fields=fields,
		limit_page_length=0,
	)
	amount = sum(flt(r.get(field)) for r in rows) if field else 0
	result = {"count": len(rows), "amount": amount}
	if progress:
		weighted = sum(flt(r.get(field)) * flt(r.get(progress)) for r in rows)
		result["progress"] = flt(weighted / amount, 1) if amount else 0
	if oldest:
		dates = [getdate(r.get(oldest)) for r in rows if r.get(oldest)]
		result["oldest"] = str(min(dates)) if dates else None
	return result


def top(kind, filters, order_by, limit=5):
	config = DOCS[kind]
	if not frappe.has_permission(config["doctype"], "read"):
		return []
	rows = frappe.get_list(
		config["doctype"],
		filters={**config.get("base", {}), **filters},
		fields=list_fields(config),
		order_by=order_by,
		limit_page_length=limit,
	)
	for row in decorate(rows, config):
		row.kind = kind
	return rows


@frappe.whitelist()
def get_summary(section, project=None, scope="project", company=None):
	"""ตัวเลขหน้าหลักของหมวดจัดซื้อ/ขาย และรายการที่ต้องตามต่อ"""
	today = getdate(nowdate())
	soon = getdate(add_days(today, SOON_DAYS))

	def scoped(kind, extra=None):
		return {**scope_filters(DOCS[kind], project, scope, company), **(extra or {})}

	def drafts(kinds):
		# ร่างแยกชนิด: แอปหน้างานนับเฉพาะใบขอซื้อ แอปออฟฟิศนับทุกชนิด (doc_kinds ของแต่ละแอป)
		return {k: count_and_sum(k, scoped(k, {"docstatus": 0}))["count"] for k in kinds}

	from consbiz.retention_app import sides_summary

	if section == "buy":
		return {
			# เงินประกันผลงานฝั่งจ่าย (เมนูในหมวดจัดซื้อ) เฉพาะผู้ที่มีสิทธิ์
			**sides_summary(company, project if scope == "project" else None, sides=("out",)),
			"mr_todo": count_and_sum("mr", scoped("mr", DOCS["mr"]["todo"]), oldest="transaction_date"),
			"po_receive": count_and_sum(
				"po",
				scoped("po", {"docstatus": 1, "status": ("in", ("To Receive and Bill", "To Receive"))}),
				"grand_total",
				progress="per_received",
			),
			"po_bill": count_and_sum(
				"po", scoped("po", {"docstatus": 1, "status": "To Bill"}), "grand_total"
			),
			# เลยกำหนดส่ง (งานรอทำบน Home มือถือแบบใหม่)
			"po_late": count_and_sum(
				"po",
				scoped("po", {**PO_RECEIVE, "schedule_date": ("<", today)}),
				"grand_total",
				oldest="schedule_date",
			),
			"pi_unpaid": count_and_sum("pi", scoped("pi", DOCS["pi"]["todo"]), "outstanding_amount"),
			"pi_overdue": count_and_sum(
				"pi", scoped("pi", {**DOCS["pi"]["todo"], "due_date": ("<", today)}), "outstanding_amount"
			),
			"drafts_by_kind": drafts(("mr", "po", "pi")),
			# รออนุมัติ/รอลงนามที่ผู้ใช้นี้กดได้ (consbiz/doc_approval.py) = ตัวเลขแดงที่เมนู
			"to_approve": to_approve(scoped),
			# PO ที่แก้ตามใบงานเพิ่ม ผรม. แล้วยังไม่ส่งฉบับใหม่ให้ผู้รับเหมา (งานกลางของฝ่ายจัดซื้อ)
			"po_resend": top(
				"po", scoped("po", {"docstatus": 1, "custom_revision_pending": 1}), "modified asc"
			)
			if frappe.get_meta("Purchase Order").has_field("custom_revision_pending")
			else [],
			"due_soon": top(
				"po",
				scoped(
					"po",
					{
						"docstatus": 1,
						"status": ("in", ("To Receive and Bill", "To Receive")),
						"schedule_date": ("<=", soon),
					},
				),
				"schedule_date asc",
			),
			"to_pay": top(
				"pi", scoped("pi", {**DOCS["pi"]["todo"], "due_date": ("<=", soon)}), "due_date asc"
			),
		}
	if section == "sell":
		return {
			**sides_summary(company, project if scope == "project" else None, sides=("in",)),
			"qtn_open": count_and_sum(
				"qtn", scoped("qtn", DOCS["qtn"]["todo"]), "grand_total", oldest="transaction_date"
			),
			"so_todo": count_and_sum(
				"so", scoped("so", DOCS["so"]["todo"]), "grand_total", progress="per_delivered"
			),
			"si_unpaid": count_and_sum("si", scoped("si", DOCS["si"]["todo"]), "outstanding_amount"),
			"si_overdue": count_and_sum(
				"si", scoped("si", {**DOCS["si"]["todo"], "due_date": ("<", today)}), "outstanding_amount"
			),
			"drafts_by_kind": drafts(("qtn", "so", "si")),
			"expiring": top(
				"qtn", scoped("qtn", {**DOCS["qtn"]["todo"], "valid_till": ("<=", soon)}), "valid_till asc"
			),
			"to_collect": top(
				"si", scoped("si", {**DOCS["si"]["todo"], "due_date": ("<=", soon)}), "due_date asc"
			),
		}
	frappe.throw(_("ไม่รองรับหมวด {0}").format(section))


DELIVERY_DAYS = 7
TREND_MONTHS = 6


def add_project_names(rows):
	projects = {r.project for r in rows if r.project}
	names = (
		dict(
			frappe.get_all(
				"Project",
				filters={"name": ("in", list(projects))},
				fields=["name", "project_name"],
				as_list=True,
			)
		)
		if projects
		else {}
	)
	for row in rows:
		row.project_name = names.get(row.project)
	return rows


def monthly_amounts(kind, scoped):
	"""ยอดรวมของเอกสารที่ยืนยันแล้ว รายเดือนย้อนหลัง TREND_MONTHS เดือน (ใบลดหนี้เป็นยอดลบ)"""
	from frappe.utils import add_months, get_first_day

	config = DOCS[kind]
	first = getdate(get_first_day(add_months(getdate(nowdate()), 1 - TREND_MONTHS)))
	months = {str(getdate(add_months(first, i)))[:7]: 0 for i in range(TREND_MONTHS)}
	for row in frappe.get_list(
		config["doctype"],
		filters={**scoped, "docstatus": 1, config["date"]: (">=", first)},
		fields=[f"{config['date']} as date", "grand_total"],
		limit_page_length=0,
	):
		key = str(row.date)[:7]
		if key in months:
			months[key] += flt(row.grand_total)
	return [{"month": k, "amount": v} for k, v in months.items()]


@frappe.whitelist()
def get_sales_dashboard(project=None, scope="project", company=None):
	"""Dashboard ขายแบบมือถือใหม่: เงินที่ครบกำหนดรับใน 7 วัน + % ที่รับแล้วของใบที่ยังค้าง + ยอดแจ้งหนี้รายเดือน"""
	config = DOCS["si"]
	frappe.has_permission(config["doctype"], "read", throw=True)
	today = getdate(nowdate())
	scoped = scope_filters(config, project, scope, company)
	unpaid = frappe.get_list(
		config["doctype"],
		filters={**scoped, **config["todo"]},
		fields=[
			"name",
			"customer_name as party",
			"project",
			"grand_total",
			"outstanding_amount as amount",
			"due_date as due",
		],
		order_by="due_date asc, creation asc",
		limit_page_length=0,
	)
	billed = sum(flt(r.grand_total) for r in unpaid)
	left = sum(flt(r.amount) for r in unpaid)
	last = getdate(add_days(today, DELIVERY_DAYS - 1))
	return {
		"today": str(today),
		"collections": add_project_names([r for r in unpaid if r.due and today <= getdate(r.due) <= last]),
		"received": flt((billed - left) / billed * 100, 1) if billed else 0,
		"months": monthly_amounts("si", scoped),
	}


@frappe.whitelist()
def get_purchase_dashboard(project=None, scope="project", company=None):
	"""Dashboard จัดซื้อแบบมือถือใหม่: ของที่จะส่งใน 7 วัน + ยอดเลยกำหนด/รอวางบิล + ยอดสั่งซื้อรายเดือน (เอกสารที่ยืนยันแล้ว)"""
	config = DOCS["po"]
	frappe.has_permission(config["doctype"], "read", throw=True)
	today = getdate(nowdate())
	scoped = scope_filters(config, project, scope, company)

	def rows(filters, fields, **kwargs):
		return frappe.get_list(
			config["doctype"], filters={**scoped, **filters}, fields=fields, limit_page_length=0, **kwargs
		)

	deliveries = rows(
		{**PO_RECEIVE, "schedule_date": ("between", (today, getdate(add_days(today, DELIVERY_DAYS - 1))))},
		["name", "supplier_name as party", "project", "grand_total as amount", "schedule_date as due"],
		order_by="schedule_date asc, creation asc",
	)
	return {
		"today": str(today),
		"deliveries": add_project_names(deliveries),
		"late": count_and_sum("po", {**scoped, **PO_RECEIVE, "schedule_date": ("<", today)}, "grand_total"),
		"bill": count_and_sum("po", {**scoped, **config["tabs"]["bill"]}, "grand_total"),
		"months": monthly_amounts("po", scoped),
	}


# ---------------------------------------------------------------- รายละเอียด

# ช่องของแถวรายการในหน้าดู ทุกชนิดเอกสาร (get_doc กรองตามช่องที่มีจริง)
VIEW_ITEM_FIELDS = (
	"name",
	"custom_vat_nocal",
	"custom_wbs",
	"item_code",
	"item_name",
	"description",
	"qty",
	"uom",
	"rate",
	"amount",
	"schedule_date",
	"delivery_date",
	"received_qty",
	"ordered_qty",
	"delivered_qty",
	"billed_amt",
	"warehouse",
	"material_request",
)

# เอกสารต้นทาง/ปลายทาง: (DocType ของแถวลูก, ช่องที่อ้างเอกสารนี้, DocType แม่)
NEXT_DOCS = {
	"Material Request": (("Purchase Order Item", "material_request", "Purchase Order"),),
	"Purchase Order": (
		("Purchase Receipt Item", "purchase_order", "Purchase Receipt"),
		("Purchase Invoice Item", "purchase_order", "Purchase Invoice"),
	),
	"Quotation": (("Sales Order Item", "prevdoc_docname", "Sales Order"),),
	"Sales Order": (
		("Delivery Note Item", "against_sales_order", "Delivery Note"),
		("Sales Invoice Item", "sales_order", "Sales Invoice"),
	),
}
# ช่องในแถวของเอกสารนี้ที่อ้างเอกสารต้นทาง
PREV_FIELDS = {
	"Purchase Order": (("material_request", "Material Request"),),
	"Purchase Invoice": (("purchase_order", "Purchase Order"), ("purchase_receipt", "Purchase Receipt")),
	"Sales Order": (("prevdoc_docname", "Quotation"),),
	"Sales Invoice": (("sales_order", "Sales Order"), ("delivery_note", "Delivery Note")),
}


def linked(doctype, names):
	if not names or not frappe.has_permission(doctype, "read"):
		return []
	rows = frappe.get_list(
		doctype,
		filters={"name": ("in", list(names)), "docstatus": ("<", 2)},
		fields=["name", "status", "docstatus"],
		order_by="creation asc",
	)
	for row in rows:
		row.doctype = doctype
		row.kind = KIND_OF.get(doctype)
		row.status_label, row.status_tone = status_of(row.status, row.docstatus)
	return rows


def links_of(doc):
	before, after = [], []
	for field, doctype in PREV_FIELDS.get(doc.doctype, ()):
		before += linked(doctype, {row.get(field) for row in doc.items if row.get(field)})
	for child, field, parent in NEXT_DOCS.get(doc.doctype, ()):
		names = set(frappe.get_all(child, filters={field: doc.name, "docstatus": ("<", 2)}, pluck="parent"))
		after += linked(parent, names)
	if doc.doctype in ("Purchase Invoice", "Sales Invoice") and doc.docstatus == 1:
		payments = set(
			frappe.get_all(
				"Payment Entry Reference",
				# ร่างรับ/จ่ายชำระด้วย (ร่างจากแอปที่รอผู้มีสิทธิ์ยืนยัน)
				filters={"reference_doctype": doc.doctype, "reference_name": doc.name, "docstatus": ("<", 2)},
				pluck="parent",
			)
		)
		after += linked("Payment Entry", payments)
	return before, after


def next_of(doc, kind):
	"""kind ของเอกสารถัดไปที่สร้างต่อในแอปได้ (ยังค้างดำเนินการ + มีสิทธิ์สร้าง) ไม่ได้ = None"""
	target = next_kind(kind)
	if not target or doc.docstatus != 1:
		return None
	if kind == "mr" and doc.material_request_type != "Purchase":
		return None
	statuses = DOCS[kind]["todo"].get("status", (None, ()))[1]
	if doc.status not in statuses:
		return None
	if doc.meta.has_field("per_billed") and kind != "mr" and flt(doc.per_billed) >= 100:
		return None
	if not frappe.has_permission(DOCS[target]["doctype"], "create"):
		return None
	return target


def signature_name(name):
	return (frappe.db.get_value("Signature", name, "full_name") or name) if name else None


def header_info(doc, kind):
	"""ข้อมูลหัวเอกสารสำหรับหน้าดู: เรื่อง วัตถุประสงค์ ผู้ขอ/ผู้อนุมัติ (MR ใช้ Signature) ตัวเลือกภาษีของ MR"""
	out = {"title": doc.get("title"), "po_no": doc.get("po_no")}
	if kind == "mr":
		out.update(
			{
				"purpose": _(PURPOSE.get(doc.material_request_type, doc.material_request_type)),
				"material_request_type": doc.material_request_type,
				"request_by": signature_name(doc.get("custom_request_by")),
				"approve_by": signature_name(doc.get("custom_approve_by")),
				"included_vat": cint(doc.get("custom_included_vat")),
				"vat_override": cint(doc.get("custom_vat_override")),
			}
		)
	return out


def summary_of(doc, kind, *, purchase_view=False):
	"""สรุปยอดท้ายเอกสารแบบระบบเต็ม: แถว (ป้าย, ยอด) + ยอดสุทธิ + ตัวอักษร
	MR ใช้ช่อง custom_* (request_totals.py) เอกสารอื่นใช้ยอด/ภาษีของ ERPNext"""
	from consbiz.utils import thai_baht_text

	rows = []
	if kind == "mr":
		if flt(doc.get("custom_net_total_novat")):
			rows.append({"label": _("มูลค่าสินค้า (ไม่คิดภาษี)"), "value": flt(doc.custom_net_total_novat)})
		rows.append({"label": _("มูลค่าก่อนภาษี"), "value": flt(doc.get("custom_net_total"))})
		if doc.material_request_type != "Customer Provided":
			rows.append({"label": _("ภาษีมูลค่าเพิ่ม 7%"), "value": flt(doc.get("custom_vat")), "tax": 1})
		grand = flt(doc.get("custom_grand_total"))
	else:
		label = _("มูลค่าก่อนภาษี") if purchase_view else _("รวมเป็นเงิน")
		rows.append({"label": label, "value": flt(doc.get("total"))})
		if flt(doc.get("discount_amount")):
			rows.append({"label": _("ส่วนลด"), "value": -flt(doc.discount_amount)})
		for t in doc.get("taxes") or []:
			label = t.description + (f" {flt(t.rate):g}%" if flt(t.rate) else "")
			rows.append({"label": label, "value": flt(t.tax_amount), "tax": 1})
		grand = flt(doc.get("grand_total"))
		if not purchase_view:
			grand = flt(doc.get("rounded_total")) or grand
	out = {
		"rows": rows,
		"grand": grand,
		"grand_label": _("ยอดรวมทั้งสิ้น") if purchase_view or kind != "mr" else _("รวมเป็นเงิน"),
		"in_words": thai_baht_text(grand) if grand else "",
		"deductions": [],
	}
	# หัก ณ ที่จ่าย / เงินประกัน → ยอดชำระสุทธิ (ช่องของ consbiz, คำนวณใน deductions.py / สคริปต์ระบบเต็ม)
	if kind != "mr" and doc.meta.has_field("custom_subject_to_wht"):
		for subject, percent, amount, label in (
			("custom_subject_to_wht", "custom_wht_percent", "custom_wht_amount", "หัก ณ ที่จ่าย"),
			(
				"custom_subject_to_retention",
				"custom_retention_percent",
				"custom_retention_amount",
				"เงินประกันผลงาน",
			),
		):
			if cint(doc.get(subject)) and flt(doc.get(amount)):
				out["deductions"].append(
					{"label": _(label) + f" {flt(doc.get(percent)):g}%", "value": -flt(doc.get(amount))}
				)
		net_field = (
			"custom_net_paid_amount" if doc.meta.has_field("custom_net_paid_amount") else "custom_paid_amount"
		)
		if out["deductions"] or flt(doc.get("total_advance")):
			out["net"] = flt(doc.get(net_field))
			out["net_label"] = _("ยอดชำระสุทธิ")
	if purchase_view and kind != "mr" and "net" not in out:
		out["net"] = flt(doc.get("rounded_total")) or grand
		out["net_label"] = _("ยอดชำระ")
	return out


def steps_of(doc, kind):
	"""ขั้นตอนของเอกสาร (แถบความคืบหน้าในหน้าดู) state = done / current / todo / error, note = % ของขั้นนั้น"""
	if kind == "mr":
		flow = [("สั่งซื้อ", "per_ordered"), ("รับของ", "per_received")]
		if employer_supplied(doc):
			flow = [("รับของ", "per_ordered")]
		labels = ("ร่าง", "ส่งแล้ว")
	elif kind == "po":
		flow, labels = [("รับของ", "per_received"), ("วางบิล", "per_billed")], ("ร่าง", "ส่งแล้ว")
	elif kind == "so":
		flow, labels = [("ส่งมอบ", "per_delivered"), ("วางบิล", "per_billed")], ("ร่าง", "ยืนยันแล้ว")
	elif kind in ("pi", "si"):
		paid = 100 - (flt(doc.outstanding_amount) / flt(doc.grand_total) * 100 if flt(doc.grand_total) else 0)
		flow = [("รับชำระ" if kind == "si" else "ชำระเงิน", paid)]
		labels = ("ร่าง", "ส่งแล้ว")
	else:  # ใบเสนอราคา
		ordered = {"Ordered": 100, "Partially Ordered": 50}.get(doc.status, 0)
		flow, labels = [("ลูกค้าสั่งซื้อ", ordered)], ("ร่าง", "เสนอราคาแล้ว")

	from consbiz.doc_approval import flow_of, words

	# ขั้นอนุมัติ/ลงนาม (consbiz/doc_approval.py): ขั้นที่ 2 = อนุมัติแล้ว/ลงนามแล้ว ระหว่างรอ = รออนุมัติ/รอลงนาม
	approval = words(doc) if flow_of(doc) else None
	if approval:
		labels = (labels[0], approval["done"])
	steps = [{"label": _(labels[0])}, {"label": _(labels[1])}]
	for label, field in flow:
		steps.append({"label": _(label), "pct": flt(field if not isinstance(field, str) else doc.get(field))})
	steps.append({"label": _("เสร็จสิ้น")})

	if doc.docstatus == 2:
		return [{**steps[0], "state": "done"}, {"label": _("ยกเลิก"), "state": "error"}]
	if doc.docstatus == 0 and approval and doc.get("custom_approval_status") == "Declined":
		return [{**steps[0], "state": "done"}, {"label": approval["decline"], "state": "error"}]
	if doc.docstatus == 0 and approval and doc.get("custom_approval_status") == "Pending":
		steps[1]["label"] = approval["pending"]
		return [{**s, "state": ("done", "current")[i] if i < 2 else "todo"} for i, s in enumerate(steps)]
	if doc.docstatus == 0:
		return [{**s, "state": "current" if i == 0 else "todo"} for i, s in enumerate(steps)]
	closed = doc.status in ("Completed", "Closed", "Paid", "Received", "Ordered", "Delivered")
	lost = doc.status in ("Lost", "Expired")
	current_set = False
	for i, s in enumerate(steps):
		if i < 2:
			s["state"] = "done"
		elif "pct" in s:
			if s["pct"] >= 100 or closed:
				s["state"] = "done"
			elif not current_set:
				s["state"] = "error" if lost else "current"
				current_set = True
			else:
				s["state"] = "todo"
			s["note"] = f"{round(min(s['pct'], 100))}%"
		else:
			s["state"] = "done" if not current_set and not lost else "todo"
	return steps


def progress_of(doc, config):
	progress = {field: flt(doc.get(field)) for field in config.get("progress", ())}
	return received_as_received(progress) if employer_supplied(doc) else progress


def purchase_details(doc):
	template = doc.get("taxes_and_charges")
	return {
		"order_confirmation_no": doc.get("order_confirmation_no"),
		"order_confirmation_date": doc.get("order_confirmation_date"),
		"cost_center": doc.get("cost_center"),
		"set_warehouse": doc.get("set_warehouse"),
		"payment_terms_template": doc.get("payment_terms_template"),
		"tax_label": (
			frappe.db.get_value("Purchase Taxes and Charges Template", template, "title") or template
			if template else None
		),
	}


def purchase_view_fields(doc):
	fields = (
		"supplier_address", "address_display", "supplier_group",
		"contact_person", "contact_display", "contact_mobile", "contact_email",
		"shipping_address", "shipping_address_display", "billing_address", "billing_address_display",
		"dispatch_address", "dispatch_address_display", "customer_name",
		"customer_contact_person", "customer_contact_display", "customer_contact_mobile", "customer_contact_email",
		"tc_name", "terms",
		"buying_price_list", "conversion_rate", "supplier_warehouse",
		"incoterm", "named_place", "shipping_rule", "tax_category", "taxes_and_charges",
		"ref_sq", "amended_from", "inter_company_order_reference",
		"advance_payment_status", "advance_paid", "letter_head", "language", "auto_repeat",
		"select_print_heading", "group_same_items", "currency", "bill_no", "bill_date",
		"tax_invoice_number", "tax_invoice_date", "po_no",
		"order_confirmation_no", "order_confirmation_date", "set_warehouse", "payment_terms_template",
		DISCOUNT, "discount_amount", *DEDUCT, "custom_wht_amount", "custom_retention_amount",
	)
	out = {
		**{field: doc.get(field) for field in fields if doc.meta.has_field(field)},
		"payment_schedule": [
			{
				"payment_term": row.payment_term,
				"description": row.description,
				"due_date": row.due_date,
				"invoice_portion": flt(row.invoice_portion),
				"payment_amount": flt(row.payment_amount),
			}
			for row in doc.get("payment_schedule") or []
		],
	}
	center = doc.get("cost_center")
	if center or doc.meta.has_field("cost_center") or frappe.get_meta(doc.meta.get_field("items").options).has_field("cost_center"):
		centers = {row.cost_center for row in doc.items if row.get("cost_center")} if not center else set()
		out["cost_center"] = center or (_("หลายศูนย์ต้นทุน") if len(centers) > 1 else next(iter(centers), None))
	if "taxes_and_charges" in out:
		out["tax_label"] = purchase_details(doc)["tax_label"]
	if doc.meta.has_field("custom_vat"):
		out["vat_amount"] = flt(doc.get("custom_vat"))
	elif doc.meta.has_field("taxes"):
		taxes = doc.get("taxes") or []
		vat = [
			row for row in taxes
			if re.search(r"\bVAT\b|ภาษีมูลค่าเพิ่ม|ภาษีซื้อ", f"{row.account_head} {row.description}", re.IGNORECASE)
		]
		out["vat_amount"] = sum(flt(row.tax_amount) for row in vat) if vat or not taxes else None
	return out


@frappe.whitelist()
def get_doc(kind, name):
	from consbiz import accounting_app, doc_approval, doc_cancel

	config = config_of(kind)
	doc = frappe.get_doc(config["doctype"], name)
	doc.check_permission("read")
	approval = doc_approval.info(doc)
	state = frappe._dict(
		status=doc.status, docstatus=doc.docstatus, approval=doc.get("custom_approval_status")
	)
	label, tone = (approval and approval_status(state, doc.doctype)) or status_of(doc.status, doc.docstatus)
	before, after = links_of(doc)
	items = [
		{"name": row.name, **{field: row.get(field) for field in VIEW_ITEM_FIELDS if row.meta.has_field(field)}}
		for row in doc.items
	]
	if employer_supplied(doc):
		items = [received_as_received(row) for row in items]
	project = doc.get(config["project"]) if config["project"] else None
	is_purchase = config["section"] == "buy"
	purchase = purchase_view_fields(doc) if is_purchase else None
	return {
		**({"purchase_view": purchase} if is_purchase else {}),
		**({"delivery": get_doc_delivery(doc)} if is_purchase and "set_warehouse" in purchase else {}),
		**header_info(doc, kind),
		"project_name": frappe.db.get_value("Project", project, "project_name") if project else None,
		"steps": steps_of(doc, kind),
		"summary": summary_of(doc, kind, purchase_view=is_purchase),
		"kind": kind,
		"doctype": doc.doctype,
		"name": doc.name,
		"title": doc.get("title"),
		"docstatus": doc.docstatus,
		"status": doc.status,
		"status_label": label,
		"status_tone": tone,
		"party": doc.get(config["party"]) if config["party"] else None,
		"date": doc.get(config["date"]),
		"due": doc.get(config["due"]),
		"project": doc.get(config["project"]) if config["project"] else None,
		"company": doc.company,
		"currency": doc.get("currency"),
		"owner_name": frappe.utils.get_fullname(doc.owner),
		"progress": progress_of(doc, config),
		"bill_no": doc.get("bill_no"),
		"items": items,
		"totals": {
			field: flt(doc.get(field))
			for field in (
				"total",
				"discount_amount",
				"total_taxes_and_charges",
				"grand_total",
				"rounded_total",
				"outstanding_amount",
			)
			if doc.meta.has_field(field)
		},
		"taxes": [
			{"description": t.description, "rate": flt(t.rate), "amount": flt(t.tax_amount)}
			for t in doc.get("taxes") or []
		],
		"remarks": doc.get(FORM[kind].get("remarks") or "remarks")
		if doc.meta.has_field(FORM[kind].get("remarks") or "remarks")
		else None,
		"before": before,
		"after": after,
		# ขั้นอนุมัติ/ลงนาม: ยืนยัน = ผู้มีสิทธิ์อนุมัติ/ลงนาม, รออยู่ = แก้ไม่ได้ (ดึงกลับก่อน)
		"approval": approval,
		"can_submit": bool(approval["can_approve"])
		if approval
		else bool(doc.docstatus == 0 and frappe.has_permission(doc.doctype, "submit", doc)),
		"can_edit": bool(
			doc.docstatus == 0
			and frappe.has_permission(doc.doctype, "write", doc)
			and not (approval and (approval["pending"] or approval["closed"]))
		),
		# ไม่อนุมัติแล้ว = เก็บเป็นประวัติ (doc_approval.guard_trash)
		"can_delete": store_app.can_delete(doc)
		and not (approval and approval["closed"] and "System Manager" not in frappe.get_roles()),
		"after_submit": after_submit_info(doc, kind),
		"next_kind": next_of(doc, kind),
		# รับ/จ่ายชำระต่อจากใบแจ้งหนี้ (consbiz/accounting_app.py)
		"can_pay": kind in ("si", "pi") and accounting_app.can_pay(doc),
		**print_fields(doc),
		"revision": revision_of(doc) if kind == "po" else None,
		# ยกเลิก / ฉบับแก้ไข (consbiz/doc_cancel.py)
		**doc_cancel.info(doc, kind),
	}


def revision_of(doc):
	"""PO ที่แก้ตามใบงานเพิ่ม ผรม. (consbiz/subcontract_variation.py): Rev. ปัจจุบัน, รอส่งผู้รับเหมา, PDF ฉบับก่อนๆ"""
	from consbiz.subcontract import PURCHASE_ROLES

	if not doc.meta.has_field("custom_revision_pending"):
		return None
	if not (cint(doc.custom_revision) or doc.custom_revision_pending or doc.custom_revision_sent_by):
		return None
	files = frappe.get_all(
		"File",
		filters={
			"attached_to_doctype": doc.doctype,
			"attached_to_name": doc.name,
			"file_name": ("like", f"{doc.name}-Rev%.pdf"),
		},
		fields=["file_name", "file_url"],
		order_by="creation asc",
	)
	return {
		"revision": cint(doc.custom_revision),
		"note": doc.custom_revision_note,
		"pending": cint(doc.custom_revision_pending),
		"sent_by_name": frappe.utils.get_fullname(doc.custom_revision_sent_by)
		if doc.custom_revision_sent_by
		else None,
		"sent_on": doc.custom_revision_sent_on,
		"snapshots": files,
		"can_mark_sent": bool(
			cint(doc.custom_revision_pending)
			and (doc.has_permission("write") or set(PURCHASE_ROLES) & set(frappe.get_roles()))
		),
	}


# แก้ไขหลังส่ง (Allow on Submit) แยกไป consbiz/site_docs_after_submit.py (re-export ท้ายไฟล์)


@frappe.whitelist(methods=["POST"])
def submit_doc(kind, name):
	"""ส่งเอกสารร่าง (Submit) ตรวจสิทธิ์และเงื่อนไขของ ERPNext ตามปกติ"""
	config = config_of(kind)
	doc = frappe.get_doc(config["doctype"], name)
	doc.submit()
	label, _tone = status_of(doc.status, doc.docstatus)
	return {"name": doc.name, "status_label": label}


# ---------------------------------------------------------------- สร้าง / แก้ไขร่างในแอป

# ส่วนลดท้ายบิล (%) ERPNext คำนวณยอดหลังส่วนลดเองใน calculate_taxes_and_totals
DISCOUNT = "additional_discount_percentage"
# หัก ณ ที่จ่าย / เงินประกันผลงาน (Custom Field) ยอดคำนวณใน consbiz/deductions.py
DEDUCT = (
	"custom_subject_to_wht",
	"custom_wht_percent",
	"custom_subject_to_retention",
	"custom_retention_percent",
)

# ช่องหัวเอกสารที่แอปส่งมาได้ (ช่องอื่นไม่รับ) และช่องของแถวรายการ
FORM = {
	"mr": {
		"party": None,
		"header": (
			"material_request_type",
			"set_warehouse",
			"cost_center",
			"title",
			"transaction_date",
			"schedule_date",
			"custom_request_by",
			"custom_approve_by",
			"custom_included_vat",
			"custom_vat_override",
			"custom_vat",
			"custom_remark",
		),
		"item": (
			"item_code",
			"qty",
			"uom",
			"rate",
			"schedule_date",
			"description",
			"custom_wbs",
			"custom_vat_nocal",
		),
		"remarks": "custom_remark",
	},
	"po": {
		"party": "supplier",
		"header": (
			"supplier",
			"set_warehouse",
			"cost_center",
			"transaction_date",
			"schedule_date",
			"order_confirmation_no",
			"order_confirmation_date",
			"remarks",
			"payment_terms_template",
			"taxes_and_charges",
			DISCOUNT,
			*DEDUCT,
			# สถานที่จัดส่งที่แก้เองในใบ (ว่าง = ใช้ข้อมูลคลัง)
			"custom_delivery_override",
			# ผู้ลงนาม (consbiz/doc_approval.py)
			"custom_approver",
		),
		"item": ("item_code", "qty", "uom", "rate", "schedule_date", "description"),
	},
	"pi": {
		"party": "supplier",
		# tax_invoice_* มาจาก erpnext_thailand (บังคับเมื่อมีภาษีซื้อ) ไม่มีช่อง = ข้าม
		"header": (
			"supplier",
			"set_warehouse",
			"cost_center",
			"posting_date",
			"bill_no",
			"bill_date",
			"tax_invoice_number",
			"tax_invoice_date",
			"due_date",
			"payment_terms_template",
			"taxes_and_charges",
			DISCOUNT,
			*DEDUCT,
			"remarks",
			"custom_approver",
		),
		"item": ("item_code", "qty", "uom", "rate", "description"),
		"remarks": "remarks",
	},
	"qtn": {
		"party": "party_name",
		"header": ("party_name", "transaction_date", "valid_till", "taxes_and_charges", DISCOUNT, *DEDUCT),
		"item": ("item_code", "qty", "uom", "rate", "description"),
	},
	"so": {
		"party": "customer",
		"header": (
			"customer",
			"po_no",
			"transaction_date",
			"delivery_date",
			"taxes_and_charges",
			DISCOUNT,
			*DEDUCT,
		),
		"item": ("item_code", "qty", "uom", "rate", "delivery_date", "description"),
	},
	"si": {
		"party": "customer",
		"header": (
			"customer",
			"po_no",
			"posting_date",
			"due_date",
			"taxes_and_charges",
			DISCOUNT,
			*DEDUCT,
			# ติ๊กแก้ไขเอง = ใช้ยอดหักที่กรอก (แบบฟอร์มระบบเต็ม)
			"custom_edit_wht",
			"custom_wht_amount",
			"custom_edit_retention",
			"custom_retention_amount",
			"remarks",
		),
		"item": ("item_code", "qty", "uom", "rate", "description"),
		"remarks": "remarks",
	},
}
# เอกสารถัดไป: kind ปลายทาง → (kind ต้นทาง, mapper ของ ERPNext)
MAPPERS = {
	"po": ("mr", "erpnext.stock.doctype.material_request.material_request.make_purchase_order"),
	"pi": ("po", "erpnext.buying.doctype.purchase_order.purchase_order.make_purchase_invoice"),
	"so": ("qtn", "erpnext.selling.doctype.quotation.quotation.make_sales_order"),
	"si": ("so", "erpnext.selling.doctype.sales_order.sales_order.make_sales_invoice"),
}
DATE_FIELDS = {
	"transaction_date",
	"schedule_date",
	"posting_date",
	"bill_date",
	"due_date",
	"valid_till",
	"delivery_date",
}
PARTY_DOCTYPE = {"supplier": "Supplier", "customer": "Customer", "party_name": "Customer"}


def next_kind(kind):
	"""kind ของเอกสารถัดไปที่สร้างจากเอกสารนี้ได้ (ไม่มี = None)"""
	return next((target for target, (source, _m) in MAPPERS.items() if source == kind), None)


def mapped_doc(kind, source):
	if kind not in MAPPERS:
		frappe.throw(_("สร้าง{0}จากเอกสารอื่นไม่ได้").format(_(DOCS[kind]["doctype"])))
	source_kind, method = MAPPERS[kind]
	source_doc = frappe.get_doc(DOCS[source_kind]["doctype"], source)
	source_doc.check_permission("read")
	if source_doc.docstatus != 1:
		frappe.throw(_("{0} ต้องส่งแล้วจึงสร้างเอกสารถัดไปได้").format(source))
	doc = frappe.get_attr(method)(source)
	if not doc.get("items"):
		frappe.throw(_("{0} ดำเนินการครบทุกรายการแล้ว").format(source))
	return doc


def new_doc(kind, project, company=None):
	config = DOCS[kind]
	doc = frappe.new_doc(config["doctype"])
	if kind == "mr":
		doc.material_request_type = "Purchase"
	if kind == "qtn":
		doc.quotation_to = "Customer"
	# บริษัท: ของโครงการ > ที่เลือกในแอปออฟฟิศ > ค่าเริ่มต้นของผู้ใช้
	project_company = frappe.db.get_value("Project", project, "company") if project else None
	doc.company = project_company or company or frappe.defaults.get_user_default("Company")
	today = nowdate()
	for field in ("transaction_date", "posting_date"):
		if doc.meta.has_field(field):
			doc.set(field, today)
	# วันต้องการ/กำหนดส่งเริ่มต้น 7 วัน (แก้ได้ในฟอร์ม)
	for field in ("schedule_date", "delivery_date"):
		if kind in ("mr", "po", "so") and doc.meta.has_field(field):
			doc.set(field, add_days(today, 7))
	if config["project"] and project:
		doc.set(config["project"], project)
	if kind in ("so", "si") and project and not doc.get("customer"):
		doc.customer = frappe.db.get_value("Project", project, "customer")
	# แม่แบบภาษีค่าเริ่มต้นของบริษัท (แถวภาษีใส่ตอน apply_form)
	if doc.meta.has_field("taxes_and_charges"):
		doc.taxes_and_charges = frappe.db.get_value(
			doc.meta.get_field("taxes_and_charges").options,
			{"is_default": 1, "company": doc.company, "disabled": 0},
		)
	return doc


def plan_request(project, plan_rows):
	"""ใบขอซื้อใหม่จากแถวแผนวัสดุที่ติ๊กในหมวดทรัพยากร ยังไม่บันทึก
	ซื้อเอง/ผู้ว่าจ้างจัดหาปนกัน = ทำทีละใบ (ใบแรกก่อน รายการที่เหลือยังค้างให้ขอต่อ) จำนวนที่เหลืออยู่ใน flags.plan_others"""
	from consbiz.consbiz.doctype.construction_material_plan.construction_material_plan import (
		requests_for_rows,
	)
	from consbiz.site_app import check_project

	_info, cm = check_project(project)
	if not cm or not frappe.db.exists("Construction Material Plan", cm):
		frappe.throw(_("โครงการนี้ยังไม่มีแผนวัสดุ"))
	rows = frappe.parse_json(plan_rows) if isinstance(plan_rows, str) else plan_rows
	requests, lines = requests_for_rows(frappe.get_doc("Construction Material Plan", cm), rows)
	doc = requests[0]
	# ราคาแนะนำเหมือนตอนเลือกสินค้าในฟอร์มเอง (search_items)
	for row in doc.items:
		row.rate = flt(frappe.db.get_value("Item", row.item_code, "last_purchase_rate"))
	doc.flags.plan_lines = lines
	doc.flags.plan_others = sum(len(request.items) for request in requests[1:])
	return doc


def load_doc(kind, name=None, source=None, project=None, company=None, plan_rows=None):
	"""เอกสารร่างเดิม / เอกสารใหม่จาก mapper / จากแผนวัสดุ / เอกสารใหม่เปล่า ยังไม่บันทึก"""
	config = config_of(kind)
	doctype = config["doctype"]
	if name:
		doc = frappe.get_doc(doctype, name)
		doc.check_permission("write")
		if doc.docstatus != 0:
			frappe.throw(_("{0} ส่งแล้ว แก้ไขไม่ได้").format(name))
		return doc
	frappe.has_permission(doctype, "create", throw=True)
	if plan_rows and kind == "mr":
		return plan_request(project, plan_rows)
	if source:
		doc = mapped_doc(kind, source)
		if config["project"] and project and not doc.get(config["project"]):
			doc.set(config["project"], project)
		return doc
	return new_doc(kind, project, company)


def row_key(row, index):
	"""ตัวจับคู่แถวระหว่างแอปกับเอกสาร: แถวที่บันทึกแล้วใช้ name, แถวจาก mapper ใช้ลำดับ"""
	return row.name if row.get("name") and not row.is_new() else f"m{index}"


def set_project(doc, kind, data):
	"""โครงการที่เลือกในฟอร์ม (ช่องโครงการของเอกสาร) ต้องเป็นของบริษัทเดียวกับเอกสาร ว่าง = ไม่ระบุโครงการ"""
	field = DOCS[kind]["project"]
	if not field or "project" not in data or (data.get("project") or None) == (doc.get(field) or None):
		return
	project = data.get("project") or None
	if project:
		company = frappe.db.get_value("Project", project, "company")
		if company and company != doc.company:
			frappe.throw(_("โครงการ {0} เป็นของ {1} ไม่ใช่ {2}").format(project, company, doc.company))
	doc.set(field, project)
	# ให้โครงการในแถวตามหัวเอกสาร
	for row in doc.get("items") or []:
		if row.meta.has_field("project"):
			row.project = project


def project_of(doc, kind):
	field = DOCS[kind]["project"]
	return doc.get(field) if field else None


def purchase_cost_center(doc):
	if doc.meta.has_field("cost_center"):
		return doc.get("cost_center")
	# Material Request stores cost centers on its items.
	centers = {row.get("cost_center") for row in doc.get("items") or []}
	return next(iter(centers)) if len(centers) == 1 else None


NUMERIC = ("Check", "Int", "Float", "Currency", "Percent")


def form_value(df, value):
	"""ค่าจากแอปลงช่องเอกสาร: ช่องติ๊ก/ตัวเลขเก็บ 0 ไว้ (ถ้าเป็น None ตอน insert Frappe ใส่ค่า default ทับ
	เช่น "มูลค่ารวมภาษี" ที่ผู้ใช้เอาติ๊กออกกลับเป็นติ๊ก) ช่องอื่นค่าว่าง = None"""
	if df.fieldtype in NUMERIC:
		return cint(value) if df.fieldtype in ("Check", "Int") else flt(value)
	return value if value not in ("", None) else None


def apply_form(doc, kind, data):
	"""ใส่ค่าจากแอปลงเอกสาร: ช่องหัวเอกสารตาม FORM, แถวเดิมจับคู่ด้วย key, แถวใหม่ตั้งค่าเริ่มจาก ERPNext"""
	from erpnext.stock.get_item_details import get_conversion_factor

	from consbiz.site_stock import project_warehouse

	form = FORM[kind]
	old_template = doc.get("taxes_and_charges")
	old_payment_terms = doc.get("payment_terms_template")
	old_warehouse = doc.get("set_warehouse")
	has_cost_center = "cost_center" in form["header"]
	old_cost_center = purchase_cost_center(doc) if has_cost_center else None
	if kind == "mr" and data.get("material_request_type") not in (None, "Purchase", "Customer Provided"):
		frappe.throw(_("วัตถุประสงค์ต้องเป็น ซื้อ หรือ ผู้ว่าจ้างจัดหา"))
	for field in form["header"]:
		if field in data and doc.meta.has_field(field):
			doc.set(field, form_value(doc.meta.get_field(field), data.get(field)))
	payment_terms = doc.get("payment_terms_template")
	payment_terms_changed = "payment_terms_template" in form["header"] and (
		(payment_terms or None) != (old_payment_terms or None)
	)
	if payment_terms_changed and doc.meta.has_field("ignore_default_payment_terms_template"):
		doc.ignore_default_payment_terms_template = 1
	if kind in ("pi", "si") and data.get("posting_date"):
		doc.set_posting_time = 1
	if kind == "pi":
		if doc.get("bill_no") and not doc.get("bill_date"):
			doc.bill_date = doc.posting_date
		if doc.get("tax_invoice_number") and not doc.get("tax_invoice_date"):
			doc.tax_invoice_date = doc.get("bill_date") or doc.posting_date

	old_project = project_of(doc, kind)
	set_project(doc, kind, data)
	project = project_of(doc, kind)
	cost_center = (data.get("cost_center", old_cost_center) or None) if has_cost_center else None
	reset_cost_center = bool(old_cost_center and not cost_center)
	if cost_center and cost_center != old_cost_center and not frappe.get_list(
		"Cost Center", filters={**active_leaf_filters(doc.company), "name": cost_center}, pluck="name", limit=1
	):
		frappe.throw(_("เลือกศูนย์ต้นทุนย่อยที่เปิดใช้งานของบริษัท {0}").format(doc.company))
	if has_cost_center and not cost_center and project and (
		reset_cost_center or not any(row.get("cost_center") for row in doc.get("items") or [])
	):
		default_center = frappe.db.get_value("Project", project, "cost_center")
		if default_center and frappe.db.exists(
			"Cost Center", {**active_leaf_filters(doc.company), "name": default_center}
		):
			cost_center = doc.flags.form_default_cost_center = default_center
	if cost_center and doc.meta.has_field("cost_center"):
		doc.cost_center = cost_center

	warehouse = None
	if DOCS[kind]["section"] == "buy" and doc.meta.has_field("set_warehouse"):
		warehouse = doc.get("set_warehouse")
		# เปลี่ยนโครงการแต่คลังยังเป็นของโครงการเดิม = ย้ายไปคลังของโครงการใหม่
		# คลังอื่นที่ผู้ใช้เลือกเองไม่แตะ / โครงการใหม่ไม่มีคลัง = คงคลังเดิม
		if (
			warehouse
			and warehouse == old_warehouse
			and old_project
			and project != old_project
			and frappe.db.get_value("Warehouse", warehouse, "custom_project") == old_project
		):
			warehouse = doc.set_warehouse = project_warehouse(project, company=doc.company) or warehouse
		if warehouse and warehouse != old_warehouse and not frappe.get_list(
			"Warehouse", filters={**active_leaf_filters(doc.company), "name": warehouse}, pluck="name", limit=1
		):
			frappe.throw(_("เลือกคลังย่อยที่เปิดใช้งานของบริษัท {0}").format(doc.company))
		if not warehouse:
			warehouse = project_warehouse(project, company=doc.company)
			doc.set_warehouse = warehouse

	existing = {row_key(row, i): row for i, row in enumerate(doc.get("items") or [])}
	rows = []
	for item in data.get("items") or []:
		if not item.get("item_code") or flt(item.get("qty")) <= 0:
			continue
		row = existing.pop(item.get("key"), None)
		if row and row.item_code != item["item_code"]:
			row = None
		values = {field: item.get(field) for field in form["item"] if field in item}
		is_new_row = row is None
		if row is None:
			row = frappe.new_doc(doc.meta.get_field("items").options, parent_doc=doc, parentfield="items")
			if project and row.meta.has_field("project"):
				row.project = project
		if is_new_row and item.get("links"):
			row.item_code = item["item_code"]
			apply_pull_links(row, kind, item["links"])
		if warehouse and (is_new_row or warehouse != old_warehouse) and row.meta.has_field("warehouse"):
			row.warehouse = warehouse
		old_uom = row.get("uom")
		row.update(values)
		if (cost_center or reset_cost_center) and row.meta.has_field("cost_center"):
			row.cost_center = cost_center
		if not row.get("uom"):
			row.uom = frappe.db.get_value("Item", row.item_code, "stock_uom")
		if row.uom != old_uom or not row.get("conversion_factor"):
			row.conversion_factor = (
				flt(get_conversion_factor(row.item_code, row.uom).get("conversion_factor")) or 1
			)
		for field in ("schedule_date", "delivery_date"):
			if row.meta.has_field(field) and not row.get(field):
				row.set(field, doc.get(field) or doc.get("transaction_date"))
		rows.append(row)
	doc.set("items", rows)
	# ลำดับแถวตามที่จัดในแอป (ลากย้ายได้)
	for index, row in enumerate(doc.items, 1):
		row.idx = index
		if kind == "mr":
			row.amount = flt(row.qty) * flt(row.rate)
		if row.meta.has_field("stock_qty"):
			row.stock_qty = flt(row.qty) * flt(row.conversion_factor or 1)

	# วันกำหนดส่งของหัวเอกสาร = วันแรกสุดของแถว (ERPNext ตั้งเองตอน validate ถ้าว่าง)
	if kind in ("po", "so"):
		field = "schedule_date" if kind == "po" else "delivery_date"
		dates = [getdate(r.get(field)) for r in doc.items if r.get(field)]
		if dates and not doc.get(field):
			doc.set(field, min(dates))

	# เปลี่ยนแม่แบบภาษี = แทนแถวภาษีด้วยแถวของแม่แบบใหม่
	template = doc.get("taxes_and_charges")
	if doc.meta.has_field("taxes") and (template != old_template or (template and not doc.get("taxes"))):
		doc.set("taxes", [])
		if doc.get("taxes_and_charges"):
			doc.append_taxes_from_master()
	doc.set_missing_values(for_validate=True)
	if kind == "mr":
		from consbiz.request_totals import calculate

		calculate(doc)
	else:
		from consbiz.deductions import calculate as calculate_deductions

		doc.calculate_taxes_and_totals()
		calculate_deductions(doc)
	if payment_terms_changed:
		doc.set("payment_schedule", [])
		if payment_terms:
			from erpnext.controllers.accounts_controller import get_payment_terms

			doc.extend(
				"payment_schedule",
				get_payment_terms(
					payment_terms,
					doc.get("posting_date") or doc.get("transaction_date"),
					doc.get("rounded_total") or doc.grand_total,
					doc.get("base_rounded_total") or doc.base_grand_total,
					doc.get("bill_date"),
				),
			)
	return doc


def tax_templates(doc):
	if not doc.meta.has_field("taxes_and_charges"):
		return []
	doctype = doc.meta.get_field("taxes_and_charges").options
	return frappe.get_all(
		doctype,
		filters={"company": doc.company, "disabled": 0},
		fields=["name", "title", "is_default"],
		order_by="is_default desc, title asc",
	)


def pulled_links(row, kind):
	"""ช่องอ้างอิงเอกสารต้นทางของแถว (ฟอร์มใช้กันดึงแถวเดิมซ้ำ) None = ไม่ได้มาจากเอกสารอื่น"""
	links = {}
	for _doctype, _method, fields in (PULL_SOURCES.get(kind) or {}).values():
		for field in fields:
			if row.get(field):
				links[field] = row.get(field)
	return links or None


def serialize_form(doc, kind):
	form = FORM[kind]
	party_field = form["party"]
	party_name = None
	if party_field and doc.get(party_field):
		party_doctype = PARTY_DOCTYPE[party_field]
		party_name = frappe.db.get_value(
			party_doctype,
			doc.get(party_field),
			"supplier_name" if party_doctype == "Supplier" else "customer_name",
		)
	items = []
	for i, row in enumerate(doc.get("items") or []):
		items.append(
			{
				"key": row_key(row, i),
				"item_code": row.item_code,
				"item_name": row.item_name,
				"qty": flt(row.qty),
				"uom": row.uom,
				"stock_uom": row.get("stock_uom"),
				"rate": flt(row.get("rate")),
				"amount": flt(row.get("amount")),
				"schedule_date": row.get("schedule_date"),
				"delivery_date": row.get("delivery_date"),
				"description": row.get("description"),
				"custom_wbs": row.get("custom_wbs"),
				"custom_vat_nocal": cint(row.get("custom_vat_nocal")),
				"uoms": item_uoms(row.item_code),
				"links": pulled_links(row, kind),
			}
		)
	header = {field: doc.get(field) for field in form["header"] if doc.meta.has_field(field)}
	return {
		"kind": kind,
		"name": None if doc.is_new() else doc.name,
		"company": doc.company,
		"project": project_of(doc, kind),
		"party_label": party_name,
		**header,
		"request_by_label": signature_name(doc.get("custom_request_by")),
		"approve_by_label": signature_name(doc.get("custom_approve_by")),
		"approver_label": frappe.utils.get_fullname(doc.get("custom_approver"))
		if doc.get("custom_approver")
		else None,
		"project_name": frappe.db.get_value("Project", project_of(doc, kind), "project_name")
		if project_of(doc, kind)
		else None,
		"items": items,
		"totals": totals_of(doc),
		"summary": summary_of(doc, kind, purchase_view=DOCS[kind]["section"] == "buy"),
		"taxes": [
			{"description": t.description, "rate": flt(t.rate), "amount": flt(t.tax_amount)}
			for t in doc.get("taxes") or []
		],
	}


def totals_of(doc):
	if not doc.meta.has_field("grand_total"):
		return {}
	return {
		field: flt(doc.get(field))
		for field in ("total", "discount_amount", "total_taxes_and_charges", "grand_total", "rounded_total")
		if doc.meta.has_field(field)
	}


def item_uoms(item_code):
	stock_uom = frappe.get_cached_value("Item", item_code, "stock_uom")
	uoms = frappe.get_all(
		"UOM Conversion Detail", filters={"parent": item_code, "parenttype": "Item"}, pluck="uom"
	)
	return list(dict.fromkeys([stock_uom, *uoms]))


def print_html_of(doctype, print_format=None):
	"""ค่าสำหรับเปิดหน้าตัวอย่าง HTML (/printview) ใน DocPrint.vue สำหรับเอกสารทุกชนิด"""
	from consbiz.print_settings import COPIES_FORMATS, HTML_FORMATS, LANDSCAPE_FORMATS
	from consbiz.site_app import print_options

	if print_format is None:
		print_format, _generator = print_options(doctype)
	fmt = print_format or "Standard"
	is_copies = fmt in COPIES_FORMATS
	is_fast = fmt in HTML_FORMATS
	return {
		"format": fmt,
		"copies": int(is_copies),
		"fast_pdf": int(is_fast),
		"landscape": int(fmt in LANDSCAPE_FORMATS),
		"no_letterhead": int(is_copies or is_fast),
	}


@frappe.whitelist()
def html_format_pdf(doctype, name, print_format=None):
	"""PDF ของเอกสารที่ใช้แบบพิมพ์ HTML (print_settings.HTML_FORMATS เช่น Daily Report) ปุ่มแชร์/โหลดของหน้าตัวอย่าง
	HTML ไม่มีไฟล์จากเว็บ จึงไม่รอ Chromium โหลดฟอนต์ (ทางของ download_pdf ใช้ ~60 วินาที ถ้า URL ไซต์เข้าไม่ถึง)"""
	from consbiz.consbiz.doctype.construction_management.print_pdf import render_pdf
	from consbiz.print_settings import HTML_FORMATS, LANDSCAPE_FORMATS, standalone_html

	fmt = print_format or (print_html_of(doctype) or {}).get("format")
	if fmt not in HTML_FORMATS:
		frappe.throw(_("เอกสารนี้ไม่ได้ใช้แบบพิมพ์ HTML"))
	if print_format and not frappe.db.exists(
		"Print Format", {"name": fmt, "doc_type": doctype, "disabled": 0}
	):
		frappe.throw(_("ไม่พบแบบฟอร์ม {0}").format(fmt))
	frappe.has_permission(doctype, "read", name, throw=True)
	frappe.local.response.filename = f"{name}.pdf"
	# ขอบ 0: แผ่น A4 ของ paginate.js มีขอบในตัวแล้ว ใส่ซ้ำ = Chromium ย่อทั้งแผ่น ไม่ตรงหน้าตัวอย่าง
	width, height = (297, 210) if fmt in LANDSCAPE_FORMATS else (210, 297)
	frappe.local.response.filecontent = render_pdf(standalone_html(doctype, name, fmt), width, height, 0)
	frappe.local.response.type = "pdf"


def print_fields(doc):
	from consbiz.site_app import pdf_url

	return {"pdf_url": pdf_url(doc.doctype, doc.name), "print_html": print_html_of(doc.doctype)}


@frappe.whitelist()
def get_form(kind, name=None, source=None, project=None, company=None, plan_rows=None):
	"""ข้อมูลฟอร์มสร้าง/แก้ไข: เอกสาร (ยังไม่บันทึก) + ตัวเลือกภาษี"""
	doc = load_doc(kind, name=name, source=source, project=project, company=company, plan_rows=plan_rows)
	purchase = purchase_details(doc) if kind == "po" and name else None
	saved_warehouse = doc.get("set_warehouse")
	has_cost_center = "cost_center" in FORM[kind]["header"]
	saved_cost_center = purchase_cost_center(doc) if has_cost_center else None
	apply_form(doc, kind, {"items": serialize_form(doc, kind)["items"]})
	out = serialize_form(doc, kind)
	if DOCS[kind]["section"] == "buy" and "set_warehouse" in out:
		out["delivery"] = get_doc_delivery(doc)
		# เก็บค่าที่ระบุไว้แยกจากค่าเริ่มต้น เพื่อให้คลังเริ่มต้นตามโครงการที่เลือกในฟอร์ม
		out["set_warehouse"] = saved_warehouse
	if has_cost_center:
		out["cost_center"] = saved_cost_center
		out["default_cost_center"] = doc.flags.form_default_cost_center
		if name:
			out.update(print_fields(doc))
	if DOCS[kind]["section"] == "buy":
		out["owner_name"] = frappe.utils.get_fullname(doc.owner if name else frappe.session.user)
		out["currency"] = doc.get("currency")
	if kind == "po":
		out["purchase_details"] = {
			**(purchase if purchase is not None else purchase_details(doc)),
			"owner_name": out["owner_name"] if name else None,
		}
	out["source"] = source
	out["plan_others"] = doc.flags.plan_others or 0
	out["fields"] = [field for field in FORM[kind]["header"] if field in out]
	out["tax_templates"] = tax_templates(doc)
	out["can_submit"] = frappe.has_permission(doc.doctype, "submit")
	# แถบขั้นตอนใต้หัวฟอร์ม (ร่าง = ขั้นแรก) ชุดเดียวกับหน้าดู
	out["steps"] = steps_of(doc, kind)
	return out


def parse(data):
	return parse_json_arg(data, frappe._dict)


@frappe.whitelist(methods=["POST"])
def preview_doc(kind, data):
	"""คำนวณยอด/ภาษีตามที่กรอก (ไม่บันทึก)"""
	data = parse(data)
	doc = load_doc(
		kind,
		name=data.get("name"),
		source=data.get("source"),
		project=data.get("project"),
		company=data.get("company"),
		plan_rows=data.get("plan_rows"),
	)
	# ERPNext อาจเขียนข้อมูลระหว่างเติมค่า (เช่น สร้าง Item Price อัตโนมัติ) ตัวอย่างยอดต้องไม่บันทึกอะไร
	# ย้อนเฉพาะส่วนนี้ด้วย savepoint (ไม่ย้อนทั้ง transaction ที่อาจมีงานอื่นอยู่ก่อน)
	frappe.db.savepoint("site_preview")
	try:
		apply_form(doc, kind, data)
		out = serialize_form(doc, kind)
	finally:
		frappe.db.rollback(save_point="site_preview")
		frappe.local.message_log = []
	return {
		"totals": out["totals"],
		"taxes": out["taxes"],
		"summary": out["summary"],
		"items": out["items"],
		"default_cost_center": doc.flags.form_default_cost_center,
		**({"delivery": get_doc_delivery(doc)} if "set_warehouse" in out else {}),
	}


def keep_request_rates(doc, wanted):
	"""MR ใหม่: ERPNext (MaterialRequest.on_update → update_item_rates) ทับราคาทุกแถวด้วย Price List ตอนบันทึกครั้งแรก
	ใช้ราคาที่ผู้ใช้กรอกในแอปคืน แล้วคำนวณยอดใหม่ (request_totals)"""
	from consbiz.request_totals import calculate

	changed = False
	for row, rate in zip(doc.items, wanted, strict=False):
		if flt(row.rate) != rate:
			row.rate, row.amount, changed = rate, flt(rate * flt(row.qty), row.precision("amount")), True
			row.db_update()
	if changed:
		calculate(doc)
		doc.db_update()


@frappe.whitelist(methods=["POST"])
def save_doc(kind, data, submit=0):
	"""บันทึกร่าง (submit=1 ส่งเอกสารต่อเลย) ตรวจสิทธิ์และเงื่อนไขของ ERPNext ตามปกติ"""
	data = parse(data)
	doc = load_doc(
		kind,
		name=data.get("name"),
		source=data.get("source"),
		project=data.get("project"),
		company=data.get("company"),
		plan_rows=data.get("plan_rows"),
	)
	apply_form(doc, kind, data)
	if not doc.get("items"):
		frappe.throw(_("เพิ่มรายการอย่างน้อย 1 รายการ"))
	wanted = [flt(row.rate) for row in doc.items] if kind == "mr" else None
	doc.save()
	if wanted:
		keep_request_rates(doc, wanted)
	if doc.flags.plan_lines:
		from consbiz.consbiz.doctype.construction_material_plan.construction_material_plan import (
			link_request_rows,
		)

		link_request_rows(doc, doc.flags.plan_lines)
	if cint(submit):
		doc.submit()
	return {"name": doc.name, "docstatus": doc.docstatus}


# ค้นหา/นำเข้าสินค้า คู่ค้า คลัง ศูนย์ต้นทุน และดึงรายการจากเอกสารอื่น แยกไป consbiz/site_docs_search.py (re-export ท้ายไฟล์)


# ---------------------------------------------------------------- Re-exports (แยกโมดูลใน Phase 3B เพื่อคง dotted path ของ API เดิมทั้งหมด)
from consbiz.site_docs_activity import (  # noqa: E402, F401
	TIMELINE_COMMENTS,
	add_comment,
	change_label,
	change_value,
	delete_comment,
	doc_for,
	get_activity,
	person,
	remove_attachment,
	search_users,
	version_text,
)
from consbiz.site_docs_after_submit import (  # noqa: E402, F401
	AFTER_SUBMIT,
	AFTER_SUBMIT_KIND_LABELS,
	AFTER_SUBMIT_LABELS,
	NOT_BEFORE_DOC_DATE,
	after_submit_fields,
	after_submit_info,
	after_submit_value,
	field_label,
	save_after_submit,
)
from consbiz.site_docs_insight import get_item_insight  # noqa: E402, F401
from consbiz.site_docs_search import (  # noqa: E402, F401
	IMPORT_COLUMNS,
	ITEM_FIELDS,
	PULL_ROW_FIELDS,
	PULL_SOURCES,
	active_leaf_filters,
	apply_pull_links,
	coverage,
	import_items,
	item_filters,
	item_text,
	party_note,
	pull_config,
	pull_items,
	pull_sources,
	read_table,
	search_cost_centers,
	search_items,
	search_parties,
	search_signatures,
	search_warehouses,
	with_rates,
)
