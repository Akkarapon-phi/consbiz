# ลงเวลาคนงานรายวันของธุรการ (ConsERP > ธุรการ > ลงเวลาคนงาน, office_app/views/labour/Labour.vue)
# 1 หน้า = 1 รอบ (Labour Timesheet ของโครงการ, period_of) ช่อง = ชั่วโมงทำงานจริงของคนงานในวันนั้น
# บันทึกเฉพาะช่องที่แก้ (save_sheet) ไม่มีใบของรอบ = สร้างใหม่ ล็อกแถว Project ก่อนหา/สร้างใบ
# กันสร้างซ้ำและเขียนทับกันเมื่อหลายคนลงพร้อมกัน

import json

import frappe
from frappe import _
from frappe.query_builder.functions import Count
from frappe.utils import flt, getdate, nowdate

from consbiz import row_social
from consbiz.consbiz.doctype.labour_timesheet.labour_timesheet import MAX_HOURS, period_of
from consbiz.utils import parse_json_arg

WORKER_FIELDS = ["name", "worker_name", "nickname", "position", "team", "payee_type", "supplier", "daily_rate", "sso_registered"]
NO_TEAM = "ไม่ระบุทีม"


def team_of(worker, suppliers):
	"""ทีมในหน้าลงเวลา: ช่องทีม > ชื่อ ผรม. (คนงานของ ผรม.) > ไม่ระบุทีม"""
	if worker.team:
		return worker.team.strip()
	if worker.payee_type == "Subcontractor" and worker.supplier:
		return suppliers.get(worker.supplier) or worker.supplier
	return NO_TEAM
PAY_FIELDS = (
	"days_worked",
	"holiday_days",
	"ot_hours",
	"wage",
	"ot_amount",
	"gross",
	"advance",
	"sso",
	"employer_sso",
	"other_deduction",
	"net",
)


def can_edit_sheet():
	return bool(frappe.has_permission("Labour Timesheet", "create"))


def timesheet_of(project, day, for_update=False):
	"""ใบลงเวลา (ไม่ยกเลิก) ของโครงการที่ครอบวัน day"""
	names = frappe.get_all(
		"Labour Timesheet",
		filters={
			"project": project,
			"docstatus": ("<", 2),
			"from_date": ("<=", day),
			"to_date": (">=", day),
		},
		pluck="name",
		limit=1,
	)
	if not names:
		return None
	if for_update:
		frappe.db.get_value("Labour Timesheet", names[0], "name", for_update=True)
	return frappe.get_doc("Labour Timesheet", names[0])


def parse(value):
	return parse_json_arg(value, list)


@frappe.whitelist()
def get_sheet(project, date=None):
	"""รอบที่ครอบวัน date (ว่าง = วันนี้) พร้อมชั่วโมงของทุกคน"""
	from consbiz import site_docs

	frappe.has_permission("Project", "read", project, throw=True)
	frappe.has_permission("Labour Timesheet", "read", throw=True)
	day = getdate(date or nowdate())
	sheet = timesheet_of(project, day)
	start, end = (getdate(sheet.from_date), getdate(sheet.to_date)) if sheet else period_of(day, project=project)

	hours = {}
	for row in sheet.days if sheet else []:
		hours.setdefault(row.worker, {})[str(row.date)] = flt(row.hours)
	workers = frappe.get_all(
		"Daily Worker",
		filters={"project": project, "status": "Active"},
		fields=WORKER_FIELDS,
		order_by="worker_name asc",
	)
	# คนงานที่มีชั่วโมงในรอบนี้แต่ย้ายโครงการ/เลิกจ้างทีหลัง ยังต้องเห็นแถว
	listed = {w.name for w in workers}
	missing = [name for name in hours if name not in listed]
	if missing:
		workers += frappe.get_all(
			"Daily Worker", filters={"name": ("in", missing)}, fields=WORKER_FIELDS, order_by="worker_name asc"
		)
	suppliers = dict(
		frappe.get_all(
			"Supplier",
			filters={"name": ("in", list({w.supplier for w in workers if w.supplier}))},
			fields=["name", "supplier_name"],
			as_list=True,
		)
	)
	pay = {
		row.worker: {
			**{f: flt(row.get(f)) for f in PAY_FIELDS},
			"deduction_remark": row.deduction_remark,
			"purchase_invoice": row.purchase_invoice,
		}
		for row in (sheet.pay if sheet else [])
	}

	today = getdate(nowdate())
	rows = [
		{
			"worker": w.name,
			"worker_name": w.worker_name,
			"nickname": w.nickname,
			"position": w.position,
			"team": team_of(w, suppliers),
			"payee": suppliers.get(w.supplier) if w.payee_type == "Subcontractor" else None,
			"daily_rate": flt(w.daily_rate),
			"sso_registered": w.sso_registered,
			"hours": hours.get(w.name, {}),
			"pay": pay.get(w.name),
		}
		for w in workers
	]
	# เรียงตามทีม (ไม่ระบุทีมไว้ท้าย) แล้วตามชื่อ
	rows.sort(key=lambda r: (r["team"] == NO_TEAM, r["team"], r["worker_name"] or ""))
	return {
		"project": project,
		"from_date": str(start),
		"to_date": str(end),
		"today": str(today),
		"timesheet": sheet.name if sheet else None,
		"docstatus": sheet.docstatus if sheet else 0,
		"holidays": [str(row.date) for row in sheet.holidays] if sheet else [],
		"workers": rows,
		"totals": {
			field: flt(sheet.get(f"total_{field}")) if sheet else 0
			for field in ("gross", "advance", "sso", "other_deduction", "net", "employer_sso")
		},
		"journal_entry": sheet.journal_entry if sheet else None,
		"can_print": bool(sheet and frappe.has_permission("Labour Timesheet", "print", sheet)),
		# แบบ HTML (paginate.js) = หน้าตัวอย่างพิมพ์จาก iframe ทันที ไม่ต้องรอสร้าง PDF
		"print_html": site_docs.print_html_of("Labour Timesheet"),
		"can_edit": can_edit_sheet() and (not sheet or sheet.docstatus == 0) and start <= today,
		"can_submit": bool(sheet and sheet.docstatus == 0 and sheet.days and frappe.has_permission("Labour Timesheet", "submit", sheet)),
		"can_add_worker": bool(frappe.has_permission("Daily Worker", "create")),
		"max_hours": MAX_HOURS,
	}


@frappe.whitelist(methods=["POST"])
def save_sheet(project, date, cells=None, holidays=None):
	"""cells = [{worker, date, hours (ว่าง/0 = ลบ)}] เฉพาะช่องที่แก้, holidays = วันหยุดทั้งรอบ (ไม่ส่ง = คงเดิม)
	date = วันใดก็ได้ในรอบ"""
	frappe.has_permission("Project", "read", project, throw=True)
	if not can_edit_sheet():
		frappe.throw(_("ไม่มีสิทธิ์ลงเวลาคนงาน"), frappe.PermissionError)
	cells = parse(cells)
	today = getdate(nowdate())

	# ล็อกโครงการ: คนที่ 2 รอจนคนแรกสร้าง/บันทึกใบเสร็จ แล้วจะเห็นใบเดียวกัน
	frappe.db.get_value("Project", project, "name", for_update=True)
	sheet = timesheet_of(project, getdate(date), for_update=True)
	if sheet and sheet.docstatus == 1:
		frappe.throw(_("ใบลงเวลา {0} อนุมัติแล้ว แก้ไขไม่ได้").format(sheet.name))
	if not sheet:
		start, end = period_of(date, project=project)
		sheet = frappe.new_doc("Labour Timesheet")
		sheet.update(
			{
				"project": project,
				"company": frappe.db.get_value("Project", project, "company"),
				"from_date": start,
				"to_date": end,
			}
		)
	start, end = getdate(sheet.from_date), getdate(sheet.to_date)

	changes = {}
	for cell in cells:
		day = getdate(cell.get("date"))
		if not cell.get("worker") or not start <= day <= end:
			frappe.throw(_("วันที่ {0} อยู่นอกรอบ {1} - {2}").format(cell.get("date"), start, end))
		value = flt(cell.get("hours"), 2)
		if value and day > today:
			frappe.throw(_("ลงเวลาล่วงหน้าไม่ได้ ({0})").format(day))
		changes[(cell["worker"], day)] = value

	kept = [row for row in sheet.days if (row.worker, getdate(row.date)) not in changes]
	sheet.days = []
	for row in kept:
		sheet.append("days", row)
	for (worker, day), value in sorted(changes.items(), key=lambda item: item[0][1]):
		if value:
			sheet.append("days", {"worker": worker, "date": day, "hours": value})

	if holidays is not None:
		sheet.holidays = []
		for day in sorted({getdate(d) for d in parse(holidays)}):
			sheet.append("holidays", {"date": day})

	if sheet.is_new() and not sheet.days and not sheet.holidays:
		return get_sheet(project, str(start))
	sheet.save()
	return get_sheet(project, str(start))


@frappe.whitelist(methods=["POST"])
def set_period(project, date, from_date, to_date):
	"""ปรับช่วงของรอบที่ครอบวัน date ก่อนอนุมัติ (เช่น จ่ายเร็วก่อนวันหยุดยาว) ยังไม่มีใบ = สร้างใบเปล่าช่วงนี้
	ห้ามทับใบอื่น และห้ามตัดวันที่ลงเวลา/วันหยุดไว้แล้วออกนอกช่วง รอบถัดไปเริ่มต่อจากวันจบใหม่เอง (period_of)"""
	frappe.has_permission("Project", "read", project, throw=True)
	if not can_edit_sheet():
		frappe.throw(_("ไม่มีสิทธิ์ลงเวลาคนงาน"), frappe.PermissionError)
	start, end = getdate(from_date), getdate(to_date)
	if end < start:
		frappe.throw(_("วันที่สิ้นสุดต้องไม่ก่อนวันที่เริ่ม"))
	if (end - start).days > 61:
		frappe.throw(_("รอบหนึ่งยาวได้ไม่เกิน 62 วัน"))
	if start > getdate(nowdate()):
		frappe.throw(_("วันเริ่มรอบต้องไม่เกินวันนี้"))

	frappe.db.get_value("Project", project, "name", for_update=True)
	sheet = timesheet_of(project, getdate(date), for_update=True)
	if sheet and sheet.docstatus == 1:
		frappe.throw(_("ใบลงเวลา {0} อนุมัติแล้ว แก้ช่วงไม่ได้").format(sheet.name))
	if not sheet:
		sheet = frappe.new_doc("Labour Timesheet")
		sheet.update({"project": project, "company": frappe.db.get_value("Project", project, "company")})
	outside = sorted(
		{str(row.date) for row in list(sheet.days) + list(sheet.holidays) if not start <= getdate(row.date) <= end}
	)
	if outside:
		frappe.throw(
			_("มีการลงเวลาหรือวันหยุดในวันที่ {0} ซึ่งอยู่นอกช่วงใหม่ ลบออกก่อนแล้วจึงปรับช่วง").format(", ".join(outside))
		)
	sheet.from_date, sheet.to_date = start, end
	sheet.save()
	return get_sheet(project, str(start))


@frappe.whitelist(methods=["POST"])
def submit_sheet(name):
	"""อนุมัติค่าแรงของรอบ (Submit) หลังจากนี้แก้ไม่ได้"""
	sheet = frappe.get_doc("Labour Timesheet", name)
	sheet.check_permission("submit")
	sheet.submit()
	return get_sheet(sheet.project, str(sheet.from_date))


@frappe.whitelist(methods=["POST"])
def add_worker(project, worker_name, daily_rate, position=None, payee_type="Company", supplier=None, team=None):
	"""เพิ่มคนงานใหม่จากหน้าลงเวลา (ข้อมูลอื่นเติมทีหลังในทะเบียนคนงาน)"""
	frappe.has_permission("Project", "read", project, throw=True)
	frappe.has_permission("Daily Worker", "create", throw=True)
	doc = frappe.get_doc(
		{
			"doctype": "Daily Worker",
			"worker_name": (worker_name or "").strip(),
			"company": frappe.db.get_value("Project", project, "company"),
			"project": project,
			"position": (position or "").strip() or None,
			"team": (team or "").strip() or None,
			"payee_type": payee_type if payee_type in ("Company", "Subcontractor") else "Company",
			"supplier": supplier or None,
			# ค่าแรงแรกเริ่มต้นรอบปัจจุบัน ลงเวลาย้อนหลังในรอบนี้ได้ตามอัตรานี้
			"rates": [{"from_date": period_of(nowdate(), project=project)[0], "daily_rate": flt(daily_rate)}],
		}
	)
	doc.insert()
	suppliers = {doc.supplier: frappe.db.get_value("Supplier", doc.supplier, "supplier_name")} if doc.supplier else {}
	return {
		"name": doc.name,
		"worker_name": doc.worker_name,
		"team": team_of(doc, suppliers),
		"payee": suppliers.get(doc.supplier),
	}


@frappe.whitelist()
def get_workers(project=None, status="Active"):
	"""ทะเบียนคนงาน (หน้า workers) project ว่าง = ทุกโครงการที่อ่านได้"""
	frappe.has_permission("Daily Worker", "read", throw=True)
	filters = {}
	if project:
		filters["project"] = project
	if status in ("Active", "Inactive"):
		filters["status"] = status
	rows = row_social.get_list(
		"Daily Worker",
		filters=filters,
		fields=[
			"name",
			"worker_name",
			"position",
			"team",
			"project",
			"payee_type",
			"supplier",
			"daily_rate",
			"ot_flat",
			"ot_hourly_rate",
			"sso_registered",
			"nationality",
			"phone",
			"status",
			"modified",
		],
		order_by="worker_name asc",
		limit_page_length=0,
	)
	suppliers = dict(
		frappe.get_all(
			"Supplier",
			filters={"name": ("in", list({r.supplier for r in rows if r.supplier}))},
			fields=["name", "supplier_name"],
			as_list=True,
		)
	)
	for row in rows:
		row.payee = suppliers.get(row.supplier) if row.payee_type == "Subcontractor" else None
	return {"rows": rows, "can_create": bool(frappe.has_permission("Daily Worker", "create"))}


@frappe.whitelist(methods=["POST"])
def set_deduction(name, worker, amount=0, remark=None):
	"""หักอื่นๆ ของคนงานในใบร่าง (ค่าอื่นคำนวณใหม่ทั้งใบ)"""
	sheet = frappe.get_doc("Labour Timesheet", name)
	sheet.check_permission("write")
	if sheet.docstatus != 0:
		frappe.throw(_("ใบลงเวลา {0} อนุมัติแล้ว แก้ไขไม่ได้").format(name))
	row = next((r for r in sheet.pay if r.worker == worker), None)
	if not row:
		frappe.throw(_("คนงานนี้ไม่มีค่าแรงในรอบนี้"))
	amount = flt(amount, 2)
	if amount < 0:
		frappe.throw(_("ยอดหักต้องไม่ติดลบ"))
	row.other_deduction = amount
	row.deduction_remark = (remark or "").strip()[:140] or None
	sheet.save()
	return get_sheet(sheet.project, str(sheet.from_date))


STATUS = {0: (_("รออนุมัติ"), "amber"), 1: (_("อนุมัติแล้ว"), "green"), 2: (_("ยกเลิก"), "rose")}
IN_PROGRESS = (_("กำลังลง"), "blue")


@frappe.whitelist()
def get_list(kind=None, company=None, project=None):
	"""รอบทั้งหมด (KindList หน้า labour-periods) ว่างโครงการ = ทุกโครงการ ให้ผู้อนุมัติเห็นรอบค้างของทุกโครงการ"""
	frappe.has_permission("Labour Timesheet", "read", throw=True)
	filters = {}
	if company:
		filters["company"] = company
	if project:
		filters["project"] = project
	# row_social: จำนวนความคิดเห็น/ถูกใจ (DataTable แสดงข้างแก้ไขล่าสุด)
	rows = row_social.get_list(
		"Labour Timesheet",
		filters=filters,
		fields=["name", "project", "company", "from_date", "to_date", "docstatus", "total_gross", "total_sso", "total_net", "modified"],
		order_by="from_date desc, creation desc",
		limit_page_length=500,
	)
	counts = {}
	if rows:
		pay = frappe.qb.DocType("Labour Timesheet Pay")
		counts = dict(
			frappe.qb.from_(pay)
			.select(pay.parent, Count("*"))
			.where((pay.parenttype == "Labour Timesheet") & pay.parent.isin([r.name for r in rows]))
			.groupby(pay.parent)
			.run()
		)
	projects = {
		p.name: p
		for p in frappe.get_all(
			"Project",
			filters={"name": ("in", list({r.project for r in rows}))},
			fields=["name", "project_name", "custom_abbr"],
		)
	} if rows else {}
	today = getdate(nowdate())
	for row in rows:
		project_row = projects.get(row.project)
		row.project_name = project_row.project_name if project_row else row.project
		row.custom_abbr = project_row.custom_abbr if project_row else None
		row.worker_count = counts.get(row.name, 0)
		# ร่างของรอบที่ยังไม่จบ = ยังลงเวลาอยู่ จบรอบแล้วจึงรออนุมัติ
		row.status_label, row.status_tone = (
			IN_PROGRESS if row.docstatus == 0 and getdate(row.to_date) >= today else STATUS[row.docstatus]
		)
	return rows


@frappe.whitelist()
def get_print_url(name, doctype="Labour Timesheet"):
	"""PDF ของแบบที่ตั้งเองซึ่งไม่ใช่ HTML (ใบลงเวลา / ใบเบิกล่วงหน้า)"""
	from consbiz.site_app import pdf_url

	if doctype not in ("Labour Timesheet", "Labour Advance"):
		frappe.throw(_("พิมพ์เอกสารนี้จากหน้านี้ไม่ได้"))
	frappe.has_permission(doctype, "print", name, throw=True)
	return pdf_url(doctype, name)


# ---------------------------------------------------------------- เบิกล่วงหน้า
# ขั้นตอน (2026-12-19 แบบของ Codex): ผู้ดูแลไซต์ส่งคำขอแทนคนงาน (Pending) → หัวหน้าโครงการ (Projects Manager ในขอบเขต) อนุมัติ/ไม่อนุมัติ
# → บัญชี (Accounts Manager, ไม่ใช่ผู้ขอ/ผู้อนุมัติ) จ่าย = Submit + Journal Entry → ใบลงเวลาหักคืน (เก่าก่อน)
# วงเงิน (advance_limit) เป็นเกณฑ์เตือน: เกินส่งได้ อนุมัติเกินต้องมีเหตุผล (ปรับ 2026-12-19 ตามที่ผู้ใช้ขอ) ใบพิมพ์ = Print Format "Labour Advance"

APPROVER_ROLE = "Projects Manager"
ADVANCE_FIELDS = [
	"name",
	"worker",
	"worker_name",
	"project",
	"company",
	"date",
	"amount",
	"needed_date",
	"reason",
	"attachment",
	"remark",
	"approval_status",
	"requested_by",
	"requested_on",
	"approver",
	"reviewed_by",
	"reviewed_on",
	"review_entered_by",
	"review_mode",
	"review_note",
	"paid_by",
	"paid_on",
	"paid_from_account",
	"journal_entry",
	"deducted_amount",
	"outstanding_amount",
	"status",
	"docstatus",
	"modified",
]
# ป้ายสถานะ (อ่านตามลำดับ: ยกเลิก → จ่ายแล้ว → ขั้นอนุมัติ → ร่างเดิม)
PAID_STATES = {
	"Unpaid": ("paid", _("จ่ายแล้ว รอหักคืน"), "blue"),
	"Partly Deducted": ("paid", _("หักคืนบางส่วน"), "blue"),
	"Deducted": ("closed", _("หักคืนครบ"), "green"),
}
FLOW_STATES = {
	"Pending": ("pending", _("รออนุมัติ"), "amber"),
	"Approved": ("approved", _("รอจ่าย"), "blue"),
	"Rejected": ("closed", _("ไม่อนุมัติ"), "rose"),
	"Withdrawn": ("closed", _("ถอนคำขอ"), "gray"),
}


def advance_state(row):
	"""(แท็บ, ป้าย, สี) ของใบเบิก"""
	if row.docstatus == 2:
		return "closed", _("ยกเลิก"), "gray"
	if row.docstatus == 1:
		return PAID_STATES.get(row.status) or PAID_STATES["Unpaid"]
	return FLOW_STATES.get(row.approval_status) or ("closed", _("ร่างเดิม"), "gray")


def decorate_advance(row):
	row.tab, row.status_label, row.status_tone = advance_state(row)
	for field in ("requested_by", "approver", "reviewed_by", "review_entered_by", "paid_by"):
		if row.get(field):
			row[f"{field}_name"] = frappe.utils.get_fullname(row[field])
	return row


def has_role(role, user=None):
	return role in frappe.get_roles(user or frappe.session.user)


def reviewer_scope(user=None):
	"""ขอบเขตผู้อนุมัติ (หลักเดียวกับ Leave Approver): พนักงาน Active ของผู้ใช้
	custom_project = โครงการนั้น / ไม่ระบุ = ทุกโครงการของบริษัทนั้น ไม่มีพนักงาน = ไม่มีสิทธิ์ (None)"""
	user = user or frappe.session.user
	if not has_role(APPROVER_ROLE, user):
		return None
	return frappe.db.get_value(
		"Employee", {"user_id": user, "status": "Active"}, ["company", "custom_project"], as_dict=True
	)


def can_review(doc, user=None):
	"""อนุมัติได้ตามสิทธิ์เท่านั้น (2026-12-19 ผู้ใช้ขอ: ผู้อนุมัติอาจเป็นผู้ส่งคำขอเอง ไม่กันคำขอของตัวเอง)"""
	user = user or frappe.session.user
	scope = reviewer_scope(user)
	if not scope:
		return False
	# ผูกโครงการไว้ = ดูโครงการอย่างเดียว (บริษัทของพนักงานอาจไม่ตรงกับบริษัทของโครงการ) / ไม่ผูก = ทุกโครงการของบริษัทตัวเอง
	if scope.custom_project:
		return scope.custom_project == doc.project
	return scope.company == doc.company


def can_pay(doc, user=None):
	user = user or frappe.session.user
	# ดูที่สิทธิ์ Submit ของเอกสารเท่านั้น (ตั้งในหน้าสิทธิ์การใช้งาน) ผู้ขอ/ผู้อนุมัติจ่ายเองได้ (ผู้ใช้ขอ 2026-12-19)
	return bool(frappe.has_permission("Labour Advance", "submit", doc=doc.name if doc.get("name") else doc, user=user))


def advance_limit(worker, exclude=None, day=None):
	"""วงเงินเบิก = max(0, ค่าแรงสะสมงวดเปิด − ประกันสังคม − หักอื่น − ค้างหักคืนทุกใบ − ยอดรออนุมัติ/รอจ่ายของคนนี้)
	ค่าแรงสะสม = ใบลงเวลาร่างของรอบที่ครอบวันนี้ (ชั่วโมงที่บันทึกแล้ว สูตรเดียวกับใบลงเวลา) รอบที่อนุมัติแล้ว = ปิด ไม่นับ"""
	from consbiz.consbiz.doctype.labour_timesheet.labour_timesheet import outstanding_advances

	day = getdate(day or nowdate())
	w = frappe.db.get_value("Daily Worker", worker, ["project", "worker_name", "daily_rate"], as_dict=True)
	if not w:
		frappe.throw(_("ไม่พบคนงาน {0}").format(worker))
	start, end = period_of(day, project=w.project)
	sheet_doc = timesheet_of(w.project, day)  # คืน doc (ไม่ใช่ชื่อ)
	sheet = sheet_doc.name if sheet_doc else None
	pay = next((r for r in (sheet_doc.pay if sheet_doc else []) if r.worker == worker), None)
	is_open = not sheet_doc or sheet_doc.docstatus == 0
	if sheet_doc:
		start, end = getdate(sheet_doc.from_date), getdate(sheet_doc.to_date)
	hours = sum(flt(r.hours) for r in (sheet_doc.days if sheet_doc else []) if r.worker == worker)
	earned = flt(pay.gross) if pay and is_open else 0.0
	sso = flt(pay.sso) if pay and is_open else 0.0
	other = flt(pay.other_deduction) if pay and is_open else 0.0
	outstanding = flt(sum(a.outstanding for a in outstanding_advances(worker, "2999-12-31")), 2)
	filters = {"worker": worker, "docstatus": 0, "approval_status": ("in", ["Pending", "Approved"])}
	if exclude:
		filters["name"] = ("!=", exclude)
	reserved = flt(sum(frappe.get_all("Labour Advance", filters=filters, pluck="amount")), 2)
	return {
		"worker": worker,
		"from_date": str(start),
		"to_date": str(end),
		"timesheet": sheet,
		"is_open": is_open,
		"hours": hours,
		"daily_rate": flt(w.daily_rate),
		"earned": earned,
		"sso": sso,
		"other_deduction": other,
		"outstanding": outstanding,
		"reserved": reserved,
		"limit": max(0.0, flt(earned - sso - other - outstanding - reserved, 2)),
	}


def check_limit(doc, exclude=None):
	"""วงเงินตอนนี้ (เก็บใน request_limit / review_limit) วงเงินเป็นเกณฑ์เตือน ไม่บังคับ (2026-12-19 ผู้ใช้ขอให้ยืดหยุ่น):
	ขอเกินหรือวงเงิน 0 ส่งให้พิจารณาได้ ผู้อนุมัติที่อนุมัติเกินวงเงินต้องระบุเหตุผล (review_advance)"""
	return advance_limit(doc.worker, exclude=exclude)["limit"]


def over_limit(doc, limit):
	return flt(doc.amount) > flt(limit)


def check_project(project):
	frappe.has_permission("Project", "read", project, throw=True)


def load_advance(name, for_update=False):
	doc = frappe.get_doc("Labour Advance", name, for_update=for_update)
	doc.check_permission("read")
	check_project(doc.project)
	return doc


def notify(users, doc, subject):
	from consbiz.self_advance import notify_users

	notify_users(users, doc, subject)


def reviewers_of(doc):
	from frappe.utils.user import get_users_with_role

	return [u for u in get_users_with_role(APPROVER_ROLE) if can_review(doc, u)]


def approvers_of(project):
	"""ตัวเลือกผู้อนุมัติในฟอร์มขอเบิก = ทุกคนที่อนุมัติใบของโครงการนี้ได้ (แจ้งเตือนเฉพาะคนที่เลือก คนอื่นที่มีสิทธิ์อนุมัติแทนได้)"""
	doc = frappe._dict(project=project, company=frappe.db.get_value("Project", project, "company"))
	users = sorted(reviewers_of(doc), key=lambda u: frappe.utils.get_fullname(u))
	return [{"value": u, "label": frappe.utils.get_fullname(u)} for u in users]


def payers_of(doc):
	from frappe.utils.user import get_users_with_role

	from frappe.permissions import get_doctype_roles

	users = {u for role in get_doctype_roles("Labour Advance", "submit") for u in get_users_with_role(role)}
	return [u for u in users if u not in ("Administrator", "Guest") and can_pay(doc, u)]


@frappe.whitelist()
def get_advances(project):
	check_project(project)
	frappe.has_permission("Labour Advance", "read", throw=True)
	rows = row_social.get_list(
		"Labour Advance",
		filters={"project": project},
		fields=ADVANCE_FIELDS,
		order_by="creation desc",
		limit_page_length=0,
	)
	for row in rows:
		decorate_advance(row)
		row.can_review = row.tab == "pending" and can_review(row)
		row.can_pay = row.tab == "approved" and can_pay(row)
	company = frappe.db.get_value("Project", project, "company")
	workers = frappe.get_all(
		"Daily Worker",
		filters={"project": project, "status": "Active", "payee_type": "Company"},
		fields=["name", "worker_name", "nickname", "position", "team"],
		order_by="worker_name asc",
	)
	return {
		"rows": rows,
		"workers": workers,
		"can_create": bool(frappe.has_permission("Labour Advance", "create")),
		"can_pay": bool(frappe.has_permission("Labour Advance", "submit")),
		"cash_accounts": cash_accounts(company) if frappe.has_permission("Labour Advance", "submit") else [],
		"approvers": approvers_of(project) if frappe.has_permission("Labour Advance", "create") else [],
		"user": frappe.session.user,
	}


def cash_accounts(company):
	return frappe.get_all(
		"Account",
		filters={"company": company, "is_group": 0, "disabled": 0, "account_type": ("in", ("Cash", "Bank"))},
		fields=["name as value", "account_name as label"],
		order_by="account_type desc, account_name asc",
	)


@frappe.whitelist()
def get_advance_limit(worker):
	"""วงเงินของคนงานที่เลือกในฟอร์มขอเบิก (เผยเฉพาะยอดรวมที่จำเป็น)"""
	frappe.has_permission("Labour Advance", "create", throw=True)
	check_project(frappe.db.get_value("Daily Worker", worker, "project"))
	return advance_limit(worker)


@frappe.whitelist()
def get_advance(name):
	"""รายละเอียดใบเบิก (Sheet ในหน้าเบิกล่วงหน้า / กล่องอนุมัติ): ข้อมูลคำขอ ผลพิจารณา การจ่าย ประวัติหักคืน และวงเงินล่าสุดถ้ายังไม่จ่าย"""
	doc = load_advance(name)
	row = frappe._dict({f: doc.get(f) for f in ADVANCE_FIELDS})
	decorate_advance(row)
	row.project_name = frappe.db.get_value("Project", doc.project, "project_name")
	from consbiz.utils import bank_account_text

	w = frappe.get_doc("Daily Worker", doc.worker)
	row.update({"position": w.position, "team": w.team, "nickname": w.nickname})
	# ข้อมูลรับเงิน (หน้ารายละเอียดจัดแบบเดียวกับใบพิมพ์)
	row.daily_rate = w.rate_on(doc.requested_on or doc.creation)
	row.bank_text = " ".join(filter(None, [bank_account_text(w.bank_account), w.bank_name])) if w.bank_account else ""
	row.account_holder = w.account_holder if w.account_holder_other else ""
	row.can_review = row.tab == "pending" and can_review(doc)
	if row.can_review:
		# ลงชื่อแทนได้เฉพาะผู้มีสิทธิ์อนุมัติใบนี้คนอื่น
		row.behalf_options = [a for a in approvers_of(doc.project) if a["value"] != frappe.session.user]
	row.can_pay = row.tab == "approved" and can_pay(doc)
	row.can_withdraw = (row.tab == "pending" and doc.requested_by == frappe.session.user) or row.can_pay
	row.can_cancel = doc.docstatus == 1 and bool(frappe.has_permission("Labour Advance", "cancel", doc))
	row.owner_name = frappe.utils.get_fullname(doc.owner)
	row.creation = doc.creation
	row.request_limit = doc.request_limit
	row.review_limit = doc.review_limit
	row.over_request = bool(doc.requested_by) and over_limit(doc, doc.request_limit)
	row.over_review = bool(doc.reviewed_by) and doc.approval_status != "Rejected" and over_limit(doc, doc.review_limit)
	row.can_print = bool(frappe.has_permission("Labour Advance", "print", doc))
	if row.can_print:
		from consbiz import site_docs

		row.print_html = site_docs.print_html_of("Labour Advance")
	row.paid_from_label = doc.paid_from_account and frappe.db.get_value("Account", doc.paid_from_account, "account_name")
	if doc.docstatus == 0 and doc.approval_status in ("Pending", "Approved"):
		row.limit = advance_limit(doc.worker, exclude=doc.name)
	item = frappe.qb.DocType("Labour Timesheet Advance")
	sheet = frappe.qb.DocType("Labour Timesheet")
	deductions = (
		frappe.qb.from_(item)
		.join(sheet)
		.on(sheet.name == item.parent)
		.select(sheet.name.as_("timesheet"), sheet.from_date, sheet.to_date, item.amount)
		.where((item.advance == doc.name) & (sheet.docstatus == 1))
		.orderby(sheet.from_date)
		.run(as_dict=True)
	)
	left = flt(doc.amount)
	for d in deductions:
		left = flt(left - flt(d.amount), 2)
		d.balance = left
	row.deductions = deductions
	row.blocking_sheets = sorted({d.timesheet for d in deductions})
	return row


@frappe.whitelist(methods=["POST"])
def request_advance(worker, amount, needed_date, reason, approver=None, replace=None):
	"""ส่งคำขอเบิกแทนคนงาน = รออนุมัติทันที (ไม่มีร่าง ไม่จ่าย) เกินวงเงินส่งได้ (ผู้อนุมัติเห็นคำเตือน)
	ไม่รับไฟล์แนบ (2026-12-19 ผู้ใช้: ระบบยังไม่รองรับไฟล์จำนวนมาก) ใบเก่าที่มีไฟล์ยังเปิดดูได้
	approver = ผู้อนุมัติที่ระบุ (ต้องอนุมัติใบนี้ได้) แจ้งเตือนเฉพาะคนนี้ ผู้มีสิทธิ์คนอื่นอนุมัติแทนได้
	replace = ร่างเดิมก่อนระบบอนุมัติที่ส่งเข้าขั้นตอน: แปลงใบเดิมเป็นคำขอ (เลขเดิม ใช้สิทธิ์แก้ไข ไม่ต้องมีสิทธิ์ลบ)"""
	frappe.has_permission("Labour Advance", "create", throw=True)
	check_project(frappe.db.get_value("Daily Worker", worker, "project"))
	reason = (reason or "").strip()
	if not reason:
		frappe.throw(_("ระบุเหตุผลที่ขอเบิก"))
	if not needed_date or getdate(needed_date) < getdate(nowdate()):
		frappe.throw(_("วันที่ต้องการรับเงินต้องไม่ก่อนวันนี้"))
	if flt(amount) <= 0:
		frappe.throw(_("ระบุจำนวนเงินที่ขอ"))
	frappe.db.get_value("Daily Worker", worker, "name", for_update=True)  # วงเงินที่บันทึกไม่นับคำขอที่ส่งซ้อนกัน
	values = {
		"worker": worker,
		"amount": flt(amount, 2),
		"needed_date": needed_date,
		"reason": reason,
	}
	if replace:
		doc = load_advance(replace, for_update=True)
		doc.check_permission("write")
		if doc.docstatus != 0 or doc.approval_status:
			frappe.throw(_("ใบ {0} ไม่ใช่ร่างเดิมก่อนระบบอนุมัติ").format(replace))
		doc.update(values)
		doc.update({"date": None, "paid_from_account": None})  # วันที่/บัญชีจ่ายบันทึกตอนจ่าย
	else:
		doc = frappe.get_doc({"doctype": "Labour Advance", **values})
	if not approver:
		frappe.throw(_("เลือกผู้อนุมัติ"))
	doc.project = doc.project or frappe.db.get_value("Daily Worker", worker, "project")
	doc.company = frappe.db.get_value("Daily Worker", worker, "company")
	if not can_review(doc, approver):
		frappe.throw(_("{0} ไม่มีสิทธิ์อนุมัติคำขอของโครงการนี้").format(frappe.utils.get_fullname(approver)))
	doc.request_limit = check_limit(doc, exclude=doc.name if replace else None)
	doc.update(
		{
			"approval_status": "Pending",
			"requested_by": frappe.session.user,
			"requested_on": frappe.utils.now_datetime(),
			"approver": approver,
		}
	)
	doc.flags.flow = True
	doc.save() if replace else doc.insert()
	notify([doc.approver], doc, _("ขอเบิกล่วงหน้า {0} {1} บาท").format(doc.worker_name, doc.amount))
	return {"name": doc.name}


@frappe.whitelist(methods=["POST"])
def review_advance(name, approve, reason=None, on_behalf=None, sign_mode=None):
	"""หัวหน้าโครงการพิจารณา อนุมัติ = ส่งให้บัญชีจ่าย (ยังไม่จ่าย) ไม่อนุมัติต้องมีเหตุผล
	ลงชื่อแทน (2026-12-19): ผู้มีสิทธิ์อนุมัติบันทึกผลแทนผู้มีสิทธิ์อีกคน (on_behalf = ผู้พิจารณาที่บันทึกเป็นชื่อเขา)
	sign_mode Paper = เขาลงนามในฉบับจริงแล้ว (ใบพิมพ์ไม่มีรูปลายเซ็น) / Proxy = ผู้บันทึกลงนามแทนด้วยลายเซ็นตัวเอง"""
	doc = load_advance(name, for_update=True)
	if doc.docstatus != 0 or doc.approval_status != "Pending":
		frappe.throw(_("ใบนี้ไม่ได้รออนุมัติแล้ว (มีผู้พิจารณาไปก่อน)"))
	if not can_review(doc):
		frappe.throw(_("ไม่มีสิทธิ์พิจารณาคำขอของโครงการนี้"), frappe.PermissionError)
	reviewer, entered_by = frappe.session.user, None
	if on_behalf and on_behalf != frappe.session.user:
		if sign_mode not in ("Paper", "Proxy"):
			frappe.throw(_("เลือกวิธีลงชื่อแทน"))
		if sign_mode == "Proxy" and not frappe.db.get_value("Signature", frappe.session.user, "signature"):
			frappe.throw(_("ยังไม่มีลายเซ็นของคุณในระบบ (Signature) ใช้วิธีลงนามในเอกสารฉบับจริงแทน"))
		if not can_review(doc, on_behalf):
			frappe.throw(_("{0} ไม่มีสิทธิ์อนุมัติคำขอของโครงการนี้").format(frappe.utils.get_fullname(on_behalf)))
		reviewer, entered_by = on_behalf, frappe.session.user
	reason = (reason or "").strip()
	approve = frappe.utils.cint(approve)
	if not approve and not reason:
		frappe.throw(_("ระบุเหตุผลที่ไม่อนุมัติ"))
	frappe.db.get_value("Daily Worker", doc.worker, "name", for_update=True)
	if approve:
		doc.review_limit = check_limit(doc, exclude=doc.name)
		if over_limit(doc, doc.review_limit) and not reason:
			frappe.throw(
				_("ยอดขอเกินวงเงิน {0} บาท ระบุเหตุผลที่อนุมัติเกินวงเงิน").format(
					frappe.format(flt(doc.amount) - flt(doc.review_limit), {"fieldtype": "Currency"})
				)
			)
	doc.update(
		{
			"approval_status": "Approved" if approve else "Rejected",
			"reviewed_by": reviewer,
			"reviewed_on": frappe.utils.now_datetime(),
			"review_entered_by": entered_by,
			"review_mode": sign_mode if entered_by else None,
			"review_note": reason or None,
		}
	)
	doc.flags.flow = True
	doc.save(ignore_permissions=True)
	verdict = _("อนุมัติ") if approve else _("ไม่อนุมัติ")
	notify([doc.requested_by], doc, _("{0} คำขอเบิก {1} {2}").format(verdict, doc.worker_name, doc.name))
	if entered_by:
		notify(
			[reviewer],
			doc,
			_("{0} บันทึก{1}คำขอเบิก {2} แทนคุณ").format(frappe.utils.get_fullname(entered_by), verdict, doc.name),
		)
	if approve:
		notify(payers_of(doc), doc, _("รอจ่ายเบิกล่วงหน้า {0} {1} บาท").format(doc.worker_name, doc.amount))
	return doc.approval_status


@frappe.whitelist(methods=["POST"])
def withdraw_advance(name, reason=None):
	"""ผู้ขอถอนคำขอที่รออนุมัติ / บัญชีส่งคืนคำขอที่อนุมัติแล้วแต่จ่ายไม่ได้ (ต้องมีเหตุผล) เก็บใบไว้ ไม่ลบ"""
	doc = load_advance(name, for_update=True)
	reason = (reason or "").strip()
	if doc.docstatus == 0 and doc.approval_status == "Pending" and doc.requested_by == frappe.session.user:
		pass
	elif doc.docstatus == 0 and doc.approval_status == "Approved" and can_pay(doc):
		if not reason:
			frappe.throw(_("ระบุเหตุผลที่ส่งคืนคำขอ"))
	else:
		frappe.throw(_("ถอนคำขอนี้ไม่ได้"), frappe.PermissionError)
	doc.approval_status = "Withdrawn"
	if reason:
		doc.review_note = "\n".join(filter(None, [doc.review_note, _("ถอน: {0}").format(reason)]))
	doc.flags.flow = True
	doc.save(ignore_permissions=True)
	if doc.requested_by != frappe.session.user:
		notify([doc.requested_by], doc, _("คำขอเบิก {0} ถูกส่งคืน: {1}").format(doc.name, reason))
	return doc.approval_status


@frappe.whitelist(methods=["POST"])
def pay_advance(name, paid_from_account, date=None, remark=None):
	"""บัญชีบันทึกจ่ายเต็มยอดครั้งเดียว = Submit + Journal Entry (ล้มเหลว = ยังรอจ่าย)"""
	doc = load_advance(name, for_update=True)
	if doc.docstatus != 0 or doc.approval_status != "Approved":
		frappe.throw(_("จ่ายได้เฉพาะคำขอที่อนุมัติแล้วและยังไม่จ่าย"))
	if not can_pay(doc):
		frappe.throw(_("ไม่มีสิทธิ์บันทึกจ่ายเบิกล่วงหน้า"), frappe.PermissionError)
	date = getdate(date or nowdate())
	if date > getdate(nowdate()) or (doc.reviewed_on and date < getdate(doc.reviewed_on)):
		frappe.throw(_("วันที่จ่ายต้องไม่เกินวันนี้และไม่ก่อนวันอนุมัติ"))
	doc.update(
		{
			"date": date,
			"paid_from_account": paid_from_account,
			"remark": (remark or "").strip() or None,
			"paid_by": frappe.session.user,
			"paid_on": frappe.utils.now_datetime(),
		}
	)
	doc.flags.flow = True
	doc.submit()
	notify([doc.requested_by], doc, _("จ่ายเบิกล่วงหน้า {0} {1} บาทแล้ว").format(doc.worker_name, doc.amount))
	return {"name": doc.name, "journal_entry": doc.journal_entry}


@frappe.whitelist(methods=["POST"])
def cancel_advance(name):
	"""ยกเลิกการจ่าย (ยกเลิก Journal Entry ตาม) ห้ามถ้ามีใบลงเวลาที่หักคืนอยู่ ร่างเดิมก่อนระบบอนุมัติ = ลบได้"""
	doc = load_advance(name)
	if doc.docstatus == 0 and not doc.approval_status:
		doc.check_permission("delete")
		frappe.delete_doc("Labour Advance", name)
		return {"deleted": True}
	doc.check_permission("cancel")
	doc.cancel()
	return {"deleted": False}


def inbox_rows(pending=True, since=None, with_limit=True):
	"""กล่องอนุมัติ (consbiz.approvals ชนิด labour_advance): รอ = Pending ที่ผู้ใช้พิจารณาได้ / พิจารณาแล้ว = ที่ผู้ใช้ตัดสินเอง"""
	if not reviewer_scope():
		return []
	or_filters = None
	if pending:
		filters = {"docstatus": 0, "approval_status": "Pending"}
	else:
		# พิจารณาแล้ว = ที่ตัดสินเองหรือบันทึกแทนคนอื่น
		filters = {"reviewed_on": (">=", since or "1900-01-01")}
		or_filters = {"reviewed_by": frappe.session.user, "review_entered_by": frappe.session.user}
	rows = frappe.get_all(
		"Labour Advance", filters=filters, or_filters=or_filters, fields=ADVANCE_FIELDS, order_by="requested_on asc"
	)
	out = []
	for row in rows:
		if pending and not can_review(row):
			continue
		decorate_advance(row)
		row.employee_name = row.worker_name  # หัวรายการ/Sheet ของกล่องอนุมัติ
		row.project_name = frappe.db.get_value("Project", row.project, "project_name")
		if pending and with_limit:
			row.limit = advance_limit(row.worker, exclude=row.name)
		out.append(row)
	return out


def can_inbox():
	return bool(reviewer_scope())


# ---------------------------------------------------------------- รายงานประจำวัน


@frappe.whitelist()
def labour_on(project, date):
	"""จำนวนคนงานรายวันที่ลงเวลาไว้ในวันนั้น แยกตามตำแหน่ง (ปุ่มดึงในรายงานประจำวัน)"""
	frappe.has_permission("Project", "read", project, throw=True)
	day = getdate(date)
	sheet = timesheet_of(project, day)
	if not sheet:
		return []
	workers = [row.worker for row in sheet.days if getdate(row.date) == day and flt(row.hours) > 0]
	if not workers:
		return []
	positions = dict(
		frappe.get_all(
			"Daily Worker", filters={"name": ("in", workers)}, fields=["name", "position"], as_list=True
		)
	)
	counts = {}
	for worker in workers:
		role = positions.get(worker) or _("คนงาน")
		counts[role] = counts.get(role, 0) + 1
	return [{"role": role, "qty": qty} for role, qty in sorted(counts.items())]


# ---------------------------------------------------------------- ตั้งค่าบัญชี (แอป: ตั้งค่า > ค่าแรงคนงาน)

CYCLE_FIELDS = ("from_date", "cycle", "cut_day", "week_start")
SETTING_FIELDS = (
	"wage_expense_account",
	"employer_sso_expense_account",
	"wage_payable_account",
	"sso_payable_account",
	"advance_account",
	"other_deduction_account",
	"subcontract_item",
	"subcontract_wht_percent",
	"subcontract_expense_account",
	"penalty_income_account",
)


def can_edit_settings():
	return bool(frappe.has_permission("Labour Settings", "write") and frappe.has_permission("Labour Settings", "create"))


@frappe.whitelist()
def get_settings(company=None):
	if not frappe.has_permission("Labour Settings", "read"):
		frappe.throw(_("ไม่มีสิทธิ์ดูตั้งค่าค่าแรง"), frappe.PermissionError)
	companies = frappe.get_list("Company", pluck="name", order_by="name asc", limit_page_length=0)
	company = company or frappe.defaults.get_user_default("Company") or (companies[0] if companies else None)
	values = {}
	if company and frappe.db.exists("Labour Settings", company):
		doc = frappe.get_doc("Labour Settings", company)
		values = {field: doc.get(field) for field in SETTING_FIELDS}
		cycles = [{f: row.get(f) for f in CYCLE_FIELDS} for row in doc.pay_cycles]
	else:
		values = {"subcontract_wht_percent": 3}
		cycles = []
	return {
		"company": company,
		"companies": companies,
		"values": values,
		"cycles": sorted(cycles, key=lambda r: str(r["from_date"])),
		"labels": labels_of(values),
		"checks": setting_checks(company, values) if company else [],
		"can_edit": can_edit_settings(),
		"can_create_account": bool(frappe.has_permission("Account", "create")),
		"can_create_item": bool(frappe.has_permission("Item", "create")),
	}


def labels_of(values):
	out = {}
	for field, value in values.items():
		if not value or field == "subcontract_wht_percent":
			continue
		if field == "subcontract_item":
			out[field] = frappe.db.get_value("Item", value, "item_name") or value
		else:
			out[field] = frappe.db.get_value("Account", value, "account_name") or value
	return out


def setting_checks(company, values):
	"""ข้อที่ต้องตั้งนอกหน้านี้ (ok = พร้อม)"""
	from consbiz.social_security import rate_on

	# erpnext_thailand บังคับแถวของบริษัทใน Thai Tax Settings ก่อนลง Journal Entry
	thai = True
	if frappe.db.exists("DocType", "Thai Tax Settings Company"):
		thai = frappe.db.exists("Thai Tax Settings Company", {"parent": "Thai Tax Settings", "company": company})
	wht_account = True
	if frappe.get_meta("Company").has_field("custom_wht_payable"):
		wht_account = frappe.db.get_value("Company", company, "custom_wht_payable")
	rate = rate_on(nowdate())
	return [
		{
			"label": _("อัตราประกันสังคมเดือนนี้"),
			"ok": bool(rate),
			"text": _("{0}% เพดาน {1:,.0f} บาท").format(flt(rate.employee_rate), flt(rate.max_base))
			if rate
			else _("ยังไม่มี: เพิ่มใน Social Security Rate"),
			"link": "/app/social-security-rate",
		},
		{
			"label": _("Thai Tax Settings ของบริษัท"),
			"ok": bool(thai),
			"text": _("พร้อม") if thai else _("ยังไม่มีแถวของบริษัทนี้ (erpnext_thailand บังคับก่อนลง Journal Entry)"),
			"link": "/app/thai-tax-settings",
		},
		{
			"label": _("บัญชีภาษีหัก ณ ที่จ่ายรอจ่าย (Company)"),
			"ok": bool(wht_account) or not flt(values.get("subcontract_wht_percent")),
			"text": _("พร้อม") if wht_account else _("ยังไม่ได้ตั้ง (ใช้กับ PI ของ ผรม.)"),
			"link": f"/app/company/{company}",
		},
	]


@frappe.whitelist(methods=["POST"])
def save_settings(company, values, cycles=None):
	"""cycles = กติการอบค่าแรงทั้งตาราง (ไม่ส่ง = คงเดิม)"""
	if not can_edit_settings():
		frappe.throw(_("ไม่มีสิทธิ์แก้ตั้งค่าค่าแรง"), frappe.PermissionError)
	values = json.loads(values) if isinstance(values, str) else values
	doc = (
		frappe.get_doc("Labour Settings", company)
		if frappe.db.exists("Labour Settings", company)
		else frappe.new_doc("Labour Settings")
	)
	doc.company = company
	for field in SETTING_FIELDS:
		if field in values:
			doc.set(field, values[field] or (0 if field == "subcontract_wht_percent" else None))
	if cycles is not None:
		doc.pay_cycles = []
		for row in parse(cycles):
			doc.append("pay_cycles", {f: row.get(f) for f in CYCLE_FIELDS})
	doc.save()
	return get_settings(company)


# ช่อง → ตัวกรองบัญชีที่เลือกได้ (ตรงกับ ACCOUNT_RULES ของ Labour Settings)
ACCOUNT_FILTERS = {
	"wage_expense_account": ("Expense",),
	"employer_sso_expense_account": ("Expense",),
	"wage_payable_account": ("Liability",),
	"sso_payable_account": ("Liability",),
	"advance_account": ("Asset",),
	"other_deduction_account": ("Income", "Expense", "Liability"),
	"subcontract_expense_account": ("Expense",),
	"penalty_income_account": ("Income",),
}


@frappe.whitelist()
def search_accounts(company, field, txt=""):
	frappe.has_permission("Labour Settings", "read", throw=True)
	if field not in ACCOUNT_FILTERS:
		frappe.throw(_("ไม่รองรับ {0}").format(field))
	txt = (txt or "").strip()
	rows = frappe.get_all(
		"Account",
		filters={
			"company": company,
			"is_group": 0,
			"disabled": 0,
			"root_type": ("in", ACCOUNT_FILTERS[field]),
			"account_type": ("not in", ("Payable", "Receivable")),
		},
		or_filters=[["name", "like", f"%{txt}%"], ["account_name", "like", f"%{txt}%"]] if txt else None,
		fields=["name", "account_name", "account_number", "root_type"],
		order_by="lft asc",
		limit_page_length=40,
	)
	return [
		{
			"value": r.name,
			"label": " ".join(filter(None, [r.account_number, r.account_name])),
			"description": r.name,
		}
		for r in rows
	]


@frappe.whitelist()
def search_service_items(txt=""):
	frappe.has_permission("Labour Settings", "read", throw=True)
	txt = (txt or "").strip()
	rows = frappe.get_all(
		"Item",
		filters={"is_stock_item": 0, "disabled": 0, "has_variants": 0},
		or_filters=[["name", "like", f"%{txt}%"], ["item_name", "like", f"%{txt}%"]] if txt else None,
		fields=["name", "item_name"],
		limit_page_length=30,
	)
	return [{"value": r.name, "label": r.item_name or r.name, "description": r.name} for r in rows]


# ---------------------------------------------------------------- สร้างบัญชี/Item ที่ยังไม่มี (ปุ่มในหน้าตั้งค่า)

# ช่อง → (ชื่อบัญชีที่เสนอ, คำในชื่อกลุ่มที่ควรเป็นกลุ่มแม่, ช่องบัญชีตั้งต้นของ Company ที่ใช้กลุ่มแม่ของมันแทน)
ACCOUNT_SUGGESTIONS = {
	"wage_expense_account": ("ค่าแรงงานก่อสร้าง", ("ต้นทุน",), "default_expense_account"),
	"employer_sso_expense_account": ("เงินสมทบประกันสังคม - คนงานรายวัน", ("ต้นทุน",), "default_expense_account"),
	"wage_payable_account": ("ค่าแรงค้างจ่าย", ("เจ้าหนี้อื่น", "ค้างจ่าย"), "default_payroll_payable_account"),
	"sso_payable_account": ("เงินประกันสังคมค้างนำส่ง", ("ประกันสังคม", "ภาษี"), "default_payroll_payable_account"),
	"advance_account": ("เงินเบิกล่วงหน้าคนงานรายวัน", ("หมุนเวียนอื่น", "เงินทดรอง"), "default_employee_advance_account"),
	"other_deduction_account": ("รายได้อื่น - หักค่าแรงคนงาน", ("รายได้อื่น",), None),
	"subcontract_expense_account": ("ค่าจ้างเหมาช่วง", ("ต้นทุน",), "default_expense_account"),
	"penalty_income_account": ("รายได้ค่าปรับผู้รับเหมา", ("รายได้อื่น",), None),
}


def require_account_manager():
	if not frappe.has_permission("Account", "create"):
		frappe.throw(_("สร้างบัญชีได้เฉพาะ Accounts Manager"), frappe.PermissionError)


def group_accounts(company, root_types):
	return frappe.get_all(
		"Account",
		filters={"company": company, "is_group": 1, "root_type": ("in", root_types)},
		fields=["name", "account_name", "account_number", "parent_account"],
		order_by="lft asc",
	)


def next_number(parent):
	"""เลขบัญชีถัดไปใต้กลุ่ม (บริษัทที่ใช้เลขบัญชี) ไม่มีเลข = ว่าง"""
	numbers = [
		n
		for n in frappe.get_all("Account", filters={"parent_account": parent, "is_group": 0}, pluck="account_number")
		if n and str(n).isdigit()
	]
	if numbers:
		top = max(numbers, key=int)
		candidate = str(int(top) + 1).zfill(len(top))
	else:
		base = frappe.db.get_value("Account", parent, "account_number")
		if not (base and str(base).isdigit()):
			return None
		# กลุ่ม 215000 → บัญชีแรก 215001
		candidate = str(int(base) + 1).zfill(len(base))
	# เลขถัดไปถูกใช้แล้ว (เช่น อยู่ในกลุ่มย่อย) ขยับหาเลขว่าง
	company = frappe.db.get_value("Account", parent, "company")
	for _step in range(50):
		if not frappe.db.exists("Account", {"account_number": candidate, "company": company}):
			return candidate
		candidate = str(int(candidate) + 1).zfill(len(candidate))
	return None


@frappe.whitelist()
def suggest_account(company, field):
	frappe.has_permission("Labour Settings", "read", throw=True)
	if field not in ACCOUNT_SUGGESTIONS:
		frappe.throw(_("ไม่รองรับ {0}").format(field))
	name, keywords, default_field = ACCOUNT_SUGGESTIONS[field]
	groups = group_accounts(company, ACCOUNT_FILTERS[field])
	parent = next((g.name for k in keywords for g in groups if k in (g.account_name or "")), None)
	if not parent and default_field:
		default = frappe.db.get_value("Company", company, default_field)
		parent = default and frappe.db.get_value("Account", default, "parent_account")
	parent = parent or (groups[0].name if groups else None)
	return {
		"account_name": name,
		"parent_account": parent,
		"account_number": next_number(parent) if parent else None,
		"parents": [
			{"value": g.name, "label": " ".join(filter(None, [g.account_number, g.account_name]))} for g in groups
		],
	}


@frappe.whitelist()
def number_for(parent):
	frappe.has_permission("Labour Settings", "read", throw=True)
	return next_number(parent)


@frappe.whitelist(methods=["POST"])
def create_account(company, field, account_name, parent_account, account_number=None):
	require_account_manager()
	if field not in ACCOUNT_FILTERS:
		frappe.throw(_("ไม่รองรับ {0}").format(field))
	parent = frappe.db.get_value(
		"Account", parent_account, ["company", "is_group", "root_type"], as_dict=True
	)
	if not parent or parent.company != company or not parent.is_group:
		frappe.throw(_("กลุ่มบัญชีไม่ถูกต้อง"))
	if parent.root_type not in ACCOUNT_FILTERS[field]:
		frappe.throw(_("กลุ่มบัญชีต้องเป็นประเภท {0}").format(" / ".join(ACCOUNT_FILTERS[field])))
	doc = frappe.get_doc(
		{
			"doctype": "Account",
			"company": company,
			"account_name": (account_name or "").strip(),
			"account_number": (account_number or "").strip() or None,
			"parent_account": parent_account,
			"is_group": 0,
		}
	).insert()
	return {
		"value": doc.name,
		"label": " ".join(filter(None, [doc.account_number, doc.account_name])),
	}


@frappe.whitelist(methods=["POST"])
def create_service_item(item_name="ค่าแรงผู้รับเหมาช่วง"):
	"""Item ที่ไม่ใช่สต็อกสำหรับร่าง PI ค่าแรงคนงานของ ผรม."""
	frappe.has_permission("Item", "create", throw=True)
	item_name = (item_name or "").strip() or "ค่าแรงผู้รับเหมาช่วง"
	group = (
		frappe.db.get_value("Item Group", {"name": ("in", ("Services", "บริการ")), "is_group": 0})
		or frappe.db.get_value("Item Group", {"is_group": 0}, order_by="lft asc")
	)
	uom = frappe.db.get_value("UOM", {"name": ("in", ("งาน", "Job", "Unit", "Nos"))}) or "Nos"
	existing = frappe.db.get_value("Item", {"item_name": item_name, "is_stock_item": 0, "disabled": 0})
	if existing:
		return {"value": existing, "label": item_name}
	doc = frappe.get_doc(
		{
			"doctype": "Item",
			"item_code": item_name,
			"item_name": item_name,
			"item_group": group,
			"stock_uom": uom,
			"is_stock_item": 0,
			"is_purchase_item": 1,
			"is_sales_item": 0,
			"include_item_in_manufacturing": 0,
		}
	).insert()
	return {"value": doc.name, "label": doc.item_name}


@frappe.whitelist()
def get_teams(project=None):
	"""ชื่อทีมที่ใช้อยู่ (ให้เลือกตอนเพิ่ม/แก้คนงาน)"""
	frappe.has_permission("Daily Worker", "read", throw=True)
	filters = {"team": ("is", "set")}
	if project:
		filters["project"] = project
	return sorted(set(frappe.get_all("Daily Worker", filters=filters, pluck="team")))


@frappe.whitelist(methods=["POST"])
def set_team(workers, team=None):
	"""ย้ายคนงานหลายคนเข้าทีม (ว่าง = ไม่ระบุทีม)"""
	workers = parse(workers)
	team = (team or "").strip() or None
	for name in workers:
		doc = frappe.get_doc("Daily Worker", name)
		doc.check_permission("write")
		doc.team = team
		doc.save()
	return {"updated": len(workers)}



# ---------------------------------------------------------------- ทะเบียนคนงาน (ดู/แก้ในแอป)

WORKER_FORM = (
	"worker_name",
	"nickname",
	"id_number",
	"nationality",
	"phone",
	"project",
	"position",
	"team",
	"payee_type",
	"supplier",
	"bank_name",
	"bank_account",
	"account_holder_other",
	"account_holder",
	"account_holder_relation",
	"ot_flat",
	"ot_hourly_rate",
	"sso_registered",
	"sso_number",
	"status",
)


@frappe.whitelist()
def get_worker(name):
	doc = frappe.get_doc("Daily Worker", name)
	doc.check_permission("read")
	data = {field: doc.get(field) for field in WORKER_FORM}
	data.update(
		{
			"name": doc.name,
			"daily_rate": flt(doc.daily_rate),
			"supplier_name": frappe.db.get_value("Supplier", doc.supplier, "supplier_name") if doc.supplier else None,
			"rates": [{"from_date": str(r.from_date), "daily_rate": flt(r.daily_rate), "remark": r.remark} for r in doc.rates],
			"can_write": bool(doc.has_permission("write")),
		}
	)
	return data


@frappe.whitelist(methods=["POST"])
def save_worker(values, name=None, project=None):
	"""เพิ่ม/แก้คนงาน values.daily_rate + values.rate_from = ค่าแรงใหม่ตั้งแต่วันนั้น (เพิ่มแถวประวัติ ไม่แก้แถวเดิม)"""
	values = parse(values) if isinstance(values, str) else (values or {})
	if name:
		doc = frappe.get_doc("Daily Worker", name)
		doc.check_permission("write")
	else:
		project = project or values.get("project")
		frappe.has_permission("Project", "read", project, throw=True)
		frappe.has_permission("Daily Worker", "create", throw=True)
		doc = frappe.new_doc("Daily Worker")
		doc.company = frappe.db.get_value("Project", project, "company")
		doc.project = project
	for field in WORKER_FORM:
		if field in values and not (field == "project" and not values[field]):
			value = values[field]
			doc.set(field, value.strip() if isinstance(value, str) else value)
	rate = flt(values.get("daily_rate"))
	if rate > 0:
		start = getdate(values.get("rate_from") or (period_of(nowdate(), project=doc.project, company=doc.company)[0] if doc.is_new() else nowdate()))
		current = doc.rate_on(start) if doc.rates else 0
		if rate != current:
			same = next((r for r in doc.rates if getdate(r.from_date) == start), None)
			if same:
				same.daily_rate = rate
			else:
				doc.append("rates", {"from_date": start, "daily_rate": rate, "remark": values.get("rate_remark")})
	doc.save()
	suppliers = {doc.supplier: frappe.db.get_value("Supplier", doc.supplier, "supplier_name")} if doc.supplier else {}
	return {
		"name": doc.name,
		"worker_name": doc.worker_name,
		"position": doc.position,
		"team": team_of(doc, suppliers),
		"payee": suppliers.get(doc.supplier),
		"daily_rate": flt(doc.daily_rate),
	}
