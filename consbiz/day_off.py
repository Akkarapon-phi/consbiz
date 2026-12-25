# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

"""หัวหน้าอนุมัติการจองกะ (Weekly Day Off) เป็นรายทีมต่อสัปดาห์ ในหน้าอนุมัติ (ชนิด dayoff ของ approvals.py, ตกลง 2026-12-26)

- ไม่จำกัดจำนวนคนต่อวัน หัวหน้าดูทั้งทีมแล้วอนุมัติครั้งเดียว เปลี่ยนวันให้บางคนได้ เรียงตามเวลาที่กดขอ (คนขอก่อนอยู่บน)
- 1 ใบ = ทีม (โครงการปัจจุบันของพนักงาน) + สัปดาห์ ชื่อ "<โครงการ หรือ ->:<วันจันทร์>" ไม่มีเอกสารจริง
- ผู้อนุมัติ = คนเดียวกับใบลา/ลงเวลา (self_service.scope_employees) อนุมัติของตัวเองไม่ได้
- ไม่มีใครอนุมัติ = ใช้วันที่พนักงานขอ (hr_attendance อ่าน Weekly Day Off โดยไม่ดูสถานะ)
"""

import frappe
from frappe import _
from frappe.utils import getdate, now_datetime, nowdate

from consbiz import self_advance, self_service
from consbiz.consbiz.doctype.weekly_day_off.weekly_day_off import (
	DAY_LABEL,
	DAY_OFFSET,
	off_date_of,
	week_start_of,
)
from consbiz.utils import thai_date

DOCTYPE = "Weekly Day Off"
FIELDS = ["name", "employee", "employee_name", "week_start", "day_off", "off_date", "requested_day", "requested_on", "approval_status", "reviewed_by", "reviewed_on"]


def team_of(project):
	return frappe.get_all(
		"Employee",
		filters={"custom_project": project, "status": "Active"},
		fields=["name", "employee_name", "designation"],
		order_by="employee_name asc",
	)


def team_waiting(employee):
	"""ทีมของพนักงานมีคำขอที่รออนุมัติอยู่แล้วไหม (มีแล้ว = หัวหน้าได้รับแจ้งไปแล้ว ไม่แจ้งซ้ำทุกคนทุกสัปดาห์)
	ไม่นับคำขอของหัวหน้าเอง: อนุมัติเองไม่ได้ จึงค้างได้นานและจะบังการแจ้งเตือนของทั้งทีม"""
	names = [p.name for p in team_of(employee.custom_project)] if employee.custom_project else [employee.name]
	bosses = frappe.get_all("Employee", filters={"user_id": ("in", self_service.approvers_of(employee.name) or [""])}, pluck="name")
	return bool(
		frappe.db.exists(
			DOCTYPE,
			{
				"employee": ("in", [n for n in names if n not in bosses] or [""]),
				"approval_status": "Pending",
				"week_start": (">=", week_start_of(nowdate())),
			},
		)
	)


def notify_approvers(employee, doc):
	self_advance.notify_users(
		self_service.approvers_of(employee.name),
		doc,
		_("{0} ขอจองกะสัปดาห์ {1} รออนุมัติ").format(employee.employee_name, thai_date(doc.week_start)),
	)


# ---------------------------------------------------------------- รายการในหน้าอนุมัติ


def inbox_rows(pending=True, since=None):
	"""ทีม + สัปดาห์ที่มีคำขอรอ (สัปดาห์ที่ผ่านไปแล้วไม่ต้องอนุมัติ) / since = ที่พิจารณาแล้วตั้งแต่วันนั้น"""
	if not self_service.is_approver():
		return []
	if pending:
		filters = self_service.scope_filters({"approval_status": "Pending", "week_start": (">=", week_start_of(nowdate()))})
	else:
		filters = self_service.scope_filters({"approval_status": "Approved", "reviewed_on": (">=", since)})
		if not self_service.is_hr():
			filters["reviewed_by"] = frappe.session.user
	hits = frappe.get_all(DOCTYPE, filters=filters, fields=["employee", "week_start"], limit_page_length=0)
	if not hits:
		return []
	project_of = dict(
		frappe.get_all(
			"Employee",
			filters={"name": ("in", list({h.employee for h in hits}))},
			fields=["name", "custom_project"],
			as_list=True,
		)
	)
	groups = {}
	for hit in hits:
		groups.setdefault((project_of.get(hit.employee) or None, getdate(hit.week_start)), set()).add(hit.employee)
	rows = [team_week(project, week, employees) for (project, week), employees in groups.items()]
	return sorted(rows, key=lambda r: str(r["week_start"]), reverse=not pending)


def team_week(project, week, employees):
	"""ทั้งทีมของสัปดาห์นั้น: people = คนที่ลงแล้ว (ขอก่อนอยู่บน) none = คนที่ยังไม่ลง
	พนักงานที่ไม่ประจำโครงการไม่มีทีม แสดงเฉพาะคนที่ขอ"""
	me = self_service.employee_of()
	team = (
		team_of(project)
		if project
		else frappe.get_all("Employee", filters={"name": ("in", list(employees))}, fields=["name", "employee_name", "designation"])
	)
	info = {p.name: p for p in team}
	people = frappe.get_all(
		DOCTYPE,
		filters={"employee": ("in", list(info)), "week_start": week},
		fields=FIELDS,
		order_by="requested_on asc, creation asc",
	)
	for row in people:
		row.designation = info[row.employee].designation
		row.mine = bool(me and me.name == row.employee)
	booked = {r.employee for r in people}
	waiting = [r for r in people if r.approval_status == "Pending" and not r.mine]
	return {
		"name": f"{project or '-'}:{week}",
		"project": project,
		"project_name": (frappe.db.get_value("Project", project, "project_name") or project) if project else _("ไม่ประจำโครงการ"),
		"week_start": week,
		"dates": {day: off_date_of(week, day) for day in DAY_OFFSET},
		"open": {day: off_date_of(week, day) >= getdate() for day in DAY_OFFSET},
		"people": people,
		"none": [p.employee_name for p in team if p.name not in booked],
		"waiting": len(waiting),
		"sent_on": min((r.requested_on for r in waiting if r.requested_on), default=None),
		"reviewed_on": max((r.reviewed_on for r in people if r.reviewed_on), default=None),
	}


# ---------------------------------------------------------------- อนุมัติ


@frappe.whitelist(methods=["POST"])
def review(name, items):
	"""อนุมัติทั้งทีมของสัปดาห์ items = [{name, was, day_off}] ตามที่ผู้อนุมัติเห็น (day_off ต่างจาก was = เปลี่ยนวันให้)
	มีคนเปลี่ยนวันระหว่างที่ดูอยู่ = ไม่บันทึกทั้งใบ ให้โหลดใหม่ (ไม่อนุมัติสิ่งที่ยังไม่เห็น)"""
	if not self_service.is_approver():
		frappe.throw(_("ไม่มีสิทธิ์อนุมัติการจองกะ"), frappe.PermissionError)
	items = frappe.parse_json(items) if isinstance(items, str) else items
	me = self_service.employee_of()
	done = []
	for item in items or []:
		item = frappe._dict(item)
		if not frappe.db.exists(DOCTYPE, item.name):
			frappe.throw(_("มีคนยกเลิกการจองระหว่างที่คุณดูอยู่ โหลดหน้านี้ใหม่แล้วตรวจอีกครั้ง"))
		doc = frappe.get_doc(DOCTYPE, item.name, for_update=True)
		if not self_service.can_approve_employee(doc.employee):
			frappe.throw(_("ไม่มีสิทธิ์อนุมัติการจองกะของ {0}").format(doc.employee_name), frappe.PermissionError)
		if me and me.name == doc.employee:
			frappe.throw(_("อนุมัติการจองกะของตัวเองไม่ได้"), frappe.PermissionError)
		if str(getdate(doc.week_start)) != str(name).rsplit(":", 1)[-1]:
			frappe.throw(_("ใบของ {0} ไม่ใช่ของสัปดาห์นี้").format(doc.employee_name))
		if doc.day_off != item.was:
			frappe.throw(_("{0} เปลี่ยนวันระหว่างที่คุณดูอยู่ โหลดหน้านี้ใหม่แล้วตรวจอีกครั้ง").format(doc.employee_name))
		changed = item.day_off != doc.day_off
		if not changed and doc.approval_status == "Approved":
			continue
		if changed:
			if item.day_off not in DAY_OFFSET:
				frappe.throw(_("วันหยุดต้องเป็นเสาร์หรืออาทิตย์"))
			if min(getdate(doc.off_date), off_date_of(doc.week_start, item.day_off)) < getdate():
				frappe.throw(_("วันหยุดของ {0} ผ่านไปแล้ว เปลี่ยนไม่ได้").format(doc.employee_name))
			doc.day_off = item.day_off
		doc.approval_status = "Approved"
		doc.reviewed_by = frappe.session.user
		doc.reviewed_on = now_datetime()
		doc.flags.from_self_service = True
		doc.save(ignore_permissions=True)
		done.append((doc, changed))
	if not done:
		frappe.throw(_("ใบนี้พิจารณาไปแล้ว"))
	for doc, changed in done:
		notify_employee(doc, changed)
	return "Approved"


def notify_employee(doc, changed):
	work = "Sunday" if doc.day_off == "Saturday" else "Saturday"
	text = _("หัวหน้าเปลี่ยนกะให้: มาทำงานวัน{0}ที่ {1}") if changed else _("อนุมัติจองกะแล้ว: มาทำงานวัน{0}ที่ {1}")
	self_advance.notify_users(
		[frappe.db.get_value("Employee", doc.employee, "user_id")],
		doc,
		text.format(DAY_LABEL[work], thai_date(off_date_of(doc.week_start, work))),
	)
