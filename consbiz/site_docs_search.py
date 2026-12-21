# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

"""ค้นหา/นำเข้าสินค้า คู่ค้า คลัง ศูนย์ต้นทุน และดึงรายการจากเอกสารอื่นเข้าฟอร์ม (แยกจาก consbiz/site_docs.py)"""

import frappe
from frappe import _
from frappe.utils import flt

from consbiz.warehouse_delivery import WAREHOUSE_DELIVERY_FIELDS, warehouse_delivery

ITEM_FIELDS = [
	"name as item_code",
	"item_name",
	"item_group",
	"stock_uom",
	"last_purchase_rate",
	"standard_rate",
]


def item_filters(kind):
	"""Item ที่เลือกในเอกสารชนิดนี้ได้ (ซื้อ/ขายได้ ไม่ใช่ template ไม่ใช่ Item คู่ผู้ว่าจ้างจัดหา)"""
	from consbiz import site_docs

	buying = site_docs.config_of(kind)["section"] == "buy"
	filters = {"disabled": 0, "has_variants": 0}
	filters["is_purchase_item" if buying else "is_sales_item"] = 1
	if frappe.get_meta("Item").has_field("custom_base_item"):
		filters["custom_base_item"] = ("is", "not set")
	return filters


def with_rates(rows, kind):
	"""ราคาแนะนำ (ซื้อ = ราคาซื้อล่าสุด, ขาย = ราคาขายมาตรฐาน) + หน่วยที่เลือกได้"""
	from consbiz import site_docs

	buying = site_docs.config_of(kind)["section"] == "buy"
	prices = {}
	if rows and not buying:
		price_list = (
			frappe.db.get_single_value("Selling Settings", "selling_price_list") or "Standard Selling"
		)
		prices = dict(
			frappe.get_all(
				"Item Price",
				filters={"price_list": price_list, "item_code": ("in", [r.item_code for r in rows])},
				fields=["item_code", "price_list_rate"],
				as_list=True,
			)
		)
	for row in rows:
		row.rate = (
			flt(row.last_purchase_rate) if buying else flt(prices.get(row.item_code) or row.standard_rate)
		)
		row.uoms = site_docs.item_uoms(row.item_code)
		row.pop("last_purchase_rate", None)
		row.pop("standard_rate", None)
	return rows


def item_text(row):
	return f"{row.item_code} {row.item_name or ''} {row.item_group or ''}".lower()


def coverage(query, text):
	"""สัดส่วนตัวอักษรของคำค้นที่พบเรียงตามลำดับในข้อความ (พิมพ์ผิด/ขาดบางตัวยังได้คะแนนสูง)"""
	from difflib import SequenceMatcher

	if not query:
		return 0
	blocks = SequenceMatcher(None, query, text, autojunk=False).get_matching_blocks()
	return sum(b.size for b in blocks if b.size >= 2) / len(query)


@frappe.whitelist()
def search_items(kind, txt=None, project=None):
	"""สินค้า/บริการสำหรับเลือกในฟอร์ม พร้อมราคาแนะนำ (ตกลง 2026-11-18: ค้นหาแบบเผื่อพิมพ์ผิด)
	1. ทุกคำ (เว้นวรรค) ต้องพบในรหัส/ชื่อ/กลุ่ม ลำดับใดก็ได้ เรียง รหัสตรง > ขึ้นต้นด้วย > ที่เหลือ
	2. พบน้อย = เติมรายการใกล้เคียง (fuzzy = 1) จากคำค้นบางส่วน ให้คะแนนด้วย coverage"""
	filters = item_filters(kind)
	query = " ".join((txt or "").lower().split())
	if not query:
		rows = frappe.get_list(
			"Item", filters=filters, fields=ITEM_FIELDS, order_by="modified desc", limit_page_length=40
		)
		return with_rates(rows, kind)

	tokens = query.split()
	longest = max(tokens, key=len)
	pool = frappe.get_list(
		"Item",
		filters=filters,
		or_filters={f: ("like", f"%{longest}%") for f in ("name", "item_name", "item_group")},
		fields=ITEM_FIELDS,
		order_by="modified desc",
		limit_page_length=300,
	)
	hits = [r for r in pool if all(t in item_text(r) for t in tokens)]

	def rank(r):
		code, name = r.item_code.lower(), (r.item_name or "").lower()
		if code == query:
			return 0
		if code.startswith(query) or name.startswith(query):
			return 1
		return 2

	hits.sort(key=rank)
	hits = hits[:40]

	if len(hits) < 8:
		seen = {r.item_code for r in hits}
		# ส่วนของคำค้น 3 ตัวอักษร (ขึ้นต้น/กลาง/ท้ายของแต่ละคำ) ใช้ดึงรายการที่อาจพิมพ์ผิดมาให้คะแนน
		parts = set()
		for t in tokens:
			if len(t) <= 3:
				parts.add(t)
			else:
				parts.update({t[:3], t[len(t) // 2 - 1 : len(t) // 2 + 2], t[-3:]})
		candidates = {}
		for part in list(parts)[:8]:
			for r in frappe.get_list(
				"Item",
				filters=filters,
				or_filters={f: ("like", f"%{part}%") for f in ("name", "item_name")},
				fields=ITEM_FIELDS,
				order_by="modified desc",
				limit_page_length=150,
			):
				if r.item_code not in seen:
					candidates[r.item_code] = r
		scored = []
		for r in candidates.values():
			score = max(coverage(query, item_text(r)), coverage(query, (r.item_name or "").lower()))
			if score >= 0.6:
				r.fuzzy = 1
				scored.append((score, r))
		scored.sort(key=lambda x: -x[0])
		hits += [r for _, r in scored[: 40 - len(hits)]]
	return with_rates(hits, kind)


IMPORT_COLUMNS = {
	"item_code": ("รหัส", "รหัสสินค้า", "item code", "item_code", "code", "sku"),
	"item_name": ("รายการ", "ชื่อ", "ชื่อสินค้า", "item name", "item_name", "name", "description"),
	"qty": ("จำนวน", "qty", "quantity"),
	"uom": ("หน่วย", "uom", "unit"),
	"rate": ("หน่วยละ", "ราคา", "ราคาต่อหน่วย", "rate", "price", "unit price"),
}


def read_table(filename, content):
	"""แถวของไฟล์ .xlsx / .csv (แถวแรกที่มีชื่อคอลัมน์ = หัวตาราง)"""
	import base64
	import csv
	import io

	data = base64.b64decode(content)
	if filename.lower().endswith((".xlsx", ".xlsm")):
		from frappe.utils.xlsxutils import read_xlsx_file_from_attached_file

		return read_xlsx_file_from_attached_file(fcontent=data)
	if filename.lower().endswith(".csv"):
		text = data.decode("utf-8-sig", errors="replace")
		return list(csv.reader(io.StringIO(text)))
	frappe.throw(_("รองรับเฉพาะไฟล์ .xlsx หรือ .csv"))


@frappe.whitelist(methods=["POST"])
def import_items(kind, filename, content):
	"""นำเข้ารายการจาก Excel/CSV (หัวตาราง: รหัส, รายการ, จำนวน, หน่วย, หน่วยละ ไฟล์ส่งออกของแอปใช้ได้ทันที)
	จับคู่ Item: รหัสตรง > ชื่อตรง > ผลค้นหาอันดับแรก (ใกล้เคียง = approx) ไม่พบ = ส่งชื่อกลับใน missing"""
	rows = [[("" if c is None else str(c)).strip() for c in r] for r in read_table(filename, content) or []]
	rows = [r for r in rows if any(r)]
	if not rows:
		frappe.throw(_("ไม่พบข้อมูลในไฟล์"))
	head = [c.lower() for c in rows[0]]
	cols = {}
	for key, names in IMPORT_COLUMNS.items():
		for i, h in enumerate(head):
			if h in names and i not in cols.values():
				cols[key] = i
				break
	if "item_code" in cols or "item_name" in cols:
		body = rows[1:]
	else:
		# ไม่มีหัวตาราง: ลำดับแบบไฟล์ส่งออก (#, รหัส, รายการ, จำนวน, หน่วย, หน่วยละ)
		cols = {"item_code": 1, "item_name": 2, "qty": 3, "uom": 4, "rate": 5}
		body = rows
	if len(body) > 500:
		frappe.throw(_("นำเข้าได้ครั้งละไม่เกิน 500 แถว"))

	filters = item_filters(kind)
	cell = lambda r, key: r[cols[key]] if key in cols and cols[key] < len(r) else ""
	out, missing = [], []
	for r in body:
		code, name = cell(r, "item_code"), cell(r, "item_name")
		if not code and not name:
			continue
		found, approx = None, False
		if code:
			found = frappe.get_list(
				"Item", filters={**filters, "name": code}, pluck="name", limit_page_length=1
			)
		if not found and name:
			found = frappe.get_list(
				"Item", filters={**filters, "item_name": name}, pluck="name", limit_page_length=1
			)
		if not found:
			hits = search_items(kind, code or name)
			if hits:
				found, approx = [hits[0].item_code], True
		if not found:
			missing.append(code or name)
			continue
		item = with_rates(
			frappe.get_list("Item", filters={"name": found[0]}, fields=ITEM_FIELDS, limit_page_length=1), kind
		)[0]
		uom = cell(r, "uom")
		item.qty = flt(cell(r, "qty").replace(",", "")) or 1
		if cell(r, "rate"):
			item.rate = flt(cell(r, "rate").replace(",", ""))
		item.uom = uom if uom in item.uoms else item.stock_uom
		item.approx = 1 if approx else 0
		item.source_text = code or name
		out.append(item)
	return {"rows": out, "missing": missing}


@frappe.whitelist()
def search_parties(kind, txt=None, company=None):
	"""ผู้ขาย (จัดซื้อ) / ลูกค้า (ขาย) ไม่รวมรายที่จำกัดให้ทำรายการกับบริษัทอื่นเท่านั้น (Allowed To Transact With)"""
	from consbiz import site_docs

	site_docs.config_of(kind)
	field = site_docs.FORM[kind]["party"]
	if not field:
		return []
	doctype = site_docs.PARTY_DOCTYPE[field]
	label = "supplier_name" if doctype == "Supplier" else "customer_name"
	filters = {"disabled": 0}
	if company:
		restricted = frappe.get_all(
			"Allowed To Transact With", filters={"parenttype": doctype}, fields=["parent", "company"]
		)
		allowed = {r.parent for r in restricted if r.company == company}
		blocked = {r.parent for r in restricted} - allowed
		if blocked:
			filters["name"] = ("not in", list(blocked))
	meta = frappe.get_meta(doctype)
	extra = [f for f in ("tax_id", "branch_code") if meta.has_field(f)]
	or_filters = None
	if txt:
		like = f"%{txt.strip()}%"
		or_filters = {"name": ("like", like), label: ("like", like)}
		if "tax_id" in extra:
			or_filters["tax_id"] = ("like", like)
	rows = frappe.get_list(
		doctype,
		filters=filters,
		or_filters=or_filters,
		fields=["name as value", f"{label} as label", *extra],
		order_by="modified desc",
		limit_page_length=30,
	)
	for r in rows:
		r.description = party_note(r.pop("tax_id", None), r.pop("branch_code", None))
	return rows


def party_note(tax_id, branch):
	"""บรรทัดรองของตัวเลือกคู่ค้า: เลขประจำตัวผู้เสียภาษี · สาขา (00000 = สำนักงานใหญ่)"""
	parts = []
	if tax_id:
		parts.append(_("เลขภาษี {0}").format(tax_id))
	if branch:
		branch = str(branch).strip()
		parts.append(_("สำนักงานใหญ่") if branch in ("00000", "0") else _("สาขา {0}").format(branch))
	return " · ".join(parts) or None


# ดึงรายการจากเอกสารอื่นเข้าฟอร์ม (ปุ่ม "ดึงจากเอกสาร" ใต้ตารางรายการ, ตกลง 2026-12-11)
# kind ปลายทาง → แหล่ง → (DocType, mapper ของ ERPNext, ช่องอ้างอิงของแถวปลายทาง: (เอกสาร, แถว))
PULL_SOURCES = {
	"po": {
		"mr": (
			"Material Request",
			"erpnext.stock.doctype.material_request.material_request.make_purchase_order",
			("material_request", "material_request_item"),
		),
		"sq": (
			"Supplier Quotation",
			"erpnext.buying.doctype.supplier_quotation.supplier_quotation.make_purchase_order",
			("supplier_quotation", "supplier_quotation_item"),
		),
	},
}
# ช่องของแถวที่คัดลอกจากแถวที่ดึงมา (นอกจากช่องอ้างอิง) ถ้าแถวปลายทางมีช่องนั้น
PULL_ROW_FIELDS = ("custom_wbs",)


def pull_config(kind, source):
	sources = PULL_SOURCES.get(kind) or {}
	if source not in sources:
		frappe.throw(_("ดึงรายการจากเอกสารชนิดนี้ไม่ได้"))
	return sources[source]


@frappe.whitelist()
def pull_sources(kind, source, company=None, supplier=None, project=None, txt=None, required_by=None):
	"""เอกสารที่ดึงรายการเข้าฟอร์มได้ (ส่งแล้ว ยังดำเนินการไม่ครบ ตามสิทธิ์อ่าน)
	ใบขอซื้อ: ประเภทซื้อ ของบริษัท/โครงการเดียวกัน, ใบเสนอราคา: ของผู้ขายที่เลือก (ยังไม่เลือก = ทุกผู้ขาย)"""
	from consbiz import site_docs

	site_docs.config_of(kind)
	doctype = pull_config(kind, source)[0]
	meta = frappe.get_meta(doctype)
	filters = {"docstatus": 1}
	if company:
		filters["company"] = company
	if source == "mr":
		filters.update(material_request_type="Purchase", status=("in", ["Pending", "Partially Ordered"]))
		if project and meta.has_field("custom_project"):
			filters["custom_project"] = project
		if required_by:
			filters["schedule_date"] = ("<=", required_by)
		fields = ["name", "transaction_date", "schedule_date", "status", "per_ordered", "owner"]
		if meta.has_field("custom_project"):
			fields.append("custom_project as project")
	else:
		filters["status"] = "Submitted"
		if supplier:
			filters["supplier"] = supplier
		fields = ["name", "transaction_date", "valid_till", "status", "supplier", "supplier_name", "grand_total", "currency"]
	or_filters = None
	if txt:
		like = f"%{txt.strip()}%"
		or_filters = {"name": ("like", like)}
		if source == "sq":
			or_filters["supplier_name"] = ("like", like)
	rows = frappe.get_list(
		doctype,
		filters=filters,
		or_filters=or_filters,
		fields=fields,
		order_by="transaction_date desc, modified desc",
		limit_page_length=50,
	)
	if rows:
		child = frappe.get_meta(doctype).get_field("items").options
		count_of = {}
		for parent in frappe.get_all(
			child, filters={"parent": ("in", [r.name for r in rows]), "parenttype": doctype}, pluck="parent"
		):
			count_of[parent] = count_of.get(parent, 0) + 1
		for r in rows:
			r.items = count_of.get(r.name, 0)
			if source == "mr":
				r.owner_name = frappe.utils.get_fullname(r.pop("owner"))
	return rows


@frappe.whitelist()
def pull_items(kind, source, names, company=None, rows=None):
	"""รายการที่ยังดำเนินการไม่ครบของเอกสารที่เลือก ผ่าน mapper ของ ERPNext (ยอดคงเหลือ หน่วย ราคา)
	แถวที่ได้มี links = ช่องอ้างอิงเอกสาร/แถวต้นทาง apply_form ตรวจอีกครั้งก่อนบันทึก"""
	from consbiz import site_docs

	site_docs.config_of(kind)
	doctype, method, (doc_field, row_field) = pull_config(kind, source)
	names = frappe.parse_json(names) if isinstance(names, str) else names
	# rows = เลือกทีละรายการ: เฉพาะแถวต้นทางเหล่านี้ (ว่าง = ทุกแถวที่ยังค้าง)
	wanted = set(frappe.parse_json(rows) if isinstance(rows, str) else rows or [])
	rows, parties, projects = [], set(), set()
	for name in names or []:
		src = frappe.get_doc(doctype, name)
		src.check_permission("read")
		if src.docstatus != 1:
			frappe.throw(_("{0} ต้องส่งแล้วจึงดึงรายการได้").format(name))
		if company and src.company != company:
			frappe.throw(_("{0} เป็นของบริษัทอื่น").format(name))
		if src.get("supplier"):
			parties.add(src.supplier)
		projects.add(src.get("custom_project") or src.get("project") or None)
		mapped = frappe.get_attr(method)(name)
		for row in mapped.get("items") or []:
			if not row.get(row_field) or flt(row.qty) <= 0 or (wanted and row.get(row_field) not in wanted):
				continue
			links = {doc_field: row.get(doc_field) or name, row_field: row.get(row_field)}
			for field in PULL_ROW_FIELDS:
				if row.get(field):
					links[field] = row.get(field)
			rows.append(
				{
					"key": None,
					"item_code": row.item_code,
					"item_name": row.item_name,
					"qty": flt(row.qty),
					"uom": row.uom,
					"stock_uom": row.get("stock_uom"),
					"rate": flt(row.get("rate")),
					"description": row.get("description"),
					"schedule_date": row.get("schedule_date"),
					"uoms": site_docs.item_uoms(row.item_code),
					"links": links,
				}
			)
	if len(parties) > 1:
		frappe.throw(_("ใบเสนอราคาที่เลือกมาจากผู้ขายต่างกัน เลือกของผู้ขายรายเดียว"))
	supplier = next(iter(parties), None)
	return {
		"rows": rows,
		# โครงการเดียวกันทุกใบ = ใช้เป็นโครงการของฟอร์มได้ (ฟอร์มยังไม่ระบุ)
		"project": next(iter(projects)) if len(projects) == 1 else None,
		"supplier": supplier,
		"supplier_label": frappe.db.get_value("Supplier", supplier, "supplier_name") if supplier else None,
	}


def apply_pull_links(row, kind, links):
	"""ใส่ช่องอ้างอิงของแถวที่ดึงมา (เฉพาะแถวใหม่) หลังตรวจว่าแถวต้นทางเป็นของเอกสารนั้น ส่งแล้ว อ่านได้ และสินค้าตรงกัน"""
	if not links:
		return
	links = frappe.parse_json(links) if isinstance(links, str) else links
	for doctype, _method, (doc_field, row_field) in (PULL_SOURCES.get(kind) or {}).values():
		parent, child_name = links.get(doc_field), links.get(row_field)
		if not (parent and child_name):
			continue
		child = frappe.get_meta(doctype).get_field("items").options
		src = frappe.db.get_value(child, child_name, ["parent", "item_code"], as_dict=True)
		if not src or src.parent != parent or src.item_code != row.item_code:
			frappe.throw(_("รายการ {0} ไม่ตรงกับ {1}").format(row.item_code, parent))
		if frappe.db.get_value(doctype, parent, "docstatus") != 1 or not frappe.has_permission(
			doctype, "read", parent
		):
			frappe.throw(_("ดึงรายการจาก {0} ไม่ได้").format(parent))
		row.set(doc_field, parent)
		row.set(row_field, child_name)
	for field in PULL_ROW_FIELDS:
		if links.get(field) and row.meta.has_field(field):
			row.set(field, links[field])


@frappe.whitelist()
def search_warehouses(company, txt=None):
	if not company:
		return []
	like = f"%{(txt or '').strip()}%"
	rows = frappe.get_list(
		"Warehouse",
		filters=active_leaf_filters(company),
		or_filters={"name": ("like", like), "warehouse_name": ("like", like)},
		fields=WAREHOUSE_DELIVERY_FIELDS,
		order_by="warehouse_name asc, name asc",
		limit_page_length=30,
	)
	return [
		{"value": row.name, "label": row.warehouse_name, "description": row.name, "delivery": warehouse_delivery(row)}
		for row in rows
	]


def active_leaf_filters(company):
	return {"company": company, "is_group": 0, "disabled": 0}


@frappe.whitelist()
def search_cost_centers(company, txt=None):
	if not company:
		return []
	like = f"%{(txt or '').strip()}%"
	return frappe.get_list(
		"Cost Center",
		filters=active_leaf_filters(company),
		or_filters={"name": ("like", like), "cost_center_name": ("like", like)},
		fields=["name as value", "name as label"],
		order_by="name asc",
		limit_page_length=30,
	)


@frappe.whitelist()
def search_signatures(txt=None):
	"""ผู้ขอ/ผู้อนุมัติของใบขอซื้อ (Signature: ชื่อ + ลายเซ็น)"""
	or_filters = None
	if txt:
		like = f"%{txt.strip()}%"
		or_filters = {"name": ("like", like), "full_name": ("like", like)}
	return frappe.get_list(
		"Signature",
		or_filters=or_filters,
		fields=["name as value", "full_name as label"],
		order_by="full_name asc",
		limit_page_length=30,
	)
