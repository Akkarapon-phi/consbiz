# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

"""ตัวกรองละเอียดของรายการในแอป ConsERP (ฟิลด์ → เงื่อนไข → ค่า) ใช้ได้กับ DocType ใดก็ได้

เลือกได้เฉพาะฟิลด์ที่ผู้ใช้มีสิทธิ์อ่าน (permlevel) และไม่ถูกซ่อน ทั้งของเอกสารและตารางรายการ
"""

import frappe
from frappe import _
from frappe.model import get_permitted_fields
from frappe.utils import cint, flt, getdate

MAX_CONDITIONS = 20

TEXT = ("=", "!=", "like", "not like", "set", "notset")
NUMBER = ("=", "!=", ">", "<", ">=", "<=")
DATE = ("=", ">", "<", ">=", "<=", "between", "set", "notset")

# fieldtype → (ชนิดช่องค่า, เงื่อนไขที่ใช้ได้)
TYPES = {
	"Data": ("text", TEXT),
	"Small Text": ("text", TEXT),
	"Text": ("text", TEXT),
	"Long Text": ("text", TEXT),
	"Text Editor": ("text", TEXT),
	"Link": ("link", ("=", "!=", "like", "not like", "set", "notset")),
	"Select": ("select", ("=", "!=", "set", "notset")),
	"Check": ("check", ("=",)),
	"Int": ("number", NUMBER),
	"Float": ("number", NUMBER),
	"Currency": ("number", NUMBER),
	"Percent": ("number", NUMBER),
	"Date": ("date", DATE),
}
NEGATIVE = {"!=": "=", "not like": "like", "notset": "set"}
# ฟิลด์ที่ใช้บ่อย แสดงก่อนในรายการ (ตามลำดับนี้)
COMMON = (
	"name",
	"supplier",
	"customer",
	"party_name",
	"project",
	"custom_project",
	"items.item_code",
	"items.item_name",
	"status",
	"transaction_date",
	"posting_date",
	"schedule_date",
	"due_date",
	"grand_total",
	"company",
)


def doctype_fields(doctype, parenttype=None):
	"""[{key, fieldname, label, type, options, ops}] ของ DocType เดียว (ตารางรายการ: key = "items.<fieldname>")"""
	permitted = set(get_permitted_fields(doctype, parenttype=parenttype))
	out = []
	for df in frappe.get_meta(doctype).fields:
		if df.fieldtype not in TYPES or df.hidden or df.is_virtual or df.fieldname not in permitted:
			continue
		kind, ops = TYPES[df.fieldtype]
		options = None
		if kind == "link":
			options = df.options
		elif kind == "select":
			options = [{"value": v, "label": _(v, lang="th")} for v in (df.options or "").split("\n") if v]
		out.append(
			{
				"key": df.fieldname,
				"fieldname": df.fieldname,
				"label": _(df.label or df.fieldname, lang="th"),
				"type": kind,
				"options": options,
				"ops": list(ops),
			}
		)
	return out


def filter_fields(doctype, child_field="items"):
	"""ฟิลด์ที่กรองได้: เลขที่ + ฟิลด์ของเอกสาร + ฟิลด์ของตารางรายการ"""
	fields = [
		{"key": "name", "fieldname": "name", "label": "เลขที่", "type": "text", "options": None, "ops": list(TEXT[:4])}
	]
	fields += doctype_fields(doctype)
	table = frappe.get_meta(doctype).get_field(child_field) if child_field else None
	if table:
		for field in doctype_fields(table.options, parenttype=doctype):
			field["key"] = f"{child_field}.{field['fieldname']}"
			field["label"] = f"รายการ › {field['label']}"
			field["child"] = table.options
			fields.append(field)
	return sorted(fields, key=lambda f: COMMON.index(f["key"]) if f["key"] in COMMON else len(COMMON))


def condition(field, op, value):
	"""[fieldname, operator, value] ของ get_list คืน None เมื่อยังไม่ได้กรอกค่า"""
	name, kind = field["fieldname"], field["type"]
	if op in ("set", "notset"):
		return [name, "is", "set" if op == "set" else "not set"]
	if op == "between":
		if not isinstance(value, list) or len(value) != 2 or not all(value):
			return None
		return [name, op, [getdate(value[0]), getdate(value[1])]]
	if value is None or value == "":
		return None
	if isinstance(value, (list, dict)):
		frappe.throw(_("ค่าตัวกรองไม่ถูกต้อง: {0}").format(field["label"]))
	if kind == "number":
		value = flt(value)
	elif kind == "check":
		value = cint(value)
	elif kind == "date":
		value = getdate(value)
	elif op in ("like", "not like"):
		value = f"%{value}%"
	return [name, op, value]


def build(doctype, conditions, child_field="items"):
	"""[{field, op, value}] จากแอป → รายการตัวกรองของ get_list (ตรวจฟิลด์และเงื่อนไขกับ filter_fields)"""
	conditions = frappe.parse_json(conditions) if isinstance(conditions, str) else conditions
	if not conditions:
		return []
	if len(conditions) > MAX_CONDITIONS:
		frappe.throw(_("ตัวกรองมีได้ไม่เกิน {0} แถว").format(MAX_CONDITIONS))
	fields = {f["key"]: f for f in filter_fields(doctype, child_field)}
	out = []
	for row in conditions:
		field = fields.get(row.get("field"))
		op = row.get("op")
		if not field or op not in field["ops"]:
			frappe.throw(_("กรองด้วยฟิลด์หรือเงื่อนไขนี้ไม่ได้: {0}").format(row.get("field")))
		child = field.get("child")
		# ตารางรายการ: กรองเป็นชื่อเอกสารแม่ (ไม่ join เพราะแถวและยอดรวมจะซ้ำ) เงื่อนไขปฏิเสธ = ไม่มีรายการใดตรง
		negate = bool(child) and op in NEGATIVE
		parsed = condition(field, NEGATIVE[op] if negate else op, row.get("value"))
		if not parsed:
			continue
		if child:
			# get_all ไม่ตรวจสิทธิ์ แต่รายการเอกสารยังผ่าน get_list ที่ตรวจสิทธิ์
			parents = frappe.get_all(
				child,
				filters=[["parenttype", "=", doctype], parsed],
				pluck="parent",
				distinct=True,
				limit_page_length=0,
			)
			if parents:
				out.append(["name", "not in" if negate else "in", parents])
			elif not negate:
				out.append(["name", "in", [""]])
		else:
			out.append(parsed)
	return out
