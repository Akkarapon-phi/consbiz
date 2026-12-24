# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

# รายงานประจำวัน: กรอกงานที่ทำได้หลายงานในตารางเดียว เลือกงานด้วย WBS ของ Construction Management
# Submit แล้วสร้าง Construction Progress Entry (source = Daily Report) 1 รายการต่อแถว
# Cancel แล้วลบรายการเหล่านั้น ยอดรวมในแผนงานและ S-Curve จริงอัปเดตตาม
# ปริมาณสะสมของแต่ละงาน (ทุกแหล่งรวมกัน) ต้องไม่เกินปริมาณใน BOQ ส่วนที่เกินให้ทำ Variation Order แล้วลงในงาน (งานเพิ่ม)
# สร้างจาก Daily Request ได้ 1 ฉบับต่อคำขอ: Submit แล้วคำขอเป็น Completed, Cancel แล้วกลับเป็น Approved

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt, get_time, getdate

from consbiz.consbiz.doctype.construction_management.construction_management import (
	PROGRESS_ENTRY,
	TOLERANCE,
	actual_progress_at,
	target_progress,
	update_actual_progress,
	validate_task_progress,
)
from consbiz.consbiz.doctype.daily_work_detail.daily_work_detail import wbs_with_details

# รายการตั้งต้นของตาราง Manpower / Equipment ในเอกสารใหม่ (แถวที่ไม่กรอกจำนวนถูกลบตอนบันทึก)
DEFAULT_LABOUR = ("วิศวกร", "โฟร์แมน", "หัวหน้าคนงาน", "คนงาน")
DEFAULT_EQUIPMENT = (
	"รถขุด (แบ็คโฮ)",
	"รถบรรทุก",
	"รถเครน",
	"รถบดอัด",
	"เครื่องจี้คอนกรีต",
	"เครื่องตัด-ดัดเหล็ก",
	"เครื่องปั่นไฟ",
)


# สภาพอากาศที่ต้องระบุช่วงเวลา (ตรงกับ ReportForm.vue RAINY_WEATHER)
RAINY_WEATHER = ("ฝนตก", "ฝนตกหนัก", "พายุ")


class DailyReport(Document):
	def validate(self):
		self.validate_daily_request()
		remove_empty_resources(self)
		tasks = get_leaf_tasks(self.construction_management)
		previous = get_task_totals(self.construction_management, exclude_report=self.name)
		self.flags.wbs_with_details = wbs_with_details(self)
		seen = set()
		for row in self.items:
			task = tasks.get((row.wbs or "").strip())
			if not task:
				frappe.throw(
					_("แถว {0}: ไม่พบงาน WBS {1} ใน {2} (เลือกได้เฉพาะงานย่อย ไม่ใช่หัวข้อกลุ่ม)").format(
						row.idx, row.wbs, self.construction_management
					)
				)
			check_reportable(row, task)
			if task.name in seen:
				frappe.throw(_("แถว {0}: งาน {1} ซ้ำกับแถวอื่น").format(row.idx, row.wbs))
			seen.add(task.name)
			self.set_row(row, task, previous.get(task.name, (0, 0)), tasks)
		self.total_amount = sum(flt(row.amount) for row in self.items)
		self.validate_photos()
		self.validate_weather_periods()
		self.set_progress()

	def validate_weather_periods(self):
		"""สภาพอากาศ: เลือกฝนตก/ฝนตกหนัก/พายุ = ระบุช่วงเวลาที่ตก (หลายช่วงได้) อย่างอื่น = ไม่มีช่วงเวลา
		ผลกระทบ: ติ๊กว่ามีผลกระทบต่องาน = ต้องระบุชั่วโมงที่หยุดงานทั้งวัน (ใช้ประกอบขอขยายระยะเวลา) ไม่ติ๊ก = ล้างค่า"""
		rows = []
		if self.weather in RAINY_WEATHER:
			rows = [row for row in self.weather_periods if row.start_time or row.end_time]
		for idx, row in enumerate(rows, 1):
			row.idx = idx
			row.condition = self.weather
			if row.start_time and row.end_time and get_time(row.end_time) <= get_time(row.start_time):
				frappe.throw(_("ช่วงฝนตกที่ {0}: เวลาจบต้องหลังเวลาเริ่ม").format(idx))
		self.weather_periods = rows
		if cint(self.has_weather_impact):
			hours = flt(self.weather_lost_hours)
			if hours <= 0 or hours > 24:
				frappe.throw(_("มีผลกระทบจากสภาพอากาศ: ระบุชั่วโมงที่หยุดงาน (มากกว่า 0 ไม่เกิน 24 ชั่วโมง)"))
		else:
			self.weather_lost_hours = 0  # weather_impact (ข้อความเดิม) คงไว้ ไม่ล้าง

	def validate_photos(self):
		"""รูปถ่าย: wbs ว่าง = รูปรวมของวัน ไม่ว่างต้องเป็นงานที่อยู่ในรายงานนี้ และตรวจงานย่อย (details)"""
		from consbiz.consbiz.doctype.daily_work_detail.daily_work_detail import validate_details

		wbs_of_items = {(row.wbs or "").strip() for row in self.items}
		self.photos = [row for row in self.photos if row.image]
		for idx, row in enumerate(self.photos, 1):
			row.idx = idx
			row.wbs = (row.wbs or "").strip() or None
			if row.wbs and row.wbs not in wbs_of_items:
				frappe.throw(_("รูปที่ {0}: งาน WBS {1} ไม่อยู่ในรายงานนี้").format(idx, row.wbs))
		validate_details(self)

	def before_insert(self):
		# Amend: daily_request เป็น no_copy (Duplicate ไม่ติดไป) แต่ฉบับแก้ไขต้องอ้างคำขอเดิม
		if self.amended_from and not self.daily_request:
			self.daily_request = frappe.db.get_value("Daily Report", self.amended_from, "daily_request")

	def set_progress(self):
		"""% ความคืบหน้าโครงการจากรายงานนี้ % สะสม ณ สิ้นวันที่รายงาน และเร็ว-ช้ากว่าแผน (Baseline)"""
		cm = frappe.get_doc("Construction Management", self.construction_management)
		self.today_progress, self.cumulative_progress = actual_progress_at(
			cm, self.date, self.items, exclude_report=self.name
		)
		self.baseline_progress, self.plan_basis = target_progress(cm, self.date)
		self.progress_variance = self.cumulative_progress - self.baseline_progress

	def validate_daily_request(self):
		"""คำขออนุมัติที่อ้างถึงต้องอนุมัติแล้ว เป็นแผนงานเดียวกัน และยังไม่มีรายงานฉบับอื่น (ที่ไม่ได้ยกเลิก)"""
		if not self.daily_request:
			return
		request = frappe.db.get_value(
			"Daily Request", self.daily_request, ["docstatus", "construction_management"], as_dict=True
		)
		if not request or request.docstatus != 1:
			frappe.throw(_("Daily Request {0} ยังไม่ได้รับอนุมัติ").format(self.daily_request))
		if request.construction_management != self.construction_management:
			frappe.throw(
				_("Daily Request {0} เป็นของแผนงาน {1}").format(
					self.daily_request, request.construction_management
				)
			)
		other = frappe.db.get_value(
			"Daily Report",
			{"daily_request": self.daily_request, "docstatus": ("<", 2), "name": ("!=", self.name)},
		)
		if other:
			frappe.throw(
				_("Daily Request {0} มี Daily Report แล้ว: {1}").format(
					self.daily_request, frappe.utils.get_link_to_form("Daily Report", other)
				)
			)

	def set_request_status(self, status):
		if self.daily_request:
			frappe.db.set_value("Daily Request", self.daily_request, "status", status)

	def set_row(self, row, task, previous, tasks):
		row.task = task.name
		row.wbs = task.wbs
		row.item_name = task.item_name
		row.group_path = task.group_path
		row.uom = task.uom
		row.boq_qty = flt(task.quantity)
		row.previous_qty, row.previous_percent = previous
		fit_to_remaining(row)

		# งานที่มีปริมาณ: qty เป็นหลัก (กรอก % มาอย่างเดียวก็แปลงเป็น qty ให้) งานเหมา: ใช้ %
		if row.boq_qty > 0:
			if flt(row.qty):
				row.percent = flt(row.qty) / row.boq_qty * 100
			else:
				row.percent = flt(row.percent)
				row.qty = row.percent * row.boq_qty / 100
			row.remaining_qty = flt(row.boq_qty - flt(row.previous_qty) - flt(row.qty), 6)
		else:
			row.qty = 0
			row.remaining_qty = 0

		# มูลค่าตาม % ของมูลค่างาน (งานเหมาไม่มีปริมาณก็คิดได้)
		row.rate = flt(task.rate)
		row.amount = flt(task.amount) * flt(row.percent) / 100

		# 0 ได้เฉพาะงานที่มีงานย่อย: Submit แล้วยังสร้าง Progress Entry 0% ไว้เป็นวันเริ่มงานจริง
		if flt(row.percent) < 0 or (
			flt(row.percent) == 0 and row.wbs not in (self.flags.wbs_with_details or ())
		):
			frappe.throw(_("แถว {0} ({1}): กรอกปริมาณหรือ % ที่ทำได้").format(row.idx, row.wbs))
		if flt(row.previous_percent) + flt(row.percent) > 100 + TOLERANCE:
			if row.boq_qty > 0:
				message = _("ทำไปแล้ว {0} + วันนี้ {1} = {2} เกินปริมาณ BOQ {3} {4}").format(
					flt(row.previous_qty, 2),
					flt(row.qty, 2),
					flt(flt(row.previous_qty) + flt(row.qty), 2),
					flt(row.boq_qty, 2),
					row.uom or "",
				)
			else:
				message = _("ทำไปแล้ว {0}% + วันนี้ {1}% เกิน 100%").format(
					flt(row.previous_percent, 2), flt(row.percent, 2)
				)
			frappe.throw(
				_("แถว {0} งาน {1} {2}: {3}").format(row.idx, row.wbs, row.item_name, message)
				+ over_quantity_hint(task, tasks)
			)

	def on_submit(self):
		for row in self.items:
			entry = frappe.new_doc(PROGRESS_ENTRY)
			entry.update(
				{
					"construction_management": self.construction_management,
					"task": row.task,
					"date": self.date,
					"qty": row.qty,
					"percent": row.percent,
					"source": "Daily Report",
					"reference_doctype": self.doctype,
					"reference_name": self.name,
				}
			)
			entry.flags.skip_totals = True
			entry.insert(ignore_permissions=True)
		validate_task_progress(self.construction_management, [row.task for row in self.items])
		update_actual_progress(self.construction_management)
		self.set_request_status("Completed")

	def on_cancel(self):
		for name in frappe.get_all(
			PROGRESS_ENTRY,
			filters={"reference_doctype": self.doctype, "reference_name": self.name},
			pluck="name",
		):
			entry = frappe.get_doc(PROGRESS_ENTRY, name)
			entry.flags.skip_totals = True
			entry.flags.from_reference = True
			entry.delete(ignore_permissions=True)
		update_actual_progress(self.construction_management)
		self.set_request_status("Approved")


def fit_to_remaining(row):
	"""จอแสดงทศนิยมตาม precision (เช่น 2 ตำแหน่ง) คงเหลือจริง 0.5488 แสดงเป็น 0.55
	ผู้ใช้กรอกตามที่เห็นแล้วเกินไม่ถึงครึ่งหน่วยของทศนิยมที่แสดง = ทำครบพอดี ปรับเป็นคงเหลือจริง
	(ต้องตรงกับ consbiz.fit_to_remaining ใน public/js/utils.js)"""
	if flt(row.boq_qty) > 0 and flt(row.qty):
		field, total, previous = "qty", flt(row.boq_qty), flt(row.previous_qty)
	elif flt(row.boq_qty) <= 0 and flt(row.percent):
		field, total, previous = "percent", 100, flt(row.previous_percent)
	else:
		return
	over = previous + flt(row.get(field)) - total
	if 0 < over < 0.5 / 10 ** cint(row.precision(field) or 3):
		row.set(field, total - previous)


def over_quantity_hint(task, tasks):
	"""คำแนะนำต่อท้าย error ปริมาณเกิน: ส่วนที่เกินของงานเดิมให้ลงในงานเพิ่ม (VO) ที่อ้างงานนั้น"""
	if task.is_variation:
		return ""
	variations = [t.wbs for t in tasks.values() if t.source_wbs == task.wbs]
	if variations:
		return "<br>" + _("ส่วนที่เกินให้ลงในงานเพิ่ม {0}").format(", ".join(variations))
	return "<br>" + _("ถ้าเป็นงานเพิ่ม ให้ทำ Variation Order (งานลด-งานเพิ่ม) แล้วลงส่วนที่เกินในงานเพิ่มนั้น")


def remove_empty_resources(doc):
	"""ตัดแถว Manpower / Equipment ที่ไม่ได้กรอกจำนวน (แถวตั้งต้นที่ไม่ได้ใช้)"""
	doc.labour = [row for row in doc.labour if cint(row.qty) > 0]
	doc.equipment = [row for row in doc.equipment if cint(row.qty) > 0 or flt(row.hours) > 0]
	for table in (doc.labour, doc.equipment):
		for idx, row in enumerate(table, 1):
			row.idx = idx
	ensure_resource_masters(doc)


RESOURCE_MASTERS = (("labour", "role", "Labour Role", "role_name"), ("equipment", "equipment", "Equipment Type", "equipment_name"))


def ensure_resource_masters(doc):
	"""ชื่อตำแหน่ง/เครื่องจักรที่พิมพ์เพิ่มในรายงาน -> สร้างเป็นข้อมูลหลักให้อัตโนมัติ (ครั้งต่อไปเลือกจากรายการ)
	ใช้ ignore_permissions เพราะผู้เขียนรายงานหน้างานไม่จำเป็นต้องมีสิทธิ์แก้ข้อมูลหลัก"""
	for table, field, master, name_field in RESOURCE_MASTERS:
		for row in doc.get(table):
			value = (row.get(field) or "").strip()
			row.set(field, value)
			if value and not frappe.db.exists(master, value):
				frappe.get_doc({"doctype": master, name_field: value}).insert(ignore_permissions=True)


def default_resource_names(master, name_field, fallback):
	"""รายการที่ติ๊ก "แสดงในรายงานใหม่" ตามลำดับ ถ้ายังไม่มีข้อมูลหลักเลยใช้ค่ามาตรฐานในโค้ด"""
	if not frappe.db.count(master):
		return list(fallback)
	return frappe.get_all(
		master,
		filters={"is_default": 1, "disabled": 0},
		order_by="sort_order asc, creation asc",
		pluck=name_field,
	)


@frappe.whitelist()
def get_default_resources(doctype, construction_management=None):
	"""รายชื่อตั้งต้นของ Manpower / Equipment: รายการจากเอกสารล่าสุดของแผนงานเดียวกัน (ไม่เอาจำนวน)
	ตามด้วยรายการมาตรฐานที่ยังไม่มี ผู้ใช้กรอกแค่จำนวน"""
	if doctype not in ("Daily Report", "Daily Request"):
		frappe.throw(_("ไม่รองรับ {0}").format(doctype))
	labour, equipment = [], []
	last = construction_management and frappe.get_all(
		doctype,
		filters={"construction_management": construction_management, "docstatus": ("<", 2)},
		order_by="date desc, creation desc",
		limit=1,
		pluck="name",
	)
	if last:
		last = frappe.get_doc(doctype, last[0])
		last.check_permission("read")
		labour = [row.role for row in last.labour]
		equipment = [row.equipment for row in last.equipment]
	return {
		"labour": labour
		+ [r for r in default_resource_names("Labour Role", "role_name", DEFAULT_LABOUR) if r not in labour],
		"equipment": equipment
		+ [e for e in default_resource_names("Equipment Type", "equipment_name", DEFAULT_EQUIPMENT) if e not in equipment],
	}


def get_leaf_tasks(construction_management):
	"""งานย่อยของแผน จับคู่ด้วย WBS พร้อม group_path = หัวข้อหลักที่งานนั้นอยู่
	เช่น 1.1.1 ได้ 1 งานเตรียมการ > 1.1 งานสำนักงานสนาม"""
	rows = frappe.get_all(
		"Construction Management Task",
		filters={"parent": construction_management, "parenttype": "Construction Management"},
		fields=[
			"name",
			"wbs",
			"item_name",
			"uom",
			"quantity",
			"rate",
			"amount",
			"weight",
			"start_date",
			"end_date",
			"is_group",
			"indent",
			"is_variation",
			"source_wbs",
			"contract_quantity",
			"boq_detail",
		],
		order_by="idx",
	)
	leaves = {}
	groups = []  # หัวข้อที่ครอบแถวปัจจุบัน เรียงจากบนลงล่าง
	for row in rows:
		while groups and groups[-1].indent >= row.indent:
			groups.pop()
		if row.is_group:
			groups.append(row)
			continue
		row.group_path = " > ".join(f"{g.wbs} {g.item_name}" for g in groups)
		leaves[row.wbs] = row
	return leaves


def is_planning_task(task):
	"""งานที่เพิ่มในแผนเอง (ไม่มาจาก BOQ / VO มูลค่า 0) ไม่นับ % หน้างานไม่ต้องรายงาน ผู้วางแผนอัปเดตในหน้าแก้แผน"""
	return not task.boq_detail and not task.is_variation and not flt(task.amount)


def check_reportable(row, task):
	if is_planning_task(task):
		frappe.throw(_("แถว {0}: งาน {1} เป็นงานวางแผน ไม่ต้องลงในรายงาน").format(row.idx, row.wbs))


def get_task_totals(construction_management, exclude_report=None):
	"""ยอดสะสม (qty, %) ของแต่ละงานจากทุกแหล่ง ไม่นับรายการของ Daily Report ฉบับที่ระบุ"""
	entry = frappe.qb.DocType(PROGRESS_ENTRY)
	query = (
		frappe.qb.from_(entry)
		.select(
			entry.task,
			frappe.query_builder.functions.Sum(entry.qty),
			frappe.query_builder.functions.Sum(entry.percent),
		)
		.where(entry.construction_management == construction_management)
		.groupby(entry.task)
	)
	if exclude_report:
		query = query.where((entry.reference_name.isnull()) | (entry.reference_name != exclude_report))
	return {task: (flt(qty), flt(percent)) for task, qty, percent in query.run()}


@frappe.whitelist()
def get_tasks(construction_management, date=None, report=None):
	"""งานย่อยสำหรับเลือกในตาราง พร้อมยอดสะสมและว่าอยู่ในช่วงแผนของวันที่ date หรือไม่"""
	frappe.get_doc("Construction Management", construction_management).check_permission("read")
	day = getdate(date) if date else None
	totals = get_task_totals(construction_management, exclude_report=report)
	tasks = []
	for task in get_leaf_tasks(construction_management).values():
		if is_planning_task(task):
			continue
		previous_qty, previous_percent = totals.get(task.name, (0, 0))
		tasks.append(
			{
				**task,
				"previous_qty": previous_qty,
				"previous_percent": previous_percent,
				"in_plan": bool(
					day and task.start_date and getdate(task.start_date) <= day <= getdate(task.end_date)
				),
			}
		)
	return tasks


@frappe.whitelist()
def get_same_day_documents(construction_management, date, exclude=None):
	"""Daily Report / Daily Request อื่นของแผนงานเดียวกันวันเดียวกัน (ไม่นับที่ยกเลิก)
	สร้างได้หลายฉบับต่อวัน (แบ่งกันลงหลายคน) ฟอร์มใช้เตือนว่าวันนี้มีใครสร้างอะไรไปแล้ว"""
	result = {}
	if not construction_management or not date:
		return result
	for doctype in ("Daily Report", "Daily Request"):
		if not frappe.has_permission(doctype, "read"):
			continue
		rows = frappe.get_all(
			doctype,
			filters={
				"construction_management": construction_management,
				"date": date,
				"docstatus": ("<", 2),
				"name": ("!=", exclude or ""),
			},
			fields=["name", "docstatus", "owner"],
			order_by="creation asc",
		)
		for row in rows:
			row.owner_name = frappe.utils.get_fullname(row.owner)
		result[doctype] = rows
	return result
