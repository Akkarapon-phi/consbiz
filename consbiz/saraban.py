# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

"""หมวดสารบรรณของแอปออฟฟิศ (/conserp/saraban): หนังสือเข้า, หนังสือออก, ใบนำส่งเอกสาร, ใบปะหน้าซอง
หน้าจอครอบ DocType เดิม (Letter In / Letter Out / Transmittal / Envelope) กฎของเอกสารอยู่ใน DocType เหมือนเดิม
แอปส่งเฉพาะช่องที่กรอกได้ตาม KINDS หลัง Submit แก้ได้เฉพาะช่อง after (Allow on Submit ของ DocType)
หนังสือเข้า: Submit แล้วเสนออนุมัติ → ผู้อนุมัติ (Role Approver) อนุมัติ/ไม่อนุมัติ ระหว่างรอ ถอนเรื่อง/เปลี่ยนผู้อนุมัติได้
(ขั้นตอนเดียวกับปุ่มในฟอร์มระบบเต็ม public/js ของ letter_in.js แจ้งผู้อนุมัติด้วย Assign To)"""

import frappe
from frappe import _
from frappe.contacts.doctype.address.address import get_default_address
from frappe.desk.form import assign_to
from frappe.utils import cint, date_diff, getdate, now_datetime, nowdate

from consbiz import row_social, store_app
from consbiz.consbiz.doctype.envelope.envelope import make_envelope
from consbiz.site_app import pdf_url

LIST_LIMIT = 500
# หนังสือที่มี "กำหนดตอบกลับ" (due_date) และการมอบหมายงาน (ToDo) เหมือนกัน
TRACKED = {"letters-in": "Letter In", "letters-out": "Letter Out"}
TRACKED_LABEL = {"letters-in": "หนังสือเข้า", "letters-out": "หนังสือออก"}
ANSWERED_OUT = ("อนุมัติ", "ไม่อนุมัติ")
# ข้อความ ToDo ของการเสนออนุมัติ (ไม่ใช่งานมอบหมาย จึงไม่มีช่องติ๊กรับทราบ)
APPROVAL_TODO = "เสนออนุมัติหนังสือรับ"
APPROVER_ROLE = "Approver"

# สถานะของหนังสือเข้า (ค่าใน DocType เป็นภาษาไทย)
LI_WAIT, LI_PROPOSE, LI_APPROVED, LI_REJECTED = "รอเสนอ", "เสนออนุมัติ", "อนุมัติ", "ไม่อนุมัติ"
# ดำเนินการเสร็จสิ้น (ขั้นสุดท้าย): ปิดเรื่องแล้วลบไฟล์แนบ (ไฟล์แนบใช้ตรวจสอบระหว่างดำเนินการเท่านั้น ตัวจริงเก็บที่อื่น)
LI_DONE = "เสร็จสิ้น"
LI_CLOSED = (LI_APPROVED, LI_REJECTED, LI_DONE)
# ขั้นเสร็จสิ้นของหนังสือเข้า/ออก: ช่องสถานะของแต่ละชนิด ค่า "เสร็จสิ้น" เหมือนกัน
# ตั้งสถานะนี้ทางไหนก็ตาม (แอป/ระบบเต็ม) controller เรียก on_done: ลงวันที่เสร็จสิ้นและลบไฟล์แนบ
DONE = "เสร็จสิ้น"
STATUS_FIELD = {"letters-in": "status", "letters-out": "document_status"}
KIND_OF = {doctype: kind for kind, doctype in TRACKED.items()}

KINDS = {
	"letters-in": {
		"doctype": "Letter In",
		"fields": (
			"document_no",
			"title",
			"document_date",
			"company",
			"project",
			"receiver",
			"receive_date",
			"due_date",
		),
		"list": (
			"document_no",
			"title",
			"document_date",
			"receive_date",
			"due_date",
			"company",
			"project",
			"status",
			"receiver_name",
			"approver",
			"approver_name",
		),
		"date": "receive_date",
		"after": ("due_date",),
	},
	"letters-out": {
		"doctype": "Letter Out",
		"fields": (
			"title",
			"document_date",
			"company",
			"project",
			"sender",
			"sent_date",
			"receiver",
			"receive_date",
			"due_date",
			"document_status",
		),
		"list": (
			"title",
			"document_date",
			"sent_date",
			"company",
			"project",
			"sender_name",
			"receiver",
			"receive_date",
			"due_date",
			"document_status",
		),
		"date": "sent_date",
		"after": ("document_status", "due_date"),
	},
	"transmittals": {
		"doctype": "Transmittal",
		"fields": (
			"company",
			"title",
			"project",
			"date",
			"to_date",
			"recipient_type",
			"party",
			"recipient_name",
			"contact_person",
		),
		"items": (
			"reference_doctype",
			"reference_name",
			"document_no",
			"date",
			"description",
			"qty",
			"unit",
			"amount",
			"remark",
		),
		"list": (
			"title",
			"date",
			"company",
			"project",
			"recipient_type",
			"recipient_name",
			"status",
			"sent_date",
		),
		"date": "date",
		"after": ("sent_date", "received_by", "received_date"),
	},
	"envelopes": {
		"doctype": "Envelope",
		"fields": (
			"company",
			"from",
			"sender",
			"sender_name",
			"sender_tel",
			"send_date",
			"to",
			"receiver",
			"remark",
			"reference_doctype",
			"reference_name",
		),
		"list": ("company", "send_date", "to", "receiver", "remark", "sender_name", "reference_name"),
		"date": "send_date",
		"after": (),
	},
}

# ค้นหาในฟอร์ม: {DocType: ช่องชื่อที่แสดง}
SEARCH = {
	"Project": "project_name",
	"Customer": "customer_name",
	"Supplier": "supplier_name",
	"User": "full_name",
	"Address": "address_title",
	"Contact": "full_name",
}
# Print Format ของใบปะหน้า (ขนาดซอง) ที่ให้เลือกในแอป ตัวแรก = ค่าตั้งต้น
ENVELOPE_FORMATS = ("Envelope", "Envelope DL", "Envelope 9/125")


def config_of(kind):
	if kind not in KINDS:
		frappe.throw(_("ไม่รองรับเอกสารชนิดนี้"), frappe.PermissionError)
	return KINDS[kind]


def saraban_kinds():
	"""ชนิดเอกสารที่ผู้ใช้อ่านได้ (ไม่มีเลย = ไม่เห็นหมวดสารบรรณ)"""
	return [kind for kind, config in KINDS.items() if frappe.has_permission(config["doctype"], "read")]


def boot_permissions():
	"""สิทธิ์ของแต่ละชนิด (boot.saraban) ชนิดที่อ่านไม่ได้ไม่อยู่ในรายการ = ไม่มีเมนู"""
	return {
		kind: {"create": bool(frappe.has_permission(KINDS[kind]["doctype"], "create"))}
		for kind in saraban_kinds()
	}


def status_of(kind, row):
	"""(ป้าย, สี) ของเอกสารในแอป"""
	if cint(row.get("docstatus")) == 2:
		return _("ยกเลิก"), "rose"
	if cint(row.get("docstatus")) == 0:
		return _("ร่าง"), "gray"
	if kind == "letters-in":
		return {
			LI_PROPOSE: (_("รออนุมัติ"), "amber"),
			LI_APPROVED: (_("อนุมัติ"), "green"),
			LI_REJECTED: (_("ไม่อนุมัติ"), "rose"),
			LI_DONE: (_("เสร็จสิ้น"), "green"),
		}.get(row.get("status"), (_("รอเสนอ"), "blue"))
	if kind == "letters-out":
		return {
			"พิจารณา": (_("พิจารณา"), "amber"),
			"อนุมัติ": (_("อนุมัติ"), "green"),
			"ไม่อนุมัติ": (_("ไม่อนุมัติ"), "rose"),
			DONE: (_("เสร็จสิ้น"), "green"),
		}.get(row.get("document_status"), (_("ดำเนินการ"), "blue"))
	if kind == "transmittals":
		return {
			"Sent": (_("ส่งแล้ว"), "blue"),
			"Received": (_("รับแล้ว"), "green"),
		}.get(row.get("status"), (_("รอส่ง"), "amber"))
	return _("ส่งแล้ว"), "green"


def due_left(kind, row):
	"""วันที่เหลือถึงกำหนดตอบ (ลบ = เลยกำหนด) None = ไม่มีกำหนด / ยังเป็นร่าง / เรื่องจบแล้ว"""
	if kind not in TRACKED or cint(row.get("docstatus")) != 1 or not row.get("due_date"):
		return None
	if kind == "letters-in" and row.get("status") in LI_CLOSED:
		return None
	if kind == "letters-out" and row.get("document_status") in (*ANSWERED_OUT, DONE):
		return None
	return date_diff(row["due_date"], nowdate())


def todo_filters(user=None):
	return {
		"reference_type": ("in", list(TRACKED.values())),
		"allocated_to": user or frappe.session.user,
		"status": "Open",
		"description": ("not like", f"{APPROVAL_TODO}%"),
	}


def with_labels(kind, rows):
	to_ack = set()
	if kind in TRACKED:
		to_ack = set(
			frappe.get_all(
				"ToDo",
				filters={**todo_filters(), "reference_type": TRACKED[kind]},
				pluck="reference_name",
			)
		)
	for row in rows:
		row["status_label"], row["status_tone"] = status_of(kind, row)
		row["due_left"] = due_left(kind, row)
		row["to_ack"] = 1 if row.get("name") in to_ack else 0
	return rows


@frappe.whitelist()
def get_list(kind, company=None, project=None):
	config = config_of(kind)
	frappe.has_permission(config["doctype"], "read", throw=True)
	filters = {}
	if company:
		filters["company"] = company
	if project and kind != "envelopes":
		filters["project"] = project
	rows = row_social.get_list(
		config["doctype"],
		filters=filters,
		fields=["name", "docstatus", "modified", *config["list"]],
		order_by=f"{config['date']} desc, creation desc",
		limit_page_length=LIST_LIMIT,
	)
	return with_labels(kind, rows)


@frappe.whitelist()
def check_document_no(document_no, company, name=None):
	"""ตรวจเลขที่หนังสือเข้าว่าซ้ำไหม (ฟอร์มเรียกระหว่างพิมพ์) duplicate = เอกสารที่ใช้เลขนี้แล้ว suggest = เลขที่ว่างที่ใกล้เคียง"""
	from consbiz.consbiz.doctype.letter_in.letter_in import find_duplicate_no, suggest_document_no

	frappe.has_permission("Letter In", "read", throw=True)
	duplicate = find_duplicate_no(document_no, company, name)
	return {
		"duplicate": duplicate,
		"suggest": suggest_document_no(document_no, company, name) if duplicate else None,
	}


@frappe.whitelist()
def get_summary(company=None, project=None, **_kwargs):
	"""ตัวเลขบนเมนู: หนังสือเข้าที่รอผู้ใช้คนนี้อนุมัติ และใบนำส่งที่ยังไม่ได้ส่ง"""
	out = {}
	if frappe.has_permission("Letter In", "read"):
		filters = {"docstatus": 1, "status": LI_PROPOSE, "approver": frappe.session.user}
		if company:
			filters["company"] = company
		out["to_approve"] = {"count": frappe.db.count("Letter In", filters)}
	if frappe.has_permission("Transmittal", "read"):
		filters = {"docstatus": 1, "status": "To Send"}
		if company:
			filters["company"] = company
		if project:
			filters["project"] = project
		out["to_send"] = {
			"count": len(frappe.get_list("Transmittal", filters=filters, pluck="name", limit=999))
		}
	for kind, doctype in TRACKED.items():
		if not frappe.has_permission(doctype, "read"):
			continue
		out[f"{kind}_todo"] = {
			"count": frappe.db.count("ToDo", {**todo_filters(), "reference_type": doctype})
		}
		out[f"{kind}_overdue"] = {"count": overdue_count(kind, company, project)}
	return out


def overdue_count(kind, company=None, project=None):
	filters = {"docstatus": 1, "due_date": ("<", nowdate())}
	if company:
		filters["company"] = company
	if project:
		filters["project"] = project
	rows = frappe.get_list(
		TRACKED[kind],
		filters=filters,
		fields=["name", "docstatus", "due_date", "status" if kind == "letters-in" else "document_status"],
		limit_page_length=999,
	)
	return sum(1 for row in rows if due_left(kind, row) is not None)


def load_doc(kind, name):
	doc = frappe.get_doc(config_of(kind)["doctype"], name)
	doc.check_permission("read")
	return doc


def serialize(kind, doc):
	config = config_of(kind)
	out = doc.as_dict(no_default_fields=True)
	out.update(
		name=doc.name if not doc.is_new() else None, docstatus=doc.docstatus, modified=str(doc.modified or "")
	)
	if config.get("items"):
		out["items"] = [
			{**row.as_dict(no_default_fields=True), "name": row.name} for row in doc.get("transmittal_list")
		]
		out.pop("transmittal_list", None)
	out["status_label"], out["status_tone"] = status_of(kind, out)
	out["due_left"] = due_left(kind, out)
	labels = {}
	for field in ("project", "party", "from", "to", "receiver"):
		if field == "receiver" and kind != "envelopes":
			continue
		value = doc.get(field)
		doctype = link_doctype(kind, field, doc)
		if value and doctype:
			labels[field] = label_of(doctype, value)
	out["labels"] = labels
	if kind == "envelopes":
		out["from_display"] = address_text(doc.get("from"))
		out["to_display"] = address_text(doc.get("to"))
	return out


def link_doctype(kind, field, doc):
	if field == "party":
		return doc.get("party_type")
	return {
		"project": "Project",
		"from": "Address",
		"to": "Address",
		"receiver": "Contact",
	}.get(field)


def label_of(doctype, name):
	field = SEARCH.get(doctype)
	label = frappe.db.get_value(doctype, name, field) if field else None
	return label or name


def address_text(name):
	if not name:
		return ""
	from frappe.contacts.doctype.address.address import get_address_display

	return get_address_display(name) or ""


def form_setup(kind):
	if kind == "transmittals":
		from consbiz.consbiz.doctype.transmittal.transmittal import get_source_doctypes

		return {"sources": get_source_doctypes()}
	if kind == "letters-in":
		return {"approvers": approvers()}
	return {}


def new_doc(kind, company=None, project=None):
	config = config_of(kind)
	doc = frappe.new_doc(config["doctype"])
	if company:
		doc.company = company
	if project and kind != "envelopes":
		doc.project = project
	if kind == "letters-in":
		doc.receiver = frappe.session.user
		doc.receive_date = nowdate()
		doc.status = LI_WAIT
	elif kind == "letters-out":
		doc.sender = frappe.session.user
		doc.sent_date = nowdate()
		doc.document_status = "ดำเนินการ"
	elif kind == "transmittals":
		doc.date = nowdate()
	elif kind == "envelopes":
		doc.sender = frappe.session.user
		doc.send_date = nowdate()
		doc.sender_name, doc.sender_tel = frappe.db.get_value(
			"User", frappe.session.user, ["full_name", "mobile_no"]
		) or (None, None)
		if company:
			doc.set("from", get_default_address("Company", company))
	return doc


@frappe.whitelist()
def get_form(kind, name=None, source=None, company=None, project=None):
	"""ค่าตั้งต้นของฟอร์ม name = ร่างที่แก้ source = ใบนำส่งต้นทางของใบปะหน้าใหม่"""
	config = config_of(kind)
	if name:
		doc = load_doc(kind, name)
		doc.check_permission("write")
		if doc.docstatus != 0:
			frappe.throw(_("เอกสารนี้ Submit แล้ว แก้ในฟอร์มไม่ได้"))
	elif kind == "envelopes" and source:
		doc = make_envelope("Transmittal", source)
		doc.check_permission("create")
	else:
		doc = new_doc(kind, company, project)
		doc.check_permission("create")
	return {
		"doc": serialize(kind, doc),
		"setup": form_setup(kind),
		"can_submit": bool(frappe.has_permission(config["doctype"], "submit")),
	}


def actions_of(kind, doc):
	"""ปุ่มของหน้าดูเอกสาร (สิทธิ์ของผู้ใช้คนนี้)"""
	can_write = bool(doc.has_permission("write"))
	out = {
		"can_delete": store_app.can_delete(doc),
		"can_edit": doc.docstatus == 0 and can_write,
		"can_submit": doc.docstatus == 0 and bool(doc.has_permission("submit")),
		"can_cancel": doc.docstatus == 1 and bool(doc.has_permission("cancel")),
		"can_update": doc.docstatus == 1 and can_write and bool(config_of(kind)["after"]),
	}
	if kind == "letters-in" and doc.docstatus == 1:
		me = frappe.session.user
		waiting = doc.status == LI_PROPOSE
		is_approver = waiting and doc.approver == me
		out.update(
			can_propose=can_write and doc.status not in (LI_PROPOSE, LI_APPROVED, LI_DONE),
			can_decide=is_approver,
			can_withdraw=waiting and can_write and not is_approver,
			can_change_approver=waiting and (can_write or is_approver or APPROVER_ROLE in frappe.get_roles()),
		)
	if kind in TRACKED:
		done = doc.get(STATUS_FIELD[kind]) == DONE
		out["can_attach"] = doc.docstatus < 2 and not done and can_write
		# หนังสือเข้าระหว่างรออนุมัติยังปิดเรื่องไม่ได้ / หนังสือออกที่เสร็จสิ้นแล้วไม่ต้องแก้สถานะอีก
		out["can_complete"] = (
			doc.docstatus == 1 and can_write and not done and doc.get("status") != LI_PROPOSE
			if kind == "letters-in"
			else doc.docstatus == 1 and can_write and not done
		)
		if done:
			out["can_update"] = False
	if kind == "transmittals" and doc.docstatus == 1:
		out["can_envelope"] = bool(frappe.has_permission("Envelope", "create"))
	return out


@frappe.whitelist()
def get_view(kind, name):
	doc = load_doc(kind, name)
	result = {"doc": serialize(kind, doc), **actions_of(kind, doc)}
	if kind == "transmittals":
		result["pdf_url"] = pdf_url("Transmittal", name)
		result["envelopes"] = frappe.get_list(
			"Envelope",
			filters={"reference_doctype": "Transmittal", "reference_name": name, "docstatus": ("<", 2)},
			fields=["name", "send_date", "docstatus"],
			order_by="creation desc",
		)
	elif kind == "envelopes":
		result["prints"] = [
			{"format": fmt, "url": envelope_pdf_url(name, fmt)}
			for fmt in ENVELOPE_FORMATS
			if frappe.db.exists("Print Format", fmt)
		]
	if kind in TRACKED:
		result["files"] = files_of(doc)
	if kind == "letters-in":
		if doc.docstatus == 1:
			result["approvers"] = approvers()
	return result


def envelope_pdf_url(name, print_format):
	from urllib.parse import urlencode

	generator = (
		frappe.db.get_value("Print Format", print_format, "pdf_generator")
		or frappe.db.get_single_value("Print Settings", "pdf_generator")
		or "wkhtmltopdf"
	)
	params = {
		"doctype": "Envelope",
		"name": name,
		"format": print_format,
		"no_letterhead": 1,
		"pdf_generator": generator,
	}
	return "/api/method/frappe.utils.print_format.download_pdf?" + urlencode(params)


def fill(kind, doc, data):
	config = config_of(kind)
	for field in config["fields"]:
		if field in data:
			doc.set(field, data[field] or None)
	if config.get("items"):
		existing = {row.name for row in doc.get("transmittal_list")}
		doc.set("transmittal_list", [])
		for row in data.get("items") or []:
			values = {field: row.get(field) for field in config["items"] if field in row}
			if row.get("name") in existing:
				values["name"] = row["name"]
			doc.append("transmittal_list", values)


@frappe.whitelist(methods=["POST"])
def save_doc(kind, data, submit=0):
	"""บันทึก/แก้ร่าง แล้ว Submit ถ้า submit=1"""
	config = config_of(kind)
	data = store_app.parse(data)
	if data.get("name"):
		doc = load_doc(kind, data["name"])
		if doc.docstatus != 0:
			frappe.throw(_("เอกสารนี้ Submit แล้ว แก้ในฟอร์มไม่ได้"))
		if data.get("modified") and str(doc.modified) != data["modified"]:
			frappe.throw(_("เอกสารนี้ถูกแก้ไขจากที่อื่น โหลดใหม่ก่อนบันทึก"))
	else:
		doc = frappe.new_doc(config["doctype"])
		if kind == "letters-in":
			doc.status = LI_WAIT
	fill(kind, doc, data)
	doc.save()
	if cint(submit):
		doc.submit()
	return {"name": doc.name, "docstatus": doc.docstatus}


@frappe.whitelist(methods=["POST"])
def submit_doc(kind, name):
	doc = load_doc(kind, name)
	doc.submit()
	return get_view(kind, name)


@frappe.whitelist(methods=["POST"])
def cancel_doc(kind, name):
	doc = load_doc(kind, name)
	doc.cancel()
	return get_view(kind, name)


@frappe.whitelist(methods=["POST"])
def delete_doc(kind, name):
	store_app.delete_document(load_doc(kind, name))


@frappe.whitelist(methods=["POST"])
def update_submitted(kind, name, data):
	"""แก้หลัง Submit: สถานะหนังสือออก, วันที่ส่ง/ผู้รับ/วันที่รับของใบนำส่ง"""
	config = config_of(kind)
	data = store_app.parse(data)
	doc = load_doc(kind, name)
	if doc.docstatus != 1:
		frappe.throw(_("ใช้ได้กับเอกสารที่ Submit แล้วเท่านั้น"))
	doc.check_permission("write")
	if kind in TRACKED and data.get(STATUS_FIELD[kind]) == DONE and doc.get(STATUS_FIELD[kind]) != DONE:
		frappe.throw(_("ใช้ปุ่ม เสร็จสิ้น เพื่อปิดเรื่อง (ไฟล์แนบจะถูกลบ)"))
	for field in config["after"]:
		if field in data:
			doc.set(field, data[field] or None)
	doc.save()
	return get_view(kind, name)


# ---------------------------------------------------------------- ค้นหาในฟอร์ม


@frappe.whitelist()
def search(doctype, txt="", company=None, address=None):
	"""ช่องค้นหาของฟอร์ม Address ของบริษัท (company) / Contact ที่อยู่ address นั้น (address)"""
	label = SEARCH.get(doctype)
	if not label:
		frappe.throw(_("ค้นหา {0} ไม่ได้").format(doctype))
	if not saraban_kinds():
		frappe.throw(_("ไม่มีสิทธิ์"), frappe.PermissionError)
	txt = (txt or "").strip()
	filters = []
	if doctype == "User":
		filters += [
			["enabled", "=", 1],
			["user_type", "=", "System User"],
			["name", "not in", ("Administrator", "Guest")],
		]
	if doctype == "Address":
		filters.append(["disabled", "=", 0])
		if company:
			filters += [
				["Dynamic Link", "link_doctype", "=", "Company"],
				["Dynamic Link", "link_name", "=", company],
			]
	if doctype == "Contact" and address:
		filters.append(["address", "=", address])
	if doctype in ("Customer", "Supplier"):
		filters.append(["disabled", "=", 0])
	or_filters = [["name", "like", f"%{txt}%"], [label, "like", f"%{txt}%"]] if txt else None
	fields = ["name", f"{label} as label"]
	if doctype == "Address":
		fields += ["address_line1", "city"]
	rows = frappe.get_list(
		doctype,
		filters=filters,
		or_filters=or_filters,
		fields=fields,
		order_by="modified desc",
		limit_page_length=30,
		distinct=True,
	)
	out = []
	for row in rows:
		description = " ".join(filter(None, [row.get("address_line1"), row.get("city")])) or (
			row.name if row.label and row.label != row.name else ""
		)
		out.append({"value": row.name, "label": row.label or row.name, "description": description})
	return out


@frappe.whitelist()
def address_display(name):
	frappe.has_permission("Address", "read", name, throw=True)
	return address_text(name)


@frappe.whitelist()
def user_contact(user):
	"""ชื่อและเบอร์ของผู้ส่ง (ใบปะหน้า)"""
	frappe.has_permission("Envelope", "read", throw=True)
	values = frappe.db.get_value("User", user, ["full_name", "mobile_no"], as_dict=True) or {}
	return {"sender_name": values.get("full_name"), "sender_tel": values.get("mobile_no")}


@frappe.whitelist()
def transmittal_documents(
	source, company, recipient_type=None, party=None, from_date=None, to_date=None, project=None, exclude=None
):
	"""เอกสารที่ดึงเข้าใบนำส่งได้ (transmittal.get_documents ตรวจสิทธิ์อ่านของเอกสารต้นทางเอง)"""
	from consbiz.consbiz.doctype.transmittal.transmittal import get_documents

	frappe.has_permission("Transmittal", "write", throw=True)
	return get_documents(
		source,
		company,
		recipient_type=recipient_type,
		party=party,
		from_date=from_date,
		to_date=to_date,
		project=project,
		exclude=exclude,
	)


# ---------------------------------------------------------------- หนังสือเข้า: เสนออนุมัติ


def approvers():
	users = frappe.get_all(
		"Has Role", filters={"role": APPROVER_ROLE, "parenttype": "User"}, pluck="parent", distinct=True
	)
	users = [u for u in users if u not in ("Administrator", "Guest")]
	if not users:
		return []
	rows = frappe.get_all(
		"User",
		filters={"name": ("in", users), "enabled": 1},
		fields=["name", "full_name"],
		order_by="full_name asc",
	)
	return [{"value": r.name, "label": r.full_name or r.name, "description": r.name} for r in rows]


def letter_in(name):
	doc = load_doc("letters-in", name)
	if doc.docstatus != 1:
		frappe.throw(_("ต้อง Submit หนังสือก่อน"))
	return doc


def check_approver(user):
	if user not in {a["value"] for a in approvers()}:
		frappe.throw(_("{0} ไม่ได้เป็นผู้อนุมัติ (Role {1})").format(user, APPROVER_ROLE))


def save_after_submit(doc):
	# ผู้อนุมัติอาจไม่มีสิทธิ์เขียน Letter In: ตรวจสิทธิ์ของแต่ละขั้นแล้วก่อนเรียก
	doc.flags.ignore_permissions = True
	doc.save()


def assign(doc, user):  # ToDo ของขั้นเสนออนุมัติ: ข้อความต้องขึ้นต้น APPROVAL_TODO
	try:
		assign_to._add(
			{
				"doctype": doc.doctype,
				"name": doc.name,
				"assign_to": [user],
				"description": f"{APPROVAL_TODO} {doc.name}",
				"notify": 1,
			},
			ignore_permissions=True,
		)
	except frappe.DuplicateToDoError:
		frappe.clear_last_message()


def unassign(doc, user, close=False):
	if not user:
		return
	try:
		assign_to.set_status(
			doc.doctype,
			doc.name,
			assign_to=user,
			status="Closed" if close else "Cancelled",
			ignore_permissions=True,
		)
	except Exception:
		frappe.clear_last_message()


@frappe.whitelist(methods=["POST"])
def propose(name, approver):
	"""เสนออนุมัติ (ครั้งแรก หรือเสนอใหม่หลังถอนเรื่อง/ไม่อนุมัติ) ล้างผลพิจารณาเดิม"""
	doc = letter_in(name)
	if not actions_of("letters-in", doc).get("can_propose"):
		frappe.throw(_("เสนออนุมัติหนังสือนี้ไม่ได้"), frappe.PermissionError)
	check_approver(approver)
	doc.update({"status": LI_PROPOSE, "approver": approver, "approve_date": None, "approve_remark": ""})
	save_after_submit(doc)
	assign(doc, approver)
	return get_view("letters-in", name)


@frappe.whitelist(methods=["POST"])
def change_approver(name, approver):
	doc = letter_in(name)
	if not actions_of("letters-in", doc).get("can_change_approver"):
		frappe.throw(_("เปลี่ยนผู้อนุมัติไม่ได้"), frappe.PermissionError)
	check_approver(approver)
	current = doc.approver
	if current == approver:
		return get_view("letters-in", name)
	doc.approver = approver
	save_after_submit(doc)
	unassign(doc, current)
	assign(doc, approver)
	return get_view("letters-in", name)


@frappe.whitelist(methods=["POST"])
def withdraw(name):
	doc = letter_in(name)
	if not actions_of("letters-in", doc).get("can_withdraw"):
		frappe.throw(_("ถอนเรื่องไม่ได้"), frappe.PermissionError)
	current = doc.approver
	doc.update({"status": LI_WAIT, "approver": None})
	save_after_submit(doc)
	unassign(doc, current)
	return get_view("letters-in", name)


@frappe.whitelist(methods=["POST"])
def decide(name, approve, approve_date=None, remark=None):
	"""ผู้อนุมัติที่ถูกเสนอเท่านั้น ไม่อนุมัติต้องมีเหตุผล"""
	doc = letter_in(name)
	if not actions_of("letters-in", doc).get("can_decide"):
		frappe.throw(_("เฉพาะผู้อนุมัติที่ถูกเสนอเท่านั้น"), frappe.PermissionError)
	approve = cint(approve)
	remark = (remark or "").strip()
	if not approve and not remark:
		frappe.throw(_("กรุณาระบุเหตุผลที่ไม่อนุมัติ"))
	doc.update(
		{
			"status": LI_APPROVED if approve else LI_REJECTED,
			"approve_date": getdate(approve_date or nowdate()),
			"approve_remark": remark,
		}
	)
	save_after_submit(doc)
	unassign(doc, doc.approver, close=True)
	return get_view("letters-in", name)


# ---------------------------------------------------------------- หนังสือเข้า/ออก: ไฟล์แนบสำหรับตรวจสอบ / เสร็จสิ้น
# แนบด้วย upload_file ของ Frappe (ต้องมีสิทธิ์เขียน) ลบเองได้ระหว่างดำเนินการ และลบทั้งหมดอัตโนมัติเมื่อบันทึกว่าเสร็จสิ้น


def files_of(doc):
	return frappe.get_all(
		"File",
		filters={"attached_to_doctype": doc.doctype, "attached_to_name": doc.name, "is_folder": 0},
		fields=["name", "file_name", "file_url", "file_size", "owner", "creation"],
		order_by="creation asc",
	)


def drop_files(doc):
	for name in frappe.get_all(
		"File", filters={"attached_to_doctype": doc.doctype, "attached_to_name": doc.name}, pluck="name"
	):
		frappe.delete_doc("File", name, ignore_permissions=True)


def on_done(doc, method=None):
	"""controller ของ Letter In / Letter Out (on_update_after_submit): สถานะเพิ่งเป็นเสร็จสิ้น = ลงวันที่ + ลบไฟล์แนบ"""
	field = STATUS_FIELD[KIND_OF[doc.doctype]]
	if doc.get(field) != DONE:
		return
	if not doc.get("complete_date"):
		doc.db_set("complete_date", nowdate(), update_modified=False)
	drop_files(doc)


@frappe.whitelist(methods=["POST"])
def remove_file(kind, name, file):
	doc = tracked_doc(kind, name)
	if not actions_of(kind, doc).get("can_attach"):
		frappe.throw(_("ลบไฟล์แนบของหนังสือนี้ไม่ได้"), frappe.PermissionError)
	if frappe.db.get_value("File", file, ["attached_to_doctype", "attached_to_name"]) != (doc.doctype, name):
		frappe.throw(_("ไม่พบไฟล์แนบ"))
	frappe.delete_doc("File", file, ignore_permissions=True)
	return get_view(kind, name)


@frappe.whitelist(methods=["POST"])
def complete(kind, name, complete_date=None):
	"""ดำเนินการเรียบร้อย: ปิดเรื่อง (หนังสือเข้าระหว่างรออนุมัติทำไม่ได้) controller ลบไฟล์แนบทั้งหมด (on_done)"""
	doc = tracked_doc(kind, name)
	if not actions_of(kind, doc).get("can_complete"):
		frappe.throw(_("บันทึกเสร็จสิ้นไม่ได้"), frappe.PermissionError)
	doc.update({STATUS_FIELD[kind]: DONE, "complete_date": getdate(complete_date or nowdate())})
	doc.save()
	return get_view(kind, name)


# ---------------------------------------------------------------- ติดตามเรื่อง: มอบหมาย / รับทราบ / ความเห็น / ประวัติ


def tracked_doc(kind, name):
	if kind not in TRACKED:
		frappe.throw(_("ชนิดเอกสารนี้ไม่มีการมอบหมายงาน"))
	return load_doc(kind, name)


def person(user):
	return {"user": user, "name": frappe.utils.get_fullname(user)} if user else None


def todos_of(doc):
	"""งานมอบหมายของเอกสาร (ไม่รวมที่ยกเลิก และไม่รวมขั้นเสนออนุมัติ)"""
	rows = frappe.get_all(
		"ToDo",
		filters={
			"reference_type": doc.doctype,
			"reference_name": doc.name,
			"status": ("!=", "Cancelled"),
			"description": ("not like", f"{APPROVAL_TODO}%"),
		},
		fields=["name", "allocated_to", "assigned_by", "description", "date", "status", "creation", "modified"],
		order_by="creation asc",
	)
	me = frappe.session.user
	return [
		{
			"name": row.name,
			"user": row.allocated_to,
			"user_name": frappe.utils.get_fullname(row.allocated_to),
			"by": person(row.assigned_by),
			"note": row.description,
			"due": row.date,
			"done": row.status == "Closed",
			"done_at": row.modified if row.status == "Closed" else None,
			"at": row.creation,
			"mine": row.allocated_to == me,
			"can_remove": row.assigned_by == me or bool(frappe.has_permission(doc.doctype, "write", doc)),
		}
		for row in rows
	]


@frappe.whitelist()
def get_activity(kind, name):
	"""ติดตามเรื่อง: งานที่มอบหมาย + ประวัติ (สร้าง/แก้/มอบหมาย/รับทราบ/ความเห็น) เรียงใหม่ไปเก่า"""
	from consbiz.site_docs import version_text

	doc = tracked_doc(kind, name)
	assignments = todos_of(doc)
	timeline = [{"type": "created", "by": person(doc.owner), "at": doc.creation, "text": _("สร้างเอกสาร")}]

	for v in frappe.get_all(
		"Version",
		filters={"ref_doctype": doc.doctype, "docname": name},
		fields=["owner", "creation", "data"],
		order_by="creation desc",
		limit_page_length=40,
	):
		try:
			data = frappe.parse_json(v.data or "{}")
			approval = approval_text(data) if doc.doctype == "Letter In" else done_text(data)
			text = approval or version_text(doc, data)
		except Exception:
			approval, text = None, ""
		if text:
			timeline.append(
				{"type": "approval" if approval else "edit", "by": person(v.owner), "at": v.creation, "text": text}
			)

	for c in frappe.get_all(
		"Comment",
		filters={
			"reference_doctype": doc.doctype,
			"reference_name": name,
			"comment_type": ("in", ("Comment", "Info", "Attachment", "Attachment Removed")),
		},
		fields=["name", "comment_type", "content", "owner", "creation"],
		order_by="creation desc",
		limit_page_length=80,
	):
		if c.comment_type == "Comment":
			timeline.append(
				{
					"type": "comment",
					"name": c.name,
					"by": person(c.owner),
					"at": c.creation,
					"html": c.content,
					"mine": c.owner == frappe.session.user,
				}
			)
		else:
			text = frappe.utils.strip_html(c.content or "").strip()[:200]
			prefix = {"Attachment": _("แนบไฟล์"), "Attachment Removed": _("ลบไฟล์แนบ")}.get(c.comment_type)
			timeline.append(
				{
					"type": "file" if prefix else "info",
					"by": person(c.owner),
					"at": c.creation,
					"text": f"{prefix} {text}" if prefix else text,
				}
			)

	for a in assignments:
		who = a["user_name"]
		timeline.append(
			{
				"type": "assign",
				"by": a["by"],
				"at": a["at"],
				"text": _("มอบหมายให้ {0}").format(who) + (f": {a['note']}" if a["note"] else ""),
			}
		)
		if a["done"]:
			timeline.append(
				{
					"type": "ack",
					"by": person(a["user"]),
					"at": a["done_at"],
					"text": _("รับทราบ"),
				}
			)
	timeline.sort(key=lambda t: str(t["at"]), reverse=True)
	return {
		"approval": approval_of(doc),
		"assignments": assignments,
		"timeline": timeline,
		"can": {"assign": bool(doc.has_permission("read")), "comment": bool(doc.has_permission("read"))},
	}


def approval_text(data):
	"""ขั้นอนุมัติของหนังสือเข้าจาก Version (เปลี่ยนสถานะ/ผู้อนุมัติ) เป็นข้อความประวัติ None = ไม่ใช่ขั้นอนุมัติ"""
	changed = {field: (old, new) for field, old, new in data.get("changed") or []}
	new_status = changed.get("status", (None, None))[1]
	approver = changed.get("approver", (None, None))[1]
	approver_name = changed.get("approver_name", (None, None))[1] or (
		frappe.utils.get_fullname(approver) if approver else ""
	)
	remark = changed.get("approve_remark", (None, None))[1]
	if new_status == LI_PROPOSE:
		return _("เสนออนุมัติให้ {0}").format(approver_name) if approver_name else _("เสนออนุมัติ")
	if new_status == LI_APPROVED:
		return _("อนุมัติ") + (f": {remark}" if remark else "")
	if new_status == LI_REJECTED:
		return _("ไม่อนุมัติ") + (f": {remark}" if remark else "")
	if new_status == LI_DONE:
		return _("ดำเนินการเสร็จสิ้น (ลบไฟล์แนบแล้ว)")
	if new_status == LI_WAIT and changed["status"][0] == LI_PROPOSE:
		return _("ดึงเรื่องกลับจากผู้อนุมัติ")
	if "status" not in changed and approver:
		return _("เปลี่ยนผู้อนุมัติเป็น {0}").format(approver_name)
	return None


def done_text(data):
	"""หนังสือออก: บรรทัดประวัติของขั้นเสร็จสิ้น (ขั้นอื่นใช้ข้อความแก้ไขทั่วไป)"""
	for field, _old, new in data.get("changed") or []:
		if field == "document_status" and new == DONE:
			return _("ดำเนินการเสร็จสิ้น (ลบไฟล์แนบแล้ว)")
	return None


def approval_of(doc):
	"""ขั้นอนุมัติที่รออยู่ (หนังสือเข้า): แสดงในงานที่มอบหมายเป็นแถวพิเศษ ไม่มีติ๊กรับทราบ (ตัดสินที่ปุ่มพิจารณาอนุมัติ)"""
	if doc.doctype != "Letter In" or doc.docstatus != 1 or doc.status != LI_PROPOSE or not doc.approver:
		return None
	todo = frappe.db.get_value(
		"ToDo",
		{
			"reference_type": doc.doctype,
			"reference_name": doc.name,
			"allocated_to": doc.approver,
			"status": "Open",
			"description": ("like", f"{APPROVAL_TODO}%"),
		},
		["assigned_by", "creation"],
		as_dict=True,
	)
	return {
		"user": doc.approver,
		"user_name": doc.approver_name or frappe.utils.get_fullname(doc.approver),
		"by": person(todo.assigned_by) if todo else None,
		"at": todo.creation if todo else None,
		"mine": doc.approver == frappe.session.user,
	}


@frappe.whitelist(methods=["POST"])
def assign_doc(kind, name, user, note=None, due=None):
	"""ใครที่เปิดเอกสารได้ก็มอบหมายได้ ผู้รับต้องเปิดเอกสารชนิดนี้ได้ (ไม่แชร์สิทธิ์ให้เอง) ผู้รับได้แจ้งเตือนจาก Assign To"""
	doc = tracked_doc(kind, name)
	if doc.docstatus == 2:
		frappe.throw(_("เอกสารที่ยกเลิกแล้วมอบหมายไม่ได้"))
	if not frappe.db.get_value("User", {"name": user, "enabled": 1}):
		frappe.throw(_("ไม่พบผู้ใช้ {0}").format(user))
	if not frappe.has_permission(doc.doctype, "read", doc=doc, user=user):
		frappe.throw(
			_("{0} ไม่มีสิทธิ์เปิด{1}นี้ ให้ขอผู้ดูแลเพิ่มสิทธิ์ก่อน").format(
				frappe.utils.get_fullname(user), TRACKED_LABEL[kind]
			)
		)
	note = (note or "").strip()
	due = due or doc.get("due_date")
	try:
		assign_to._add(
			{
				"doctype": doc.doctype,
				"name": doc.name,
				"assign_to": [user],
				"description": note or _("ให้ดำเนินการ{0} {1}").format(TRACKED_LABEL[kind], doc.name),
				"date": due or nowdate(),
				"notify": 1,
			},
			ignore_permissions=True,
		)
	except frappe.DuplicateToDoError:
		frappe.clear_last_message()
	return get_activity(kind, name)


@frappe.whitelist(methods=["POST"])
def acknowledge(kind, name):
	"""ผู้ถูกมอบหมายติ๊กรับทราบ: ปิดงานของตัวเอง แล้วแจ้งผู้มอบหมาย"""
	doc = tracked_doc(kind, name)
	me = frappe.session.user
	todos = frappe.get_all(
		"ToDo",
		filters={**todo_filters(), "reference_type": doc.doctype, "reference_name": name},
		fields=["name", "assigned_by"],
	)
	if not todos:
		frappe.throw(_("ไม่มีงานที่มอบหมายให้คุณในเอกสารนี้"))
	for row in todos:
		todo = frappe.get_doc("ToDo", row.name)
		todo.status = "Closed"
		todo.save(ignore_permissions=True)
		if row.assigned_by and row.assigned_by != me:
			from frappe.desk.doctype.notification_log.notification_log import enqueue_create_notification

			enqueue_create_notification(
				row.assigned_by,
				{
					"type": "Alert",
					"document_type": doc.doctype,
					"document_name": name,
					"from_user": me,
					"subject": _("{0} รับทราบ{1} {2} แล้ว").format(
						frappe.utils.get_fullname(me), TRACKED_LABEL[kind], name
					),
				},
			)
	return get_activity(kind, name)


@frappe.whitelist(methods=["POST"])
def remove_assignment(kind, name, todo):
	doc = tracked_doc(kind, name)
	row = frappe.db.get_value(
		"ToDo",
		todo,
		["reference_type", "reference_name", "assigned_by", "allocated_to", "status"],
		as_dict=True,
	)
	if not row or (row.reference_type, row.reference_name) != (doc.doctype, name):
		frappe.throw(_("ไม่พบงานที่มอบหมาย"))
	if row.assigned_by != frappe.session.user and not doc.has_permission("write"):
		frappe.throw(_("ยกเลิกได้เฉพาะผู้มอบหมาย"), frappe.PermissionError)
	if row.status == "Open":
		assign_to.set_status(doc.doctype, name, todo=todo, status="Cancelled", ignore_permissions=True)
	return get_activity(kind, name)


@frappe.whitelist(methods=["POST"])
def add_comment(kind, name, text):
	from frappe.utils.html_utils import clean_html

	doc = tracked_doc(kind, name)
	content = clean_html(text or "").strip()
	if not frappe.utils.strip_html(content).strip():
		frappe.throw(_("พิมพ์ความคิดเห็นก่อน"))
	doc.add_comment("Comment", content)
	return get_activity(kind, name)


@frappe.whitelist(methods=["POST"])
def delete_comment(kind, name, comment):
	doc = tracked_doc(kind, name)
	row = frappe.db.get_value(
		"Comment", comment, ["owner", "reference_doctype", "reference_name", "comment_type"], as_dict=True
	)
	if (
		not row
		or (row.reference_doctype, row.reference_name) != (doc.doctype, doc.name)
		or row.comment_type != "Comment"
	):
		frappe.throw(_("ไม่พบความคิดเห็น"))
	if row.owner != frappe.session.user:
		frappe.throw(_("ลบได้เฉพาะความคิดเห็นของตัวเอง"), frappe.PermissionError)
	frappe.delete_doc("Comment", comment, ignore_permissions=True)
	return get_activity(kind, name)
