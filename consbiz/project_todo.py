# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

"""งานที่มอบหมายในโครงการ (Todo, หมวด /conserp/todo) คนละเรื่องกับแผนงานก่อสร้าง ตกลง 2026-12-24

- ผู้รับผิดชอบได้หลายคน ช่วยกันทำงานเดียว (แถวแรก = คนหลัก) รายการย่อยแบบติ๊กคิดเป็น %
- ขั้นตอน: ต้องทำ (Open) → กำลังทำ (Working) → รอตรวจ (To Review) → เสร็จ (Done) หรือส่งกลับแก้ (Working + rework_count)
  ผู้รับกดเสร็จ = ส่งตรวจ ผู้สั่งหรือผู้จัดการโครงการเป็นคนตรวจ ผู้สั่งกดเสร็จเอง = จบเลย (ตัวเองเป็นคนตรวจอยู่แล้ว)
  ส่งแล้วไม่มีคนตรวจ: REVIEW_DAYS วันเตือนผู้สั่ง ESCALATE_DAYS วันแจ้งผู้จัดการโครงการด้วย
- เห็นงาน: ผู้สั่ง ผู้รับผิดชอบ และทุกคนที่อ่านโครงการนั้นได้ (hooks: permission_query_conditions / has_permission)
- แก้ มอบหมายใหม่ ลบ: ผู้สั่ง / ผู้จัดการโครงการ  ติ๊ก เพิ่มรายการย่อย ส่งตรวจ: ผู้รับผิดชอบด้วย  ความเห็น: ทุกคนที่เห็นงาน
- เวลาที่ใช้ = เวลาตามปฏิทินตั้งแต่สั่งจนถึงตอนนี้ หรือจนผ่านการตรวจ (รวมช่วงรอตรวจและวันหยุด)
"""

from html import unescape

import frappe
from frappe import _
from frappe.utils import (
	add_days,
	cint,
	date_diff,
	escape_html,
	get_fullname,
	getdate,
	now_datetime,
	nowdate,
	strip_html,
	time_diff_in_seconds,
)

from consbiz import row_social

DOCTYPE = "Project Todo"
MANAGER_ROLES = {"System Manager", "Projects Manager"}
OPEN_STATUS = ("Open", "Working", "To Review")
LIST_LIMIT = 500
DONE_DAYS = 60
MAX_ITEMS = 100
MAX_ASSIGNEES = 20
REVIEW_DAYS = 2
ESCALATE_DAYS = 5


# ---------------------------------------------------------------- สิทธิ์


def can_read_project(project=None, user=None):
	return bool(frappe.has_permission("Project", "read", project, user=user))


def is_manager(doc, user=None):
	user = user or frappe.session.user
	return bool(MANAGER_ROLES & set(frappe.get_roles(user))) and can_read_project(doc.project, user)


def assignee_users(doc):
	return [r.user for r in doc.assignees]


def can_manage(doc, user=None):
	user = user or frappe.session.user
	return doc.assigned_by == user or is_manager(doc, user)


def can_work(doc, user=None):
	user = user or frappe.session.user
	return user in assignee_users(doc) or can_manage(doc, user)


def has_permission(doc, ptype=None, user=None, **_kwargs):
	"""hooks.has_permission: จำกัดสิทธิ์จาก DocPerm ลงอีกชั้น"""
	user = user or frappe.session.user
	if user == "Administrator" or doc.is_new():
		return True
	if ptype == "delete":
		return can_manage(doc, user)
	if ptype in ("write", "share"):
		return can_work(doc, user)
	return can_work(doc, user) or can_read_project(doc.project, user)


def query_conditions(user=None, **_kwargs):
	"""hooks.permission_query_conditions: ใช้กับ get_list ทุกที่ (แอป ระบบเต็ม ค้นหา)"""
	user = user or frappe.session.user
	if user == "Administrator":
		return ""
	me = frappe.db.escape(user)
	conditions = [
		f"`tabProject Todo`.assigned_by = {me}",
		"exists (select 1 from `tabProject Todo Assignee` a where a.parent = `tabProject Todo`.name"
		f" and a.parenttype = 'Project Todo' and a.`user` = {me})",
	]
	# รายชื่อโครงการอ่านด้วยสิทธิ์ของ session เท่านั้น
	if user == frappe.session.user and can_read_project():
		projects = frappe.get_list("Project", pluck="name", limit_page_length=0)
		if projects:
			conditions.append(f"`tabProject Todo`.project in ({', '.join(frappe.db.escape(p) for p in projects)})")
	return f"({' or '.join(conditions)})"


def is_member():
	"""แสดงหมวดงานไหม: อ่านโครงการได้ หรือเคยมีงานที่ถูกมอบหมาย"""
	return can_read_project() or bool(frappe.db.exists("Project Todo Assignee", {"user": frappe.session.user}))


def load(name, need=None):
	"""เปิดเอกสาร + ตรวจสิทธิ์ need = can_work / can_manage (ล็อกแถวไว้ก่อนแก้: หลายคนติ๊กพร้อมกันได้)"""
	doc = frappe.get_doc(DOCTYPE, name, for_update=bool(need))
	doc.check_permission("read")
	if need and not need(doc):
		frappe.throw(_("คุณไม่มีสิทธิ์แก้งานนี้"), frappe.PermissionError)
	return doc


def save(doc):
	doc.flags.from_app = True
	doc.save(ignore_permissions=True)
	return get_todo(doc.name)


# ---------------------------------------------------------------- อ่าน


def person(user):
	return {"user": user, "name": get_fullname(user) or user} if user else None


def elapsed(doc):
	end = doc.done_on if doc.status == "Done" and doc.done_on else now_datetime()
	return max(0, cint(time_diff_in_seconds(end, doc.assigned_on))) if doc.assigned_on else 0


@frappe.whitelist()
def get_todos(project=None):
	"""งานที่ผู้ใช้เห็นได้ (ค้างทั้งหมด + ที่เสร็จใน DONE_DAYS วัน) หน้าเว็บแบ่งแท็บและกรองเอง"""
	filters = {"project": project} if project else {}
	fields = ["name", "title", "project", "status", "start_date", "due_date", "progress", "rework_count", "assigned_by", "assigned_on", "done_on", "modified"]
	rows = row_social.get_list(
		DOCTYPE,
		filters={**filters, "status": ("in", OPEN_STATUS)},
		fields=fields,
		order_by="creation desc",
		limit_page_length=LIST_LIMIT,
	)
	# ใกล้กำหนดก่อน ไม่มีกำหนดอยู่ท้าย
	rows.sort(key=lambda r: (r.due_date is None, r.due_date or getdate(nowdate())))
	truncated = len(rows) >= LIST_LIMIT
	rows += row_social.get_list(
		DOCTYPE,
		filters={**filters, "status": "Done", "done_on": (">=", add_days(nowdate(), -DONE_DAYS))},
		fields=fields,
		order_by="done_on desc",
		limit_page_length=200,
	)
	names = [r.name for r in rows]
	people, items = {}, {}
	if names:
		for a in frappe.get_all(
			"Project Todo Assignee",
			filters={"parent": ("in", names), "parenttype": DOCTYPE},
			fields=["parent", "user"],
			order_by="idx asc",
		):
			people.setdefault(a.parent, []).append(a.user)
		for i in frappe.get_all(
			"Project Todo Item",
			filters={"parent": ("in", names), "parenttype": DOCTYPE},
			fields=["parent", "done"],
		):
			count = items.setdefault(i.parent, [0, 0])
			count[0] += cint(i.done)
			count[1] += 1
	projects = dict(
		frappe.get_all(
			"Project",
			filters={"name": ("in", list({r.project for r in rows}) or [""])},
			fields=["name", "project_name"],
			as_list=True,
		)
	)
	me = frappe.session.user
	manager = bool(MANAGER_ROLES & set(frappe.get_roles()))
	users = set()
	for row in rows:
		row.assignees = people.get(row.name, [])
		row.items_done, row.items_total = items.get(row.name, [0, 0])
		row.project_name = projects.get(row.project) or row.project
		row.mine = me in row.assignees
		row.by_me = row.assigned_by == me
		row.can_review = row.by_me or manager
		row.elapsed = elapsed(row)
		users.update([row.assigned_by, *row.assignees])
	return {
		"rows": rows,
		"users": {u: get_fullname(u) or u for u in users if u},
		"me": me,
		"today": nowdate(),
		"truncated": truncated,
		"can_create": can_read_project(project),
	}


def my_open(limit=3):
	"""งานที่ได้รับและยังไม่ส่งตรวจ ใกล้กำหนดก่อน (หน้าแรกของพนักงาน) คืน {count, rows}"""
	names = frappe.get_all("Project Todo Assignee", filters={"user": frappe.session.user, "parenttype": DOCTYPE}, pluck="parent")
	rows = frappe.get_all(
		DOCTYPE,
		filters={"name": ("in", names or [""]), "status": ("in", ("Open", "Working"))},
		fields=["name", "title", "status", "due_date", "rework_count"],
	)
	rows.sort(key=lambda r: (r.due_date is None, r.due_date or getdate(nowdate())))
	count, rows = len(rows), rows[:limit]
	for row in rows:
		row.items_total = frappe.db.count("Project Todo Item", {"parent": row.name})
		row.items_done = frappe.db.count("Project Todo Item", {"parent": row.name, "done": 1})
	return {"count": count, "rows": rows}


@frappe.whitelist()
def get_todo(name):
	doc = load(name)
	manage, work = can_manage(doc), can_work(doc)
	locked = doc.status in ("To Review", "Done")
	me = frappe.session.user
	comments = frappe.get_all(
		"Comment",
		filters={"reference_doctype": DOCTYPE, "reference_name": name, "comment_type": ("in", ("Comment", "Info"))},
		fields=["name", "comment_type", "content", "owner", "creation"],
		order_by="creation asc, name asc",
	)
	reference = None
	if doc.reference_name and frappe.has_permission(doc.reference_doctype, "read", doc.reference_name):
		reference = {"doctype": doc.reference_doctype, "name": doc.reference_name}
	rework = [c for c in comments if c.comment_type == "Info" and c.content.startswith(REWORK_PREFIX)]
	return {
		"name": doc.name,
		"title": doc.title,
		"project": doc.project,
		"project_name": frappe.db.get_value("Project", doc.project, "project_name") or doc.project,
		"description": doc.description,
		"status": doc.status,
		"start_date": doc.start_date,
		"due_date": doc.due_date,
		"late_days": max(0, date_diff(nowdate(), doc.due_date)) if doc.due_date and doc.status != "Done" else 0,
		"progress": doc.progress,
		"rework_count": doc.rework_count,
		"rework_note": plain(rework[-1].content)[len(REWORK_PREFIX) :].strip(" :") if rework and doc.rework_count else "",
		"assignees": [person(u) for u in assignee_users(doc)],
		"items": [
			{"name": r.name, "title": r.title, "done": cint(r.done), "done_by": person(r.done_by), "done_on": r.done_on}
			for r in doc.get("items")
		],
		"assigned_by": person(doc.assigned_by),
		"assigned_on": doc.assigned_on,
		"submitted_by": person(doc.submitted_by),
		"submitted_on": doc.submitted_on,
		"reviewed_by": person(doc.reviewed_by),
		"done_on": doc.done_on,
		"elapsed": elapsed(doc),
		"reference": reference,
		"files": frappe.get_all(
			"File",
			filters={"attached_to_doctype": DOCTYPE, "attached_to_name": name},
			fields=["name", "file_name", "file_url", "file_size", "owner"],
			order_by="creation asc",
		),
		"timeline": [
			{
				"name": c.name,
				"type": "comment" if c.comment_type == "Comment" else "event",
				"text": plain(c.content),
				"by": person(c.owner),
				"at": c.creation,
				"mine": c.owner == me,
			}
			for c in comments
		],
		"can": {
			"manage": manage,
			"tick": work and not locked,
			"attach": work,
			"start": work and doc.status == "Open",
			"submit": work and not locked,
			"finish_now": finishes_now(doc),
			"withdraw": work and doc.status == "To Review",
			"review": manage and doc.status == "To Review",
			"reopen": manage and doc.status == "Done",
		},
	}


CALENDAR_LIMIT = 300


def holiday_list_of(company, start, end):
	"""รายการวันหยุดของบริษัท บริษัทยังไม่ได้ตั้ง = ใช้รายการเดียวที่มีในช่วงนั้น (มีหลายรายการ = ไม่เดา)"""
	if company and (name := frappe.get_cached_value("Company", company, "default_holiday_list")):
		return name
	names = frappe.get_all("Holiday List", filters={"from_date": ("<=", end), "to_date": (">=", start)}, pluck="name", limit=2)
	return names[0] if len(names) == 1 else None


@frappe.whitelist()
def get_calendar(start, end, project=None):
	"""เรื่องอื่นที่แสดงในปฏิทินร่วมกับงาน เฉพาะเอกสารที่ผู้ใช้อ่านได้ ไม่เกิน 62 วัน
	คืน [{kind: holiday/leave/delivery, date, title, doctype?, name?}]"""
	start, end = getdate(start), getdate(end)
	if not 0 <= date_diff(end, start) <= 62:
		frappe.throw(_("ช่วงวันที่ไม่ถูกต้อง"))
	out = []
	between = ("between", (start, end))
	scope = {"project": project} if project else {}
	company = (
		frappe.db.get_value("Project", project, "company") if project else None
	) or frappe.defaults.get_user_default("Company")
	holiday_list = holiday_list_of(company, start, end)
	if holiday_list:
		for r in frappe.get_all(
			"Holiday",
			filters={"parent": holiday_list, "holiday_date": between, "weekly_off": 0},
			fields=["holiday_date", "description"],
		):
			out.append({"kind": "holiday", "date": r.holiday_date, "title": plain(r.description)})
	if frappe.has_permission("Purchase Order", "read"):
		for r in frappe.get_list(
			"Purchase Order",
			filters={**scope, "docstatus": 1, "status": ("in", ("To Receive and Bill", "To Receive")), "schedule_date": between},
			fields=["name", "supplier_name", "schedule_date"],
			limit_page_length=CALENDAR_LIMIT,
		):
			out.append({"kind": "delivery", "date": r.schedule_date, "title": r.supplier_name, "doctype": "Purchase Order", "name": r.name})
	# วันลาเป็นของพนักงาน ไม่ผูกโครงการ
	if frappe.has_permission("Leave Application", "read"):
		for r in frappe.get_list(
			"Leave Application",
			filters={"docstatus": 1, "status": "Approved", "from_date": ("<=", end), "to_date": (">=", start)},
			fields=["employee_name", "from_date", "to_date"],
			limit_page_length=CALENDAR_LIMIT,
		):
			day = max(getdate(r.from_date), start)
			while day <= min(getdate(r.to_date), end):
				out.append({"kind": "leave", "date": day, "title": r.employee_name})
				day = getdate(add_days(day, 1))
	return out


@frappe.whitelist()
def get_summary(**_kwargs):
	"""ตัวเลขบนเมนูและ Home: งานของฉันที่ค้าง (เลยกำหนด / วันนี้) และงานที่รอฉันตรวจ (งานที่ฉันสั่ง)"""
	me = frappe.session.user
	names = frappe.get_all("Project Todo Assignee", filters={"user": me, "parenttype": DOCTYPE}, pluck="parent")
	rows = (
		frappe.get_all(
			DOCTYPE, filters={"name": ("in", names), "status": ("in", ("Open", "Working"))}, fields=["due_date"]
		)
		if names
		else []
	)
	today = getdate(nowdate())
	return {
		"mine": len(rows),
		"late": sum(1 for r in rows if r.due_date and getdate(r.due_date) < today),
		"today": sum(1 for r in rows if r.due_date and getdate(r.due_date) == today),
		"review": frappe.db.count(DOCTYPE, {"assigned_by": me, "status": "To Review"}),
	}


@frappe.whitelist()
def get_people(project):
	"""คนที่มอบหมายได้: ผู้ใช้ระบบที่เปิดใช้งาน คนในโครงการ (Project.users) ขึ้นก่อน"""
	frappe.has_permission("Project", "read", project, throw=True)
	members = set(frappe.get_all("Project User", filters={"parent": project, "parenttype": "Project"}, pluck="user"))
	users = frappe.get_all(
		"User",
		filters={"enabled": 1, "user_type": "System User", "name": ("not in", ("Administrator", "Guest"))},
		fields=["name", "full_name"],
		order_by="full_name asc",
	)
	rows = [{"value": u.name, "label": u.full_name or u.name, "member": u.name in members} for u in users]
	return sorted(rows, key=lambda r: not r["member"])


# ---------------------------------------------------------------- แก้


@frappe.whitelist(methods=["POST"])
def save_todo(data, name=None):
	"""สร้าง / แก้งาน (ผู้สั่งหรือผู้จัดการโครงการ) data = title, project, assignees[], start_date, due_date, description, items[{name?, title}], reference_*"""
	data = frappe._dict(frappe.parse_json(data))
	doc = load(name, can_manage) if name else frappe.new_doc(DOCTYPE)
	if name and doc.status == "Done":
		frappe.throw(_("งานนี้เสร็จแล้ว เปิดงานอีกครั้งก่อนแก้"))
	if not data.project:
		frappe.throw(_("กรุณาเลือกโครงการ"))
	if not name or data.project != doc.project:
		frappe.has_permission("Project", "read", data.project, throw=True)
	users = list(dict.fromkeys(data.assignees or []))
	before = [] if doc.is_new() else assignee_users(doc)
	check_assignees([u for u in users if u not in before], len(users))
	old_due = doc.due_date
	doc.update(
		{
			"title": data.title,
			"project": data.project,
			"description": data.description,
			"start_date": data.start_date or None,
			"due_date": data.due_date or None,
		}
	)
	if data.reference_name != doc.reference_name:
		if data.reference_name:
			frappe.has_permission(data.reference_doctype, "read", data.reference_name, throw=True)
		doc.reference_doctype = data.reference_doctype if data.reference_name else None
		doc.reference_name = data.reference_name or None
	doc.set("assignees", [{"user": u} for u in users])
	set_items(doc, data.get("items") or [])
	doc.flags.from_app = True
	if doc.is_new():
		doc.insert(ignore_permissions=True)
		log(doc, _("มอบหมายงาน"))
	else:
		doc.save(ignore_permissions=True)
		if before != users:
			log(doc, _("เปลี่ยนผู้รับผิดชอบเป็น {0}").format(", ".join(get_fullname(u) for u in users)))
		if str(old_due or "") != str(doc.due_date or ""):
			log(doc, _("เปลี่ยนกำหนดเสร็จเป็น {0}").format(thai_due(doc.due_date)))
			notify(doc, [u for u in users if u in before], _("เปลี่ยนกำหนดเสร็จเป็น {0}").format(thai_due(doc.due_date)))
	notify(doc, [u for u in users if u not in before], _("มอบหมายงานให้คุณ"))
	return get_todo(doc.name)


def check_assignees(new, total):
	if total > MAX_ASSIGNEES:
		frappe.throw(_("เลือกผู้รับผิดชอบได้ไม่เกิน {0} คน").format(MAX_ASSIGNEES))
	if not new:
		return
	found = frappe.get_all(
		"User", filters={"name": ("in", new), "enabled": 1, "user_type": "System User"}, pluck="name"
	)
	if set(new) - set(found):
		frappe.throw(_("มอบหมายให้ผู้ใช้นี้ไม่ได้: {0}").format(", ".join(sorted(set(new) - set(found)))))


def set_items(doc, items):
	"""รายการย่อยจากฟอร์ม: แถวเดิม (name) คงสถานะติ๊กไว้"""
	if len(items) > MAX_ITEMS:
		frappe.throw(_("รายการย่อยได้ไม่เกิน {0} รายการ").format(MAX_ITEMS))
	old = {r.name: r for r in doc.get("items")}
	rows = []
	for item in items:
		title = (item.get("title") or "").strip()
		if not title:
			continue
		row = old.get(item.get("name"))
		if row:
			row.title = title
			rows.append(row)
		else:
			rows.append({"title": title})
	doc.set("items", rows)


@frappe.whitelist(methods=["POST"])
def tick(name, item, done):
	doc = load(name, can_work)
	check_unlocked(doc)
	row = next((r for r in doc.get("items") if r.name == item), None)
	if not row:
		frappe.throw(_("ไม่พบรายการย่อยนี้ อาจถูกลบไปแล้ว"))
	row.done = cint(done)
	row.done_by = frappe.session.user if row.done else None
	row.done_on = now_datetime() if row.done else None
	if row.done:
		start(doc)
	return save(doc)


@frappe.whitelist(methods=["POST"])
def add_item(name, title):
	doc = load(name, can_work)
	check_unlocked(doc)
	title = (title or "").strip()
	if not title:
		frappe.throw(_("กรุณาพิมพ์รายการย่อย"))
	if len(doc.get("items")) >= MAX_ITEMS:
		frappe.throw(_("รายการย่อยได้ไม่เกิน {0} รายการ").format(MAX_ITEMS))
	doc.append("items", {"title": title})
	return save(doc)


def check_unlocked(doc):
	if doc.status == "To Review":
		frappe.throw(_("งานนี้กำลังรอตรวจ ดึงกลับมาก่อนจึงแก้ได้"))
	if doc.status == "Done":
		frappe.throw(_("งานนี้เสร็จแล้ว"))


# ---------------------------------------------------------------- ขั้นตอน

REWORK_PREFIX = "ส่งกลับแก้"


def finishes_now(doc):
	"""ผู้สั่งกดเสร็จเอง = จบเลย ไม่ต้องส่งให้ตัวเองตรวจ (ผู้จัดการที่ไม่ได้สั่งยังส่งตรวจตามปกติ)"""
	return doc.assigned_by == frappe.session.user


def start(doc):
	if doc.status == "Open":
		doc.status = "Working"
		doc.started_on = doc.started_on or now_datetime()


# คำสั่ง → (สิทธิ์, สถานะที่กดได้)
ACTIONS = {
	"start": (can_work, ("Open",)),
	"submit": (can_work, ("Open", "Working")),
	"withdraw": (can_work, ("To Review",)),
	"approve": (can_manage, ("To Review",)),
	"rework": (can_manage, ("To Review",)),
	"reopen": (can_manage, ("Done",)),
}


@frappe.whitelist(methods=["POST"])
def set_status(name, action, note=None):
	if action not in ACTIONS:
		frappe.throw(_("ไม่รองรับคำสั่งนี้"))
	need, allowed = ACTIONS[action]
	doc = load(name, need)
	if doc.status not in allowed:
		frappe.throw(_("สถานะของงานเปลี่ยนไปแล้ว โหลดหน้าใหม่แล้วลองอีกครั้ง"))
	note = (note or "").strip()
	me, now = frappe.session.user, now_datetime()
	workers = assignee_users(doc)
	if action == "start":
		start(doc)
		text, targets, subject = _("เริ่มทำ"), [], ""
	elif action == "submit":
		doc.started_on = doc.started_on or now
		doc.submitted_by, doc.submitted_on = me, now
		if finishes_now(doc):
			doc.status, doc.reviewed_by, doc.done_on = "Done", me, now
			text, targets, subject = _("ทำเสร็จแล้ว ปิดงาน"), workers, _("ปิดงานแล้ว")
		else:
			doc.status = "To Review"
			text, subject = _("ส่งตรวจ"), _("ส่งงานให้คุณตรวจ")
			targets = [doc.assigned_by]
	elif action == "withdraw":
		doc.status = "Working"
		text, targets, subject = _("ดึงงานกลับมาทำต่อ"), [doc.assigned_by], _("ดึงงานกลับไปทำต่อ")
	elif action == "approve":
		doc.status, doc.reviewed_by, doc.done_on = "Done", me, now
		text, targets, subject = _("ตรวจแล้ว ผ่าน"), [*workers, doc.assigned_by], _("ตรวจงานแล้ว ผ่าน")
	elif action == "rework":
		if not note:
			frappe.throw(_("กรุณาบอกว่าต้องแก้อะไร"))
		doc.status = "Working"
		doc.rework_count = cint(doc.rework_count) + 1
		text, targets, subject = REWORK_PREFIX, [*workers, doc.assigned_by], _("ส่งงานกลับให้แก้")
	else:
		doc.status, doc.reviewed_by, doc.done_on = "Working", None, None
		text, targets, subject = _("เปิดงานอีกครั้ง"), workers, _("เปิดงานอีกครั้ง")
	if note:
		text = f"{text}: {note}"
	doc.flags.from_app = True
	doc.save(ignore_permissions=True)
	log(doc, text)
	notify(doc, targets, subject)
	return get_todo(doc.name)


@frappe.whitelist(methods=["POST"])
def delete_todo(name):
	load(name, can_manage).delete(ignore_permissions=True)


# ---------------------------------------------------------------- ความเห็น / ไฟล์ / แจ้งเตือน


def plain(content):
	"""ความเห็นที่เก็บเป็น HTML → ข้อความธรรมดา"""
	return unescape(strip_html((content or "").replace("<br>", "\n")))


def log(doc, text):
	doc.add_comment("Info", escape_html(text))


@frappe.whitelist(methods=["POST"])
def add_comment(name, text):
	"""ความเห็น / บันทึกการติดตามงาน: ทุกคนที่เห็นงาน"""
	doc = load(name)
	text = (text or "").strip()
	if not text:
		frappe.throw(_("กรุณาพิมพ์ความเห็น"))
	doc.add_comment("Comment", escape_html(text).replace("\n", "<br>"))
	notify(doc, [doc.assigned_by, *assignee_users(doc)], _("แสดงความเห็น"))
	return get_todo(name)


@frappe.whitelist(methods=["POST"])
def delete_comment(name, comment):
	load(name)
	row = frappe.db.get_value(
		"Comment", comment, ["owner", "reference_doctype", "reference_name", "comment_type"], as_dict=True
	)
	if not row or (row.reference_doctype, row.reference_name, row.comment_type) != (DOCTYPE, name, "Comment"):
		frappe.throw(_("ไม่พบความเห็นนี้"))
	if row.owner != frappe.session.user:
		frappe.throw(_("ลบได้เฉพาะความเห็นของตัวเอง"), frappe.PermissionError)
	frappe.delete_doc("Comment", comment, ignore_permissions=True)
	return get_todo(name)


@frappe.whitelist(methods=["POST"])
def remove_file(name, file):
	doc = load(name)
	row = frappe.db.get_value("File", file, ["owner", "attached_to_doctype", "attached_to_name"], as_dict=True)
	if not row or (row.attached_to_doctype, row.attached_to_name) != (DOCTYPE, name):
		frappe.throw(_("ไม่พบไฟล์นี้"))
	if row.owner != frappe.session.user and not can_manage(doc):
		frappe.throw(_("ลบได้เฉพาะไฟล์ที่ตัวเองแนบ"), frappe.PermissionError)
	frappe.delete_doc("File", file, ignore_permissions=True)


def notify(doc, users, action):
	from consbiz.subcontract import notify_users

	users = list(dict.fromkeys(u for u in users if u and u != "Administrator"))
	if users and action:
		notify_users(
			users, DOCTYPE, doc.name, f"{escape_html(get_fullname(frappe.session.user))} {action}: {escape_html(doc.title)}"
		)


def thai_due(value):
	from consbiz.utils import thai_date

	return thai_date(value) if value else _("ไม่กำหนด")


def remind_due(today=None):
	"""รายวัน (consbiz/reminders.py): งานครบกำหนดวันนี้ = เตือนผู้รับผิดชอบ เลยกำหนด = วันแรก แล้วทุก 7 วัน
	งานที่ส่งตรวจแล้ว = remind_review"""
	from consbiz.reminders import send_alert

	today = getdate(today or nowdate())
	sent = 0
	for row in frappe.get_all(
		DOCTYPE,
		filters={"status": ("in", ("Open", "Working")), "due_date": ("<=", today)},
		fields=["name", "title", "due_date"],
	):
		days = date_diff(today, row.due_date)
		if days and (days - 1) % 7:
			continue
		label = _("เลยกำหนด {0} วัน").format(days) if days else _("ครบกำหนดวันนี้")
		users = frappe.get_all(
			"Project Todo Assignee", filters={"parent": row.name}, pluck="user", order_by="idx asc"
		)
		sent += send_alert(users, DOCTYPE, row.name, f"งาน{label}: {escape_html(row.title)}", today=today)
	return sent + remind_review(today)


def remind_review(today):
	"""ส่งตรวจแล้วไม่มีคนตรวจ: ผู้สั่งทุก REVIEW_DAYS วัน ผู้จัดการโครงการเมื่อครบ ESCALATE_DAYS วัน แล้วทุก 7 วัน
	ผู้สั่งเลิกใช้งานแล้ว = ผู้จัดการโครงการรับแทนตั้งแต่รอบแรก"""
	from consbiz.reminders import active_system_user, send_alert, users_with_role

	rows = frappe.get_all(
		DOCTYPE,
		filters={"status": "To Review", "submitted_on": ("<", add_days(today, 1 - REVIEW_DAYS))},
		fields=["name", "title", "project", "assigned_by", "submitted_on"],
	)
	managers = users_with_role("Projects Manager") if rows else []
	sent = 0
	for row in rows:
		days = date_diff(today, row.submitted_on)
		nudge = days % REVIEW_DAYS == 0
		users = [row.assigned_by] if nudge else []
		escalate = days >= ESCALATE_DAYS and (days - ESCALATE_DAYS) % 7 == 0
		if escalate or (nudge and not active_system_user(row.assigned_by)):
			users += [u for u in managers if can_read_project(row.project, u)]
		if users:
			subject = f"งานรอตรวจมา {days} วันแล้ว: {escape_html(row.title)}"
			sent += send_alert(users, DOCTYPE, row.name, subject, today=today)
	return sent
