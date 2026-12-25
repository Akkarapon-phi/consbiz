# Copyright (c) 2026, Siricons and Contributors
# See license.txt

# แอปสโตร์หน้างาน (store_app.py): รับของตาม PO + ตีกลับ, เบิก, ยืม-คืน

import json

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, nowdate

from consbiz import store_app
from consbiz.consbiz.doctype.retention_receivable.test_retention_receivable import (
	COMPANY,
	SUPPLIER,
	ensure_master,
	setup_retention_masters,
)

PROJECT_NAME = "_Test Store Project"
BUYING_PRICE_LIST = "_Test THB Buying"
ITEM = "_Test Store Item"
ITEM_2 = "_Test Store Item 2"


def setup_store():
	setup_retention_masters()
	ensure_master(
		"Price List",
		BUYING_PRICE_LIST,
		price_list_name=BUYING_PRICE_LIST,
		currency="THB",
		buying=1,
		enabled=1,
	)
	# ผู้จัดทำใบขอซื้อตั้งค่าเริ่มต้นเป็น Signature ของผู้ใช้ (__user)
	if not frappe.db.exists("Signature", frappe.session.user):
		frappe.get_doc(
			{"doctype": "Signature", "user": frappe.session.user, "full_name": frappe.session.user}
		).insert(ignore_permissions=True)
	project = frappe.db.get_value("Project", {"project_name": PROJECT_NAME})
	if not project:
		project = (
			frappe.get_doc(
				{
					"doctype": "Project",
					"project_name": PROJECT_NAME,
					"company": COMPANY,
					"custom_warehouse_name": "_Test Store Site",
				}
			)
			.insert(ignore_permissions=True)
			.name
		)
	group = frappe.db.get_value("Item Group", {"is_group": 0}, "name")
	ensure_master(
		"Item", ITEM, item_code=ITEM, item_name=ITEM, item_group=group, stock_uom="Nos", is_stock_item=1
	)
	ensure_master(
		"Item", ITEM_2, item_code=ITEM_2, item_name=ITEM_2, item_group=group, stock_uom="Nos", is_stock_item=1
	)
	return project


def make_po(project, qty=10):
	po = frappe.new_doc("Purchase Order")
	po.update(
		{
			"company": COMPANY,
			"supplier": SUPPLIER,
			"transaction_date": nowdate(),
			"schedule_date": add_days(nowdate(), 3),
			"project": project,
			# สกุลเงินบริษัทเทสต์ (THB) ไซต์ที่ตั้งค่าเริ่มต้นเป็น INR จะได้ PO สกุลอื่นที่ทำใบแจ้งหนี้ต่อไม่ได้
			"currency": "THB",
			"conversion_rate": 1,
			"buying_price_list": BUYING_PRICE_LIST,
		}
	)
	po.append(
		"items",
		{
			"item_code": ITEM,
			"qty": qty,
			"rate": 100,
			"schedule_date": add_days(nowdate(), 3),
			"project": project,
			"warehouse": store_app.project_warehouse(project),
		},
	)
	po.insert()
	po.submit()
	return po


class IntegrationTestStoreApp(IntegrationTestCase):
	def setUp(self):
		self.project = setup_store()

	def test_hhmm(self):
		self.assertEqual(store_app.hhmm("1:09:46.845421"), "01:09")
		self.assertEqual(store_app.hhmm("13:05:00"), "13:05")
		self.assertEqual(store_app.hhmm(None), "")

	def test_receive_with_rejection(self):
		po = make_po(self.project)
		pending = store_app.get_pending_receipts(self.project)
		self.assertIn(po.name, [p["name"] for p in pending])

		row = store_app.get_receipt_source("Purchase Order", po.name)["items"][0]
		self.assertEqual(row["pending"], 10)

		# รับ + ตีกลับ เกินยอดค้าง
		self.assertRaises(
			frappe.ValidationError,
			store_app.submit_receipt,
			"Purchase Order",
			po.name,
			json.dumps([{"row": row["row"], "qty": 9, "rejected_qty": 2}]),
			project=self.project,
		)

		result = store_app.submit_receipt(
			"Purchase Order",
			po.name,
			json.dumps([{"row": row["row"], "qty": 6, "rejected_qty": 1, "reason": "ชำรุด"}]),
			project=self.project,
			delivery_note="DN-1",
		)
		self.assertEqual(result["doctype"], "Purchase Receipt")
		receipt = store_app.get_receipt("Purchase Receipt", result["name"])
		self.assertEqual(receipt["delivery_note"], "DN-1")
		self.assertEqual((receipt["items"][0]["qty"], receipt["items"][0]["rejected_qty"]), (6, 1))
		self.assertEqual(
			frappe.db.get_value("Purchase Receipt Item", {"parent": result["name"]}, "warehouse"),
			store_app.project_warehouse(self.project),
		)
		# ตีกลับไม่รับเข้า: ยอดยังค้างที่ PO
		self.assertEqual(store_app.get_receipt_source("Purchase Order", po.name)["items"][0]["pending"], 4)

		# ตีกลับทั้งหมด: ไม่มีใบรับ บันทึกเป็น Comment ที่ PO
		result = store_app.submit_receipt(
			"Purchase Order",
			po.name,
			json.dumps([{"row": row["row"], "qty": 0, "rejected_qty": 4, "reason": "ไม่ตรงสเปก"}]),
			project=self.project,
		)
		self.assertTrue(result["rejected_only"])
		self.assertTrue(
			frappe.db.exists(
				"Comment",
				{"reference_doctype": "Purchase Order", "reference_name": po.name, "comment_type": "Comment"},
			)
		)

		# เบิกจากคลังของโครงการ
		stock = {i["item_code"]: i for i in store_app.get_stock(self.project)["items"]}
		self.assertEqual(stock[ITEM]["balance"], 6)
		issue = store_app.submit_issue(
			self.project, json.dumps([{"item_code": ITEM, "qty": 2}]), issued_to="ผรม. ก"
		)
		self.assertIn(issue["name"], [h["name"] for h in store_app.get_issue_history(self.project)])
		stock = {i["item_code"]: i for i in store_app.get_stock(self.project)["items"]}
		self.assertEqual(stock[ITEM]["balance"], 4)

	def test_issue_needs_items(self):
		self.assertRaises(frappe.ValidationError, store_app.submit_issue, self.project, json.dumps([]))

	def test_summary_counts_today_and_late(self):
		before = store_app.get_summary(self.project)
		po = make_po(self.project)
		today = store_app.get_summary(self.project)
		self.assertEqual(today["pending_count"], before["pending_count"] + 1)
		# กำหนดส่งอีก 3 วัน = ยังไม่นับว่าวันนี้หรือเลยกำหนด
		self.assertEqual((today["due_today"], today["late_count"]), (before["due_today"], before["late_count"]))
		for days, field in ((0, "due_today"), (-2, "late_count")):
			date = add_days(nowdate(), days)
			frappe.db.set_value("Purchase Order", po.name, "schedule_date", date)
			frappe.db.set_value("Purchase Order Item", {"parent": po.name}, "schedule_date", date)
			self.assertEqual(store_app.get_summary(self.project)[field], before[field] + 1)

	def test_tool_items(self):
		# กลุ่มที่ชื่อมีคำว่าเครื่องมือ = เครื่องมือ (วัสดุทั่วไปไม่นับ)
		group = "_Test เครื่องมือช่าง"
		ensure_master("Item Group", group, item_group_name=group, parent_item_group="All Item Groups")
		tool = "_Test Store Drill"
		ensure_master("Item", tool, item_code=tool, item_name=tool, item_group=group, stock_uom="Nos", is_stock_item=1)
		self.assertEqual(store_app.tool_items([ITEM, tool]), {tool})
		self.assertEqual(store_app.tool_items([]), set())

	def test_quick_create_supplier(self):
		name = f"_Test แพลนท์ {frappe.generate_hash(length=6)}"
		created = store_app.quick_create_supplier(self.project, f"  {name} ", tax_id="0105555000001")
		self.assertEqual(created["label"], name)
		self.assertFalse(created["existing"])
		self.assertEqual(frappe.db.get_value("Supplier", created["value"], "tax_id"), "0105555000001")
		self.assertTrue(
			frappe.db.exists(
				"Comment",
				{"reference_doctype": "Supplier", "reference_name": created["value"], "comment_type": "Comment"},
			)
		)

		# ชื่อเดิม (ช่องว่างต่างกัน) = คืนผู้ขายเดิม ไม่สร้างซ้ำ
		again = store_app.quick_create_supplier(self.project, name.replace(" ", "  "))
		self.assertEqual(again["value"], created["value"])
		self.assertTrue(again["existing"])
		self.assertEqual(frappe.db.count("Supplier", {"supplier_name": name}), 1)

		self.assertRaises(frappe.ValidationError, store_app.quick_create_supplier, self.project, " ")
		self.assertRaises(
			frappe.ValidationError, store_app.quick_create_supplier, self.project, f"{name} 2", tax_id="123"
		)

	def test_get_projects_includes_project_abbreviation(self):
		project = frappe.get_doc(
			{
				"doctype": "Project",
				"project_name": frappe.generate_hash(length=10),
				"company": COMPANY,
				"custom_abbr": "TST",
				"status": "Open",
			}
		).insert(ignore_permissions=True)

		row = next(p for p in store_app.get_projects() if p.name == project.name)

		self.assertEqual(row.custom_abbr, "TST")
