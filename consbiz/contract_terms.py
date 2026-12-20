# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

"""เนื้อหาสัญญาจ้างแบบ HTML (ตกลง 2026-11-18): แม่แบบแก้ได้ (Employment Contract Template) + แก้เฉพาะคนในสัญญา (Employment Contract.terms)

ตัวแปร {{ key }} (VARIABLES) แทนค่าด้วยโค้ดนี้เท่านั้น ไม่ผ่าน Jinja (ผู้ใช้เขียนเนื้อหาเอง กันโค้ดในแม่แบบ) ค่าถูก escape เสมอ
ค่าว่าง = เส้นจุดให้เขียนด้วยมือ (.ec-blank) ไม่รู้จักตัวแปร = บันทึกไม่ได้ (unknown_variables)
หน้าเอกสาร (หัว + เนื้อหา + ช่องลงชื่อ) = render_contract ชุดเดียวทั้ง Print Format "Employment Contract TH" และตัวอย่างในแอป (preview)
"""

import json
import re
from html import escape

import frappe
from frappe import _
from frappe.utils import cint, flt, fmt_money, getdate

from consbiz.utils import name_with_title, thai_baht_text, thai_date

# key, ป้ายที่ผู้ใช้เห็น, ตัวอย่าง (แสดงในหน้าแก้แม่แบบเมื่อยังไม่เลือกพนักงาน)
VARIABLES = [
	("contract_no", "เลขที่สัญญา", "EC-XX260001"),
	("contract_date", "วันที่ทำสัญญา", "1 มกราคม 2570"),
	("company", "ชื่อนายจ้าง (บริษัท)", "บริษัท ตัวอย่าง จำกัด"),
	("company_address", "ที่อยู่นายจ้าง", "99 ถนนตัวอย่าง กรุงเทพฯ"),
	("employee_name", "ชื่อลูกจ้าง (มีคำนำหน้า)", "นายสมชาย ตัวอย่าง"),
	("id_card", "เลขบัตรประชาชนลูกจ้าง", "1-2345-67890-12-3"),
	("address", "ที่อยู่ลูกจ้าง", "1 หมู่ 1 ต.ตัวอย่าง อ.ตัวอย่าง จ.ตัวอย่าง"),
	("designation", "ตำแหน่ง", "โฟร์แมน"),
	("department", "แผนก/ฝ่าย", "ปฏิบัติการ"),
	("start_date", "วันเริ่มงาน", "1 มกราคม 2570"),
	("prob_days", "จำนวนวันทดลองงาน", "119"),
	("prob_start", "วันเริ่มทดลองงาน", "1 มกราคม 2570"),
	("prob_end", "วันสิ้นสุดทดลองงาน", "29 เมษายน 2570"),
	("base", "ค่าจ้างต่อเดือน (ตัวเลข)", "15,000.00"),
	("base_text", "ค่าจ้างต่อเดือน (ตัวอักษร)", "หนึ่งหมื่นห้าพันบาทถ้วน"),
	("employer_signer", "ผู้ลงนามฝ่ายนายจ้าง", "นายใหญ่ ตัวอย่าง"),
]
KEYS = {key for key, _label, _sample in VARIABLES}
# Quill / contenteditable อาจเปลี่ยนช่องว่างในวงเล็บเป็น &nbsp; (\s ของ Python รวม U+00A0 แล้ว)
VAR_SPACE = r"(?:\s|&nbsp;)*"
VAR_RE = re.compile(r"\{\{" + VAR_SPACE + r"([A-Za-z_][A-Za-z0-9_]*)" + VAR_SPACE + r"\}\}")
HEADING = "สัญญาจ้างพนักงาน"


# ---------------------------------------------------------------- ประเภทสัญญา (ตกลง 2026-12-19: สัญญาจ้างพนักงาน + สัญญาจ้างเหมาช่วง ใช้ชุดเดียวกัน)
# variables = [(key, ป้าย, ตัวอย่าง)] blocks = {key: ป้าย} ตัวแปรตาราง HTML (ระบบสร้าง ไม่ escape) วางเป็นย่อหน้าเดี่ยว
# parties = (ฝ่ายซ้าย, ฝ่ายขวา) ของช่องลงชื่อ signers = key ของชื่อในวงเล็บ every_page = ฝ่ายที่ลงชื่อท้ายกระดาษทุกหน้า
def kinds():
	from consbiz import subcontract_terms

	return {
		"employment": frappe._dict(
			key="employment",
			doctype="Employment Contract",
			template="Employment Contract Template",
			variables=VARIABLES,
			blocks={},
			heading=HEADING,
			context=context_of,
			sample=lambda: {key: sample for key, _label, sample in VARIABLES},
			parties=(_("นายจ้าง"), _("ลูกจ้าง")),
			signers=("employer_signer", "employee_name"),
			every_page="right",
			employer_label=_("ผู้ลงนามฝ่ายนายจ้าง"),
			footer_hint=_("ลูกจ้างทุกหน้า นายจ้าง/พยานเฉพาะหน้าสุดท้าย (ปิด = ทุกคนลงชื่อท้ายเนื้อหา)"),
			sample_doctype="Employee",
			write_roles=_("HR Manager / System Manager"),
		),
		"subcontract": subcontract_terms.KIND,
	}


def kind_of(kind=None, doctype=None):
	all_kinds = kinds()
	if doctype:
		for value in all_kinds.values():
			if doctype in (value.doctype, value.template):
				return value
	if kind and kind not in all_kinds:
		frappe.throw(_("ไม่รู้จักประเภทสัญญา {0}").format(kind))
	return all_kinds[kind or "employment"]


def keys_of(kind=None):
	return {key for key, _label, _sample in kind_of(kind).variables}


def unknown_variables(html, kind=None):
	return sorted({m.group(1) for m in VAR_RE.finditer(html or "")} - keys_of(kind))


# ---------------------------------------------------------------- ส่วนเงื่อนไข (ตกลง 2026-12-20 ตามตัวอย่างสัญญาจริง: ข้อที่สัญญาไม่มี = พิมพ์ "-ไม่มี-")
# ย่อหน้าที่มีแต่ {{ if_xxx }} ... ย่อหน้าที่มีแต่ {{ end_if }} : ค่าตัวแปรต้นทาง (kind.conditions[if_xxx]) ว่าง = แทนทั้งส่วนด้วย NONE_PARAGRAPH
# ซ้อนกันไม่ได้ ตัวคั่นที่เหลือ (ไม่มีคู่/อยู่กลางย่อหน้า) ไม่พิมพ์ ตรวจคู่ตอนบันทึกด้วย condition_errors
END_IF = "end_if"
NONE_PARAGRAPH = '<p class="ql-indent-1"><strong>-ไม่มี-</strong></p>'


def marker_paragraph(key):
	return r"<p[^>]*>" + VAR_SPACE + r"\{\{" + VAR_SPACE + key + VAR_SPACE + r"\}\}" + VAR_SPACE + r"(?:<br\s*/?>)?</p>"


def apply_conditions(html, context, conditions):
	for key, source in (conditions or {}).items():
		pattern = re.compile(marker_paragraph(key) + r"(.*?)" + marker_paragraph(END_IF), re.S)
		html = pattern.sub(lambda m, source=source: m.group(1) if context.get(source) not in (None, "") else NONE_PARAGRAPH, html)
	return html


def condition_errors(html, kind=None):
	"""ตัวคั่นส่วนเงื่อนไขต้องเป็นคู่ เริ่ม → จบ ไม่ซ้อน (คืนข้อความผิดพลาด หรือ None)"""
	conditions = kind_of(kind).get("conditions") or {}
	if not conditions:
		return None
	opened = None
	for m in VAR_RE.finditer(html or ""):
		key = m.group(1)
		if key in conditions:
			if opened:
				return _("ส่วนเงื่อนไข {0} ยังไม่ปิดด้วย {1} ก่อนเริ่ม {2}").format(opened, END_IF, key)
			opened = key
		elif key == END_IF:
			if not opened:
				return _("มี {0} โดยไม่มีตัวเริ่มส่วนเงื่อนไข").format(END_IF)
			opened = None
	return _("ส่วนเงื่อนไข {0} ยังไม่ปิดด้วย {1}").format(opened, END_IF) if opened else None


def render_terms(html, context, kind=None):
	"""แทน {{ key }} ด้วยค่า (escape) ค่าว่าง = เส้นจุด ตัวแปรที่ไม่รู้จัก = แสดงชื่อเดิมแบบเตือน
	ตัวแปรตาราง (blocks) แทนทั้งย่อหน้าที่มีแต่ตัวแปรนั้น (ตารางอยู่ใน <p> ไม่ได้) ส่วนเงื่อนไข = apply_conditions"""
	k = kind_of(kind)
	keys = keys_of(kind)
	markers = set(k.get("conditions") or {}) | ({END_IF} if k.get("conditions") else set())
	html = apply_conditions(html or "", context, k.get("conditions"))
	for key in k.blocks:
		block = f'<div class="ec-block">{context.get(key) or ""}</div>'
		html = re.sub(
			r"<p[^>]*>" + VAR_SPACE + r"\{\{" + VAR_SPACE + key + VAR_SPACE + r"\}\}" + VAR_SPACE + r"(?:<br\s*/?>)?</p>",
			lambda _m, block=block: block,
			html,
		)

	def value(match):
		key = match.group(1)
		if key not in keys:
			return f'<span class="ec-unknown">{escape(match.group(0))}</span>'
		if key in markers:
			return ""
		if key in k.blocks:
			return context.get(key) or ""
		text = context.get(key)
		if text in (None, ""):
			return '<span class="ec-blank"></span>'
		return f'<span class="ec-val">{escape(str(text))}</span>'

	return VAR_RE.sub(value, html)


def validate_template(doc, kind):
	"""ตรวจแม่แบบทุกประเภท: ตัวแปรต้องรู้จัก แม่แบบเริ่มต้นมีได้อันเดียวต่อบริษัท (ว่าง = ทุกบริษัท)"""
	unknown = unknown_variables(doc.terms, kind)
	if unknown:
		frappe.throw(_("ไม่รู้จักตัวแปร: {0}").format(", ".join(unknown)))
	error = condition_errors(doc.terms, kind)
	if error:
		frappe.throw(error)
	if doc.is_default:
		doc.disabled = 0
		for name in frappe.get_all(
			doc.doctype,
			filters={"is_default": 1, "name": ("!=", doc.name), "company": doc.company or ("is", "not set")},
			pluck="name",
		):
			frappe.db.set_value(doc.doctype, name, "is_default", 0)


def strip_abbr(value, company=None):
	"""แผนก "ปฏิบัติการ - ST" → "ปฏิบัติการ" (ตัวย่อบริษัทท้ายชื่อของ ERPNext: ของบริษัทที่ส่งมา หรือบริษัทของแผนกนั้น)"""
	if not value:
		return value
	for owner in (company, frappe.db.get_value("Department", value, "company")):
		abbr = owner and frappe.get_cached_value("Company", owner, "abbr")
		if abbr and value.endswith(f" - {abbr}"):
			return value[: -len(abbr) - 3]
	return value


def id_card(value):
	"""เลขบัตร 13 หลัก → 1-2345-67890-12-3 (รูปแบบอื่นคงเดิม)"""
	digits = re.sub(r"\D", "", value or "")
	if len(digits) != 13:
		return value
	return f"{digits[0]}-{digits[1:5]}-{digits[5:10]}-{digits[10:12]}-{digits[12]}"


def full_company_name(company):
	"""ชื่อเต็มของบริษัท (`Company.custom_company` เช่น "ห้างหุ้นส่วนจำกัด ...") ว่าง = company_name (ชื่อย่อ เช่น "หจก. ...")"""
	c = frappe.db.get_value("Company", company, ["custom_company", "company_name"], as_dict=True) or {}
	return c.get("custom_company") or c.get("company_name") or company


def context_of(doc):
	"""ค่าของตัวแปรจากสัญญา (ช่องของสัญญาก่อน ว่างแล้วใช้ของพนักงาน/บริษัท)"""
	emp = frappe._dict()
	if doc.get("employee"):
		emp = frappe.db.get_value(
			"Employee",
			doc.employee,
			["employee_name", "salutation", "custom_id_card", "permanent_address", "designation", "department", "date_of_joining"],
			as_dict=True,
		) or frappe._dict()
	company = doc.get("company")
	full_name = doc.get("full_name") or emp.employee_name
	salutation = doc.get("salutation") or emp.salutation
	if full_name and salutation and not full_name.startswith(salutation):
		thai = re.search("[฀-๿]", salutation)
		full_name = salutation + ("" if thai else " ") + full_name
	base = flt(doc.get("base"))
	return {
		"contract_no": doc.get("name") if doc.get("name") and not str(doc.name).startswith("new-") else "",
		"contract_date": thai_date(doc.get("date")),
		"company": company and full_company_name(company),
		"company_address": company and frappe.db.get_value("Company", company, "custom_company_address"),
		"employee_name": full_name,
		"id_card": id_card(emp.custom_id_card),
		"address": emp.permanent_address and " ".join(str(emp.permanent_address).split()),
		"designation": doc.get("designation") or emp.designation,
		"department": doc.get("department") or strip_abbr(emp.department, company),
		"start_date": thai_date(emp.date_of_joining or doc.get("prob_start_date")),
		"prob_days": str(cint(doc.get("prob_days"))) if cint(doc.get("prob_days")) else "",
		"prob_start": thai_date(doc.get("prob_start_date")),
		"prob_end": thai_date(doc.get("prob_end_date")),
		"base": fmt_money(base, 2) if base else "",
		"base_text": thai_baht_text(base) if base else "",
		"employer_signer": doc.get("employer_signer"),
	}


def sample_context(kind=None):
	return kind_of(kind).sample()


# ---------------------------------------------------------------- รูปแบบหน้ากระดาษ (layout ของแม่แบบ คัดลอกลงสัญญา, ตกลง 2026-11-18)
# ฟอนต์ฝังในหน้า (data URI) ไม่โหลดจาก URL: Chrome PDF ของ Frappe บนเครื่องนี้ไม่โหลด @font-face จาก URL (ได้ฟอนต์ระบบแทน)
THAI_RANGE = "U+02D7, U+0303, U+0331, U+0E01-0E5B, U+200C-200D, U+25CC"
LATIN_RANGE = (
	"U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, "
	"U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD"
)
FONTS = {
	"Sarabun": {
		"label": "Sarabun (สารบรรณ)",
		"size": 16,
		# สระบน/วรรณยุกต์ของ Sarabun สูงเกินบรรทัดเมื่อระยะบรรทัดน้อยกว่า ~1.45 (ตัดหน้าแล้วเห็นเศษสระท้ายหน้า)
		"line": 1.5,
		"faces": [
			(weight, style, f"sarabun/sarabun-{subset}-{weight}-{style}.woff2", rng)
			for weight in (400, 700)
			for style in ("normal", "italic")
			for subset, rng in (("thai", THAI_RANGE), ("latin", LATIN_RANGE))
		],
	},
	"Noto Sans Thai": {
		"label": "Noto Sans Thai",
		"size": 11,
		"line": 1.75,
		"faces": [
			("100 900", "normal", "noto-sans-thai/NotoSansThai-Variable-thai.woff2", THAI_RANGE),
			("100 900", "normal", "noto-sans-thai/NotoSansThai-Variable-latin.woff2", LATIN_RANGE),
		],
	},
}
INDENTS = {
	"first_line": "ย่อหน้าบรรทัดแรก (บรรทัดถัดไปชิดขอบ)",
	"block": "เยื้องทั้งย่อหน้า",
	"hanging": "เยื้องแขวน (บรรทัดถัดไปตรงกับข้อความหลังเลขข้อ)",
}
# ขอบกระดาษตามระเบียบงานสารบรรณ (บน 2.5 ซม. ซ้าย 3 ซม. ขวา/ล่าง 2 ซม.)
LAYOUT = {
	"font": "Sarabun",
	"font_size": 16,
	"line_height": 1.5,
	"margin_top": 25,
	"margin_bottom": 20,
	"margin_left": 30,
	"margin_right": 20,
	"indent_style": "first_line",
	"indent_cm": 1.25,
	# หัวกระดาษ = ข้อมูลบริษัททุกหน้า / ท้ายกระดาษ = ลูกจ้างลงชื่อทุกหน้า (ตกลง 2026-11-18)
	"letterhead": 1,
	"footer_sign": 1,
	# รายการในหัวกระดาษ (ติ๊กเลือกในแม่แบบ 2026-12-19) ชื่อบริษัทแสดงเสมอ / head_align: left = โลโก้ซ้าย, center = โลโก้บนกลาง
	"head_logo": 1,
	"head_address": 1,
	"head_tax_id": 1,
	"head_phone": 1,
	"head_email": 1,
	"head_align": "left",
	# แก้หัวกระดาษเอง (ตกลง 2026-12-19): โลโก้อื่น (ไฟล์สาธารณะ /files/) ชื่ออื่น และบรรทัดรายละเอียดอื่น (ว่าง = ข้อมูลบริษัท)
	"head_logo_file": "",
	"head_name": "",
	"head_lines": "",
	# จัดข้อความเนื้อหา: left = ชิดซ้าย / justify = เต็มบรรทัด
	"text_align": "left",
}
TEXT_ALIGNS = ("left", "justify")
HEAD_ITEMS = ("head_logo", "head_address", "head_tax_id", "head_phone", "head_email")
HEAD_ALIGNS = ("left", "center")
_font_cache = {}


def layout_of(value):
	"""layout ที่ใช้ได้เสมอ (ค่าว่าง/ผิด = ค่าเริ่มต้น) ตัวเลขถูกจำกัดช่วง"""
	if isinstance(value, str):
		try:
			value = json.loads(value or "{}")
		except ValueError:
			value = {}
	value = value or {}
	out = dict(LAYOUT)
	if value.get("font") in FONTS:
		out["font"] = value["font"]
		out["font_size"], out["line_height"] = FONTS[out["font"]]["size"], FONTS[out["font"]]["line"]
	if value.get("indent_style") in INDENTS:
		out["indent_style"] = value["indent_style"]
	if value.get("head_align") in HEAD_ALIGNS:
		out["head_align"] = value["head_align"]
	if value.get("text_align") in TEXT_ALIGNS:
		out["text_align"] = value["text_align"]
	logo = str(value.get("head_logo_file") or "").strip()
	# โลโก้ที่แก้เองรับเฉพาะไฟล์สาธารณะ (กันอ้าง URL ไฟล์ส่วนตัวของคนอื่นมาฝังในเอกสาร)
	out["head_logo_file"] = logo if logo.startswith("/files/") and "/../" not in logo else ""
	out["head_name"] = " ".join(str(value.get("head_name") or "").split())[:140]
	lines = [" ".join(x.split()) for x in str(value.get("head_lines") or "").splitlines()]
	out["head_lines"] = "\n".join(x for x in lines if x)[:600]
	for key in ("letterhead", "footer_sign", *HEAD_ITEMS):
		if key in value:
			out[key] = 1 if cint(value[key]) else 0
	limits = {"font_size": (8, 24), "line_height": (1, 2.5), "indent_cm": (0, 5)}
	limits |= {f"margin_{side}": (0, 60) for side in ("top", "bottom", "left", "right")}
	for key, (low, high) in limits.items():
		if value.get(key) not in (None, ""):
			out[key] = min(high, max(low, flt(value[key])))
	return out


def font_css(font, inline=True):
	"""@font-face ของฟอนต์ที่เลือก ชื่อ "EC Font" (ไม่ชนกับฟอนต์ของ print_style.html)"""
	out = []
	for weight, style, path, rng in FONTS[font]["faces"]:
		if inline:
			if path not in _font_cache:
				import base64

				with open(frappe.get_app_path("consbiz", "public", "fonts", path), "rb") as f:
					_font_cache[path] = "data:font/woff2;base64," + base64.b64encode(f.read()).decode()
			src = _font_cache[path]
		else:
			src = f"/assets/consbiz/fonts/{path}"
		out.append(
			f'@font-face {{ font-family: "EC Font"; font-weight: {weight}; font-style: {style}; '
			f'src: url("{src}") format("woff2"); unicode-range: {rng}; }}'
		)
	return "\n".join(out)


def indent_css(style, cm):
	"""ข้อย่อย ql-indent-1..3 ตามรูปแบบย่อหน้า (ระดับละ cm)"""
	rules = []
	for level in (1, 2, 3):
		step = round(cm * level, 2)
		if style == "block":
			rule = f"padding-left: {step}cm; text-indent: 0"
		elif style == "hanging":
			rule = f"padding-left: calc({step}cm + 2.2em); text-indent: -2.2em"
		else:
			rule = f"padding-left: 0; text-indent: {step}cm"
		rules.append(f".ec-body .ql-indent-{level} {{ {rule}; }}")
	return "\n".join(rules)


STYLE = """
/* .print-format { margin-* } มีไว้ให้ Frappe อ่านเป็นขอบกระดาษ PDF เท่านั้น: ยกเลิกในหน้าจริง (div.print-format parser ของ Frappe ไม่อ่าน) */
div.print-format { margin: 0 !important; padding: 0 !important; max-width: none !important; width: auto !important; }
/* geometricPrecision: Chrome PDF ใช้ font hinting ปัดความกว้างตัวอักษร (Sarabun 11pt: "Safet y", "Mast er" มีช่องว่างกลางคำ)
   ไม่ hint = ระยะตัวอักษรเท่าตัวอย่างบนจอ ตั้งที่ .ec-doc ให้ทั้งตัวอย่างและ PDF วัด/ตัดบรรทัดแบบเดียวกัน */
.ec-doc { color: #111; font-family: "EC Font", "Noto Sans Thai", InterVariable, system-ui, sans-serif; text-rendering: geometricPrecision; }
.ec-doc h1 { margin: 0 0 0.9em; text-align: center; font-size: 1.35em; font-weight: 700; }
.ec-meta { display: flex; justify-content: space-between; gap: 16px; margin-bottom: 0.9em; }
.ec-meta-stack { text-align: right; }
.ec-meta-stack p { margin: 0; }
.ec-meta-date { margin: 0.9em 0; text-align: center; }
.ec-body p { margin: 0 0 0.2em; }
.ec-body p:empty, .ec-body p:has(> br:only-child) { min-height: 1em; }
/* หัวข้อ (ย่อหน้าที่มีแต่ตัวหนา) ไม่ค้างท้ายหน้า: ขึ้นหน้าใหม่พร้อมข้อความถัดไป */
.ec-body p:has(> strong:only-child) { break-after: avoid; page-break-after: avoid; }
.ec-body .ql-align-center { text-align: center; }
.ec-body .ql-align-right { text-align: right; }
.ec-body .ql-align-justify { text-align: justify; }
.ec-body ol, .ec-body ul { margin: 0 0 0.2em; padding-left: 2.2em; }
.ec-val { font-weight: 600; }
.ec-blank { display: inline-block; min-width: 9em; border-bottom: 1px dotted #555; height: 1.1em; vertical-align: baseline; }
.ec-unknown { color: #c0262d; background: #fde8e8; }
.ec-sign { display: grid; grid-template-columns: 1fr 1fr; gap: 2.4em 2.6em; margin-top: 3em; break-inside: avoid; page-break-inside: avoid; }
.ec-sign-box { text-align: center; }
/* ช่องลงชื่อต้องไม่กว้างเกินพื้นที่พิมพ์: Chrome PDF ย่อทั้งหน้าให้พอดีส่วนที่กว้างที่สุด (ตัวอย่างกับ PDF จะตัดหน้าไม่ตรงกัน) */
.ec-sign-line { display: flex; align-items: baseline; gap: 6px; min-width: 0; }
.ec-sign-line i { flex: 1; min-width: 3em; border-bottom: 1px dotted #555; }
.ec-sign-name { margin-top: 0.4em; overflow-wrap: anywhere; }
.ec-sign-name span { display: inline-block; min-width: 60%; }
/* หัว/ท้ายกระดาษ: paginate.js วางในแผ่นเอง (ขอบบน → หัวกระดาษ → เนื้อหา → ท้ายกระดาษ → ขอบล่าง)
   ลำดับในหน้า: ขอบบน → หัวกระดาษ → เนื้อหา → ท้ายกระดาษ → ขอบล่าง (ตัวอย่างในแอปจัดแบบเดียวกัน) */
/* Frappe คัด <head> ของหน้าเนื้อหาไปหน้าหัว/ท้ายกระดาษ ซึ่งมี @media print .wrapper { padding: 17mm 0 1mm !important }
   (เลียนแบบ wkhtmltopdf) ทำให้วัดหัว/ท้ายกระดาษสูงเกิน 18 มม. และท้ายกระดาษเลื่อนลง = เนื้อหาเว้นว่างก่อนท้ายกระดาษทุกหน้า */
@media print { div.print-format > div.wrapper { padding: 0 !important; } }
.ec-head { display: flex; align-items: center; gap: 4mm; padding-bottom: 2.5mm; margin-bottom: 0; border-bottom: 1.5px solid #333; font-size: 0.68em; line-height: 1.35; }
/* สูงคงที่: วัดความสูงหัวกระดาษได้ถูกแม้รูปยังโหลดไม่เสร็จ (ตัวอย่างในแอป / Frappe วัดก่อนรูปโหลด = เนื้อหาทับหัวกระดาษ) */
.ec-head img { flex: none; height: 16mm; width: auto; max-width: 32mm; object-fit: contain; }
/* ระยะหัวกระดาษถึงเนื้อหา = padding (Frappe วัดความสูงหัวกระดาษไม่นับ margin ของลูก) */
.ec-head-wrap { padding-bottom: 8mm; }
.ec-head b { display: block; font-size: 1.45em; line-height: 1.3; }
.ec-head span { display: block; color: #333; }
.ec-head--center { flex-direction: column; gap: 1.5mm; text-align: center; }
.ec-head--center img { height: 14mm; }
/* ท้ายกระดาษ: เว้นบน 6 มม. กันเนื้อหาชิดช่องเซ็น 3 คอลัมน์ (เลขหน้า | นายจ้าง/พยาน | ลูกจ้าง/พยาน) ลูกจ้างขวาสุดทุกหน้า */
.ec-foot { padding-top: 6mm; font-size: 10pt; line-height: 1.35; }
/* ช่องเซ็นไม่ชิดขอบขวา (padding-right) และห่างกันพอ (gap 12 มม.) ช่องเซ็นหดได้ (minmax 0) ห้ามกว้างเกินพื้นที่พิมพ์:
   Chrome PDF จะย่อทั้งหน้าแล้วตัดหน้าไม่ตรงตัวอย่าง */
.ec-foot-grid { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 56mm) minmax(0, 56mm); gap: 3mm 12mm; padding-right: 8mm; align-items: end; }
.ec-foot-no { color: #8c8c8c; font-size: 0.85em; white-space: nowrap; }

.ec-doc { max-width: 100%; overflow-wrap: break-word; }
/* ตารางที่ระบบสร้าง (ตัวแปร blocks เช่น รายการงานของสัญญาจ้างเหมาช่วง) แถวไม่ขาดข้ามหน้า */
.ec-block { margin: 0.3em 0 0.6em; text-indent: 0; }
.ec-table { width: 100%; border-collapse: collapse; font-size: 0.86em; line-height: 1.35; }
.ec-table th, .ec-table td { border: 1px solid #555; padding: 1.5mm 2mm; text-align: left; vertical-align: top; text-indent: 0; }
.ec-table th { font-weight: 700; background: #f2f2f2; text-align: center; }
.ec-table tr { break-inside: avoid; page-break-inside: avoid; }
.ec-table .ec-num { text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }
.ec-table .ec-c { text-align: center; white-space: nowrap; }
.ec-table tfoot td { font-weight: 700; }
.ec-table .ec-group td { font-weight: 600; background: #fafafa; }
"""


def layout_css(layout, inline=True):
	m = layout
	return (
		font_css(m["font"], inline)
		+ STYLE
		+ f".ec-doc {{ font-size: {m['font_size']}pt; line-height: {m['line_height']}; }}\n"
		+ indent_css(m["indent_style"], m["indent_cm"])
		+ (
			'.ec-body p:not([class*="ql-align"]), .ec-body li:not([class*="ql-align"]) { text-align: justify; }\n'
			if m.get("text_align") == "justify"
			else ""
		)
	)


def signature(role, name):
	shown = escape(name) if name else "&nbsp;"
	return (
		f'<div class="ec-sign-box"><div class="ec-sign-line">ลงชื่อ<i></i>{escape(role)}</div>'
		f'<div class="ec-sign-name">(<span>{shown}</span>)</div></div>'
	)


def meta_html(k, context, blank):
	"""เลขที่/วันที่ใต้ชื่อเอกสาร: ปกติ = เลขที่ซ้าย วันที่ขวา บรรทัดเดียว
	stacked (สัญญาจ้างเหมาช่วง ตามตัวอย่างสัญญาจริง 2026-12-19) = สัญญาเลขที่ + ทำที่ ชิดขวาคนละบรรทัด แล้ววันที่กึ่งกลาง"""
	show = lambda key: escape(context.get(key)) if context.get(key) else blank
	if k.get("meta") == "stacked":
		return (
			f'<div class="ec-meta-stack"><p><b>สัญญาเลขที่</b> {show("contract_no")}</p>'
			f'<p><b>ทำที่</b> {show("signed_at")}</p></div>'
			f'<p class="ec-meta-date"><b>วันที่ {show("contract_date")}</b></p>'
		)
	return f'<div class="ec-meta"><span>สัญญาเลขที่ {show("contract_no")}</span><span>วันที่ {show("contract_date")}</span></div>'


def render_contract(doc, context=None, inline_fonts=True, script=True, kind=None):
	"""หน้าเอกสารสัญญา (HTML ไม่รวม <html>) ใช้ทั้ง Print Format และตัวอย่าง (ตกลง 2026-11-18, สัญญาจ้างเหมาช่วง 2026-12-19)
	ต้นฉบับอยู่ #ec-src แล้วแบ่งเป็นแผ่น A4 ด้วย public/js/shared/components/contract/paginate.js ชุดเดียวกับตัวอย่างในแอป
	(ฝังสคริปต์ในหน้า ทำงานตอน load ก่อน Chrome พิมพ์ = PDF ตรงกับตัวอย่าง) หัว/ท้ายกระดาษจึงกำหนดต่างกันต่อหน้าได้:
	ท้ายกระดาษทุกหน้า = เลขหน้า + ฝ่ายที่ลงชื่อทุกหน้า (ลูกจ้าง / ผู้ว่าจ้าง+ผู้รับจ้าง) / หน้าสุดท้าย = ทั้งสองฝ่าย (+ พยาน แถวที่ 2)
	ขอบกระดาษอยู่ในแผ่นเอง: Frappe พิมพ์ขอบ 0 (.print-format { margin-* : 0 })"""
	k = kind_of(kind, None if kind else doc.get("doctype"))
	if k.get("prepare"):
		doc = k.prepare(doc)
	context = context or k.context(doc)
	layout = layout_of(doc.get("layout"))
	margins = " ".join(str(layout[f"margin_{side}"]) for side in ("top", "right", "bottom", "left"))
	heading = doc.get("heading") or k.heading
	blank = '<span class="ec-blank"></span>'
	left = signature(k.parties[0], context.get(k.signers[0]))
	right = signature(k.parties[1], context.get(k.signers[1]))
	witnesses = [signature(_("พยาน"), ""), signature(_("พยาน"), "")] if cint(doc.get("witnesses")) else []
	page_no = '<span class="ec-foot-no">หน้า <span class="page"></span>/<span class="topage"></span></span>'
	empty = "<span></span>"
	if layout["footer_sign"]:
		# ฝ่ายขวาคอลัมน์ขวาสุดทุกหน้า (ทั้งสองฝ่าย = ซ้ายด้วย) หน้าสุดท้ายฝ่ายซ้ายข้างซ้าย พยานแถวล่าง เลขหน้าซ้ายล่าง
		foot = page_no + (left if k.every_page == "both" else empty) + right
		foot_last = (empty + left + right + page_no + "".join(witnesses)) if witnesses else (page_no + left + right)
		signs = []
	else:
		foot = foot_last = page_no + empty + empty
		signs = [right, left, *witnesses] if k.every_page == "right" else [left, right, *witnesses]
	grid = lambda cells: f'<div class="ec-foot"><div class="ec-foot-grid">{cells}</div></div>'
	head = letterhead(doc.get("company"), layout) if layout["letterhead"] else ""
	body = (
		f"<h1>{escape(heading)}</h1>"
		+ meta_html(k, context, blank)
		+ f'<div class="ec-body">{render_terms(doc.get("terms"), context, k.key)}</div>'
		+ (f'<div class="ec-sign">{"".join(signs)}</div>' if signs else "")
	)
	return (
		"<style>.print-format { margin-top: 0mm; margin-bottom: 0mm; margin-left: 0mm; margin-right: 0mm; padding: 0; }\n"
		f"{layout_css(layout, inline_fonts)}\n{SHEET_CSS}</style>"
		f'<div id="ec-src" data-page="210 297" data-margins="{margins}">'
		+ (f'<div class="ec-src-head"><div class="ec-head-wrap">{head}</div></div>' if head else "")
		+ f'<div class="ec-src-foot">{grid(foot)}</div>'
		+ f'<div class="ec-src-foot-last">{grid(foot_last)}</div>'
		+ f'<div class="ec-main">{body}</div></div>'
		+ '<div id="ec-pages"></div>'
		+ (PAGINATE_SCRIPT() if script else "")
	)


# แผ่นกระดาษของ paginate.js ตอนพิมพ์: 1 แผ่น = 1 หน้า (ขอบหน้า 0) ต้นฉบับซ่อนเมื่อแบ่งหน้าแล้ว (สคริปต์ไม่ทำงาน = พิมพ์ต้นฉบับแทน)
SHEET_CSS = """
@page { size: A4; margin: 0; }
html.ec-paged #ec-src { display: none; }
.ec-sheet { position: relative; box-sizing: border-box; width: 210mm; height: 297mm; overflow: hidden; background: #fff;
	break-after: page; page-break-after: always; break-inside: avoid; }
.ec-sheet:last-child { break-after: auto; page-break-after: auto; }
@media print { body, .print-format-gutter { margin: 0 !important; padding: 0 !important; background: #fff !important; } .action-banner { display: none !important; } }
/* Frappe: @media print .print-format p { margin: 0 1px } = ย่อหน้าแคบลงตอนพิมพ์ ข้อความไหลต่างจากที่แบ่งหน้าไว้ (ตัวอย่างไม่ตรง PDF) */
@media print { .print-format .ec-doc p { margin-left: 0; margin-right: 0; } }
/* Bootstrap ของ Frappe ตั้ง @media print p { orphans: 3; widows: 3 } (จอ = 2) ตัดหน้าต่างจากที่แบ่งไว้: ใช้ค่าเดียวกันทุกสื่อ */
.ec-doc p, .ec-doc li, .ec-doc h1 { orphans: 2; widows: 2; }
"""


# ฟอนต์ @font-face (data URI) โหลดแบบ async: Frappe สั่งพิมพ์ทันทีหลัง load ซึ่งฟอนต์ยังไม่เสร็จ (วัดด้วยฟอนต์สำรอง = ตัดหน้าไม่ตรงตัวอย่าง)
# สร้าง FontFace จาก binary ของ data URI เดียวกัน = ใช้ได้ทันที (synchronous) แล้วค่อยแบ่งหน้า
SYNC_FONTS = """function ec_sync_fonts() {
	if (!window.FontFace || !document.fonts) return;
	for (var i = 0; i < document.styleSheets.length; i++) {
		var rules;
		try { rules = document.styleSheets[i].cssRules; } catch (e) { continue; }
		for (var j = 0; j < rules.length; j++) {
			var r = rules[j];
			if (r.type !== 5 || r.style.getPropertyValue("font-family").replace(/["']/g, "") !== "EC Font") continue;
			var m = /url\\(["']?data:font\\/woff2;base64,([^"')]+)/.exec(r.style.getPropertyValue("src"));
			if (!m) continue;
			var bin = atob(m[1]), buf = new Uint8Array(bin.length);
			for (var k = 0; k < bin.length; k++) buf[k] = bin.charCodeAt(k);
			var face = new FontFace("EC Font", buf.buffer, {
				weight: r.style.getPropertyValue("font-weight") || "400",
				style: r.style.getPropertyValue("font-style") || "normal",
				unicodeRange: r.style.getPropertyValue("unicode-range") || "U+0-10FFFF"
			});
			document.fonts.add(face);
		}
	}
}"""


def PAGINATE_SCRIPT():
	"""paginate.js ฝังในหน้า (ไฟล์เดียวกับที่ ContractPreview.vue import) เรียกตอน load และเมื่อฟอนต์โหลดเสร็จ"""
	if "paginate" not in _font_cache:
		path = frappe.get_app_path("consbiz", "public", "js", "shared", "components", "contract", "paginate.js")
		with open(path, encoding="utf-8") as f:
			_font_cache["paginate"] = f.read().replace("export function", "function")
	return (
		"<script>" + _font_cache["paginate"] + "\n" + SYNC_FONTS + "\n(function () {"
		"var run = function () { try { if (ec_paginate(document)) document.documentElement.classList.add('ec-paged'); } catch (e) {} };"
		"ec_sync_fonts(); run(); window.addEventListener('load', run);"
		"})();</script>"
	)


def format_tax_id(value):
	return id_card(value) if value else value


def letterhead(company, layout=None):
	"""หัวกระดาษ: โลโก้ + ชื่อบริษัท ที่อยู่ เลขประจำตัวผู้เสียภาษี โทร อีเมล (ข้อมูลจาก Company)
	แสดงรายการไหนบ้าง/จัดโลโก้ซ้ายหรือกลาง ตาม layout ของแม่แบบ (HEAD_ITEMS, head_align)"""
	if not company:
		return ""
	layout = layout_of(layout)
	show = lambda key: layout[key]
	from consbiz.utils import image_data_uri

	c = frappe.db.get_value(
		"Company", company, ["company_name", "custom_company", "company_logo", "custom_company_address", "tax_id", "phone_no", "email"], as_dict=True
	) or frappe._dict()
	logo_file = layout["head_logo_file"]
	if logo_file and frappe.db.get_value("File", {"file_url": logo_file}, "is_private") != 0:
		logo_file = ""
	logo = image_data_uri(logo_file or c.company_logo) if (logo_file or c.company_logo) and show("head_logo") else ""
	name = layout["head_name"] or c.custom_company or c.company_name or company
	if layout["head_lines"]:
		# บรรทัดที่พิมพ์เอง แทนที่อยู่/เลขผู้เสียภาษี/โทร/อีเมลจากข้อมูลบริษัท
		lines = layout["head_lines"].split("\n")
		return (
			f'<div class="ec-head ec-head--{layout["head_align"]}">'
			+ (f'<img src="{logo}" alt="">' if logo else "")
			+ f"<div><b>{escape(name)}</b>"
			+ "".join(f"<span>{escape(x)}</span>" for x in lines)
			+ "</div></div>"
		)
	contact = "  ".join(
		x for x in (
			show("head_tax_id") and c.tax_id and f"เลขประจำตัวผู้เสียภาษี {format_tax_id(c.tax_id)}",
			show("head_phone") and c.phone_no and f"โทร {c.phone_no}",
			show("head_email") and c.email and f"อีเมล {c.email}",
		) if x
	)
	address = " ".join(str(c.custom_company_address or "").split()) if show("head_address") else ""
	return (
		f'<div class="ec-head ec-head--{layout["head_align"]}">'
		+ (f'<img src="{logo}" alt="">' if logo else "")
		+ f"<div><b>{escape(name)}</b>"
		+ (f"<span>{escape(address)}</span>" if address else "")
		+ (f"<span>{escape(contact)}</span>" if contact else "")
		+ "</div></div>"
	)


def page_html(body, layout=None):
	"""ตัวอย่างในแอป (iframe ไม่มีสคริปต์): ContractPreview.vue เรียก paginate.js เอง แผ่นมีเงา/ระยะห่างแบบหน้าจอ"""
	return (
		'<!doctype html><html lang="th" class="ec-paged"><head><meta charset="utf-8">'
		'<meta name="viewport" content="width=device-width, initial-scale=1">'
		"<style>"
		"html { background: #e9ebef; color-scheme: light; }"
		"body { margin: 0; padding: 16px 0 24px; }"
		".ec-sheet { margin: 0 auto 16px; box-shadow: 0 2px 10px rgba(0,0,0,.15); }"
		".ec-sheet-guide { border: 1px dashed rgba(59,130,246,.35); }"
		f"</style></head><body>{body}</body></html>"
	)


# ---------------------------------------------------------------- API (หน้าแอป)


def require(ptype="read", doctype="Employment Contract Template"):
	if not frappe.has_permission(doctype, ptype):
		frappe.throw(_("ไม่มีสิทธิ์"), frappe.PermissionError)


TEMPLATE_FIELDS = ["name", "title", "company", "is_default", "disabled", "heading", "employer_signer", "witnesses", "description", "terms", "layout", "modified"]


@frappe.whitelist()
def get_templates(company=None, with_terms=0, kind=None):
	"""แม่แบบที่ใช้ได้ (ของบริษัทนั้น + ของทุกบริษัท) + ตัวแปร + สิทธิ์แก้ kind = employment (ค่าเริ่มต้น) / subcontract"""
	k = kind_of(kind)
	require("read", k.template)
	fields = TEMPLATE_FIELDS if cint(with_terms) else [f for f in TEMPLATE_FIELDS if f != "terms"]
	rows = frappe.get_all(k.template, fields=fields, order_by="is_default desc, title asc")
	if company:
		rows = [r for r in rows if not r.company or r.company == company]
	return {
		"templates": rows,
		"variables": [{"key": key, "label": label, "sample": s, "block": key in k.blocks} for key, label, s in k.variables],
		"fonts": [{"value": key, "label": f["label"], "size": f["size"], "line": f["line"]} for key, f in FONTS.items()],
		"indents": [{"value": key, "label": label} for key, label in INDENTS.items()],
		"layout_default": LAYOUT,
		"can_write": bool(frappe.has_permission(k.template, "write")),
		"heading": k.heading,
		"employer_label": k.employer_label,
		"footer_hint": k.footer_hint,
		"sample_doctype": k.sample_doctype,
		"write_roles": k.write_roles,
	}


def default_template(company, kind=None):
	template = kind_of(kind).template
	for filters in ({"company": company}, {"company": ("is", "not set")}):
		name = frappe.db.get_value(template, {**filters, "is_default": 1, "disabled": 0}, "name")
		if name:
			return name
	return frappe.db.get_value(template, {"disabled": 0}, "name", order_by="modified desc")


def apply_template(doc, name, kind=None):
	"""คัดลอกเนื้อหา/ชื่อเอกสาร/ผู้ลงนาม/พยาน/หน้ากระดาษของแม่แบบลงสัญญา (สัญญาไม่เปลี่ยนตามแม่แบบภายหลัง)"""
	t = frappe.db.get_value(
		kind_of(kind).template, name, ["heading", "employer_signer", "witnesses", "terms", "layout"], as_dict=True
	)
	if not t:
		return
	doc.contract_template = name
	for field in ("heading", "employer_signer", "witnesses", "terms", "layout"):
		doc.set(field, t[field])


@frappe.whitelist()
def get_template(name, kind=None):
	k = kind_of(kind)
	require("read", k.template)
	return frappe.get_doc(k.template, name).as_dict()


@frappe.whitelist(methods=["POST"])
def save_template(data, kind=None):
	k = kind_of(kind)
	data = frappe._dict(json.loads(data) if isinstance(data, str) else data)
	require("write", k.template)
	if data.name and frappe.db.exists(k.template, data.name):
		doc = frappe.get_doc(k.template, data.name)
		if data.modified and str(doc.modified) != str(data.modified):
			frappe.throw(_("มีผู้อื่นแก้แม่แบบนี้ไปแล้ว กรุณาโหลดใหม่"))
	else:
		doc = frappe.new_doc(k.template)
		# ไม่เลือกบริษัท = ทุกบริษัท (กัน Frappe เติมบริษัทตั้งต้นของผู้ใช้)
		doc.company = None
	if "layout" in data:
		data.layout = json.dumps(layout_of(data.layout))
	for field in ("title", "company", "is_default", "disabled", "heading", "employer_signer", "witnesses", "description", "terms", "layout"):
		if field in data:
			doc.set(field, data[field] or (None if field == "company" else data[field]))
	doc.save()
	if data.title and doc.name != data.title and not doc.is_new():
		frappe.rename_doc(k.template, doc.name, data.title)
		doc = frappe.get_doc(k.template, data.title)
	return {field: doc.get(field) for field in TEMPLATE_FIELDS} | {"modified": str(doc.modified)}


@frappe.whitelist(methods=["POST"])
def delete_template(name, kind=None):
	k = kind_of(kind)
	require("delete", k.template)
	if frappe.db.exists(k.doctype, {"contract_template": name}):
		frappe.throw(_("แม่แบบนี้มีสัญญาใช้อยู่ ปิดใช้งานแทนการลบ"))
	frappe.delete_doc(k.template, name)


# ช่องของสัญญาที่ตัวอย่างใช้ (ข้อมูลยังไม่บันทึกจากหน้าแอป)
PREVIEW_FIELDS = (
	"name", "company", "heading", "employer_signer", "witnesses", "terms", "layout",
	# สัญญาจ้างพนักงาน
	"employee", "salutation", "full_name", "date", "base", "prob_start_date", "prob_days", "prob_end_date", "designation", "department",
)


def preview_context(data, employee=None):
	"""(kind, doc, context) ของตัวอย่าง: data.sample = หน้าแม่แบบ (ค่าตัวอย่าง หรือของเอกสารจริงที่เลือกมาดู)"""
	data = frappe._dict(json.loads(data) if isinstance(data, str) else data)
	k = kind_of(data.get("kind"))
	if not (frappe.has_permission(k.doctype, "read") or frappe.has_permission(k.template, "read")):
		frappe.throw(_("ไม่มีสิทธิ์"), frappe.PermissionError)
	if k.key != "employment":
		return k, *k.preview(data)
	doc = frappe._dict({key: data.get(key) for key in PREVIEW_FIELDS})
	doc.employee = doc.employee or employee
	if doc.employee:
		frappe.has_permission("Employee", "read", doc.employee, throw=True)
		context = context_of(doc)
		if data.get("sample"):
			# หน้าแม่แบบ + เลือกพนักงาน: ช่องของสัญญาที่ยังไม่มีใช้ค่าตัวอย่าง
			sample = sample_context()
			context = {key: v if v not in (None, "") else sample[key] for key, v in context.items()}
	elif data.get("sample"):
		context = sample_context()
		if doc.employer_signer:
			context["employer_signer"] = doc.employer_signer
	else:
		context = context_of(doc)
	return k, doc, context


@frappe.whitelist(methods=["POST"])
def preview(data, employee=None):
	"""ตัวอย่างหน้าเอกสาร (real-time ในแอป) จากข้อมูลที่ยังไม่บันทึก
	data = ช่องของสัญญา (หน้าสัญญา) หรือของแม่แบบ (หน้าแก้แม่แบบ, sample) + kind"""
	k, doc, context = preview_context(data, employee)
	if not doc.get("company") and frappe._dict(json.loads(data) if isinstance(data, str) else data).get("sample"):
		# แม่แบบ "ทุกบริษัท" + ค่าตัวอย่าง: ใช้บริษัทเริ่มต้นของผู้ใช้ให้เห็นหัวกระดาษ (ตัวอย่างเท่านั้น)
		doc.company = frappe.defaults.get_user_default("Company") or frappe.db.get_value("Company", {}, "name")
	return page_html(render_contract(doc, context, inline_fonts=False, script=False, kind=k.key), doc.layout)


@frappe.whitelist(methods=["POST"])
def preview_values(data):
	"""ค่าจริงของตัวแปร (ปุ่ม "แสดงค่าจริง" ในช่องแก้เนื้อหา) ตัวแปรตาราง = HTML ของตาราง"""
	_k, _doc, context = preview_context(data)
	return {key: ("" if value is None else str(value)) for key, value in context.items()}
