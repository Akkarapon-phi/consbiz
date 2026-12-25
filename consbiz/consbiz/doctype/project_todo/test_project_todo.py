# Copyright (c) 2026, Siricons and Contributors
# See license.txt

import json
from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, now_datetime, nowdate

from consbiz import project_todo as todo

EXTRA_TEST_RECORD_DEPENDENCIES = []
IGNORE_TEST_RECORD_DEPENDENCIES = ["Project", "User", "DocType"]


def make_user(name, *roles):
	email = f"todo-{name}@example.com"
	if not frappe.db.exists("User", email):
		frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": f"todo {name}", "send_welcome_email": 0, "user_type": "System User"}
		).insert(ignore_permissions=True)
	user = frappe.get_doc("User", email)
	# ต้องมี role ที่เข้าระบบเต็มได้ ไม่งั้น Frappe เปลี่ยนเป็น Website User
	user.add_roles(*(roles or ("Stock User",)))
	return email


class IntegrationTestProjectTodo(IntegrationTestCase):
	def setUp(self):
		self.addCleanup(frappe.set_user, "Administrator")
		self.boss = make_user("boss", "Projects User")
		self.member = make_user("member", "Projects User")
		self.worker = make_user("worker")
		self.helper = make_user("helper")
		self.outsider = make_user("outsider")
		name = "Todo Test Project"
		self.project = frappe.db.get_value("Project", {"project_name": name}) or (
			frappe.get_doc(
				{"doctype": "Project", "project_name": name, "company": frappe.db.get_value("Company", {}, "name")}
			)
			.insert(ignore_permissions=True)
			.name
		)

	def make(self, by=None, **data):
		frappe.set_user(by or self.boss)
		values = {"title": "ตามเหล็กล็อต 2", "project": self.project, "assignees": [self.worker, self.helper]}
		return todo.save_todo(json.dumps({**values, **data}, default=str))

	def test_checklist_progress(self):
		doc = self.make(items=[{"title": "โทร"}, {"title": "ขอวันส่ง"}, {"title": "แจ้งโฟร์แมน"}, {"title": " "}])
		self.assertEqual((doc["status"], doc["progress"], len(doc["items"])), ("Open", 0, 3))
		frappe.set_user(self.helper)
		doc = todo.tick(doc["name"], doc["items"][0]["name"], 1)
		self.assertEqual((doc["status"], round(doc["progress"])), ("Working", 33))
		self.assertEqual(doc["items"][0]["done_by"]["user"], self.helper)
		doc = todo.add_item(doc["name"], "ถ่ายรูป")
		self.assertEqual(doc["progress"], 25)
		# แก้จากฟอร์ม: แถวเดิมยังติ๊กอยู่
		frappe.set_user(self.boss)
		items = [{"name": i["name"], "title": i["title"]} for i in doc["items"][:2]]
		doc = self.make_edit(doc, items=items)
		self.assertEqual([i["done"] for i in doc["items"]], [1, 0])

	def make_edit(self, doc, **data):
		values = {
			"title": doc["title"],
			"project": doc["project"],
			"assignees": [a["user"] for a in doc["assignees"]],
			"items": [{"name": i["name"], "title": i["title"]} for i in doc["items"]],
			"due_date": doc["due_date"],
		}
		return todo.save_todo(json.dumps({**values, **data}, default=str), doc["name"])

	def test_done_needs_review(self):
		name = self.make()["name"]
		frappe.set_user(self.worker)
		doc = todo.set_status(name, "submit")
		self.assertEqual(doc["status"], "To Review")
		self.assertFalse(doc["can"]["review"])
		with self.assertRaises(frappe.PermissionError):
			todo.set_status(name, "approve")
		with self.assertRaises(frappe.ValidationError):
			todo.add_item(name, "x")

		frappe.set_user(self.boss)
		self.assertEqual(todo.get_summary()["review"], 1)
		with self.assertRaises(frappe.ValidationError):
			todo.set_status(name, "rework")
		doc = todo.set_status(name, "rework", "ขาดใบรับรอง A & B")
		self.assertEqual((doc["status"], doc["rework_count"], doc["rework_note"]), ("Working", 1, "ขาดใบรับรอง A & B"))

		frappe.set_user(self.helper)
		todo.set_status(name, "submit")
		frappe.set_user(self.boss)
		doc = todo.set_status(name, "approve")
		self.assertEqual((doc["status"], doc["progress"]), ("Done", 100))
		self.assertTrue(doc["done_on"])
		with self.assertRaises(frappe.ValidationError):
			todo.set_status(name, "approve")
		self.assertEqual(todo.set_status(name, "reopen")["status"], "Working")

	def test_own_work_finishes_without_review(self):
		doc = self.make(assignees=[self.boss])
		self.assertTrue(doc["can"]["finish_now"])
		self.assertEqual(todo.set_status(doc["name"], "submit")["status"], "Done")

	def test_assigner_finishes_without_review(self):
		name = self.make()["name"]
		frappe.set_user(self.worker)
		self.assertFalse(todo.get_todo(name)["can"]["finish_now"])
		frappe.set_user(self.boss)
		with patch.object(todo, "notify") as notify:
			doc = todo.set_status(name, "submit")
		self.assertEqual((doc["status"], doc["reviewed_by"]["user"]), ("Done", self.boss))
		self.assertEqual(notify.call_args.args[1], [self.worker, self.helper])

	def test_review_reminder(self):
		manager = make_user("manager", "Projects Manager")
		name = self.make()["name"]
		frappe.set_user(self.worker)
		todo.set_status(name, "submit")
		frappe.set_user("Administrator")

		def reminded(days):
			calls = {}
			with patch("consbiz.reminders.send_alert", side_effect=lambda users, dt, dn, *a, **k: calls.update({dn: users}) or 1):
				todo.remind_due(add_days(nowdate(), days))
			users = calls.get(name, [])
			return self.boss in users, manager in users

		self.assertEqual([reminded(d) for d in (0, 1, 2, 3, 4)], [(False, False), (False, False), (True, False), (False, False), (True, False)])
		self.assertEqual([reminded(d) for d in (5, 6, 12)], [(False, True), (True, False), (True, True)])
		frappe.db.set_value("User", self.boss, "enabled", 0)
		self.addCleanup(frappe.db.set_value, "User", self.boss, "enabled", 1)
		self.assertTrue(reminded(2)[1])

	def test_elapsed_time(self):
		name = self.make()["name"]
		frappe.db.set_value(todo.DOCTYPE, name, "assigned_on", add_days(now_datetime(), -3))
		self.assertAlmostEqual(todo.get_todo(name)["elapsed"], 3 * 86400, delta=60)

	def test_who_sees_what(self):
		name = self.make()["name"]
		names = lambda: [r.name for r in todo.get_todos()["rows"]]
		# ผู้รับผิดชอบที่อ่านโครงการไม่ได้ยังเห็นงานของตัวเอง
		frappe.set_user(self.worker)
		self.assertIn(name, names())
		self.assertTrue(todo.is_member())
		# คนในโครงการเห็นและคอมเมนต์ได้ แต่แก้ไม่ได้
		frappe.set_user(self.member)
		self.assertIn(name, names())
		self.assertEqual(todo.add_comment(name, "โทรตามแล้ว")["timeline"][-1]["text"], "โทรตามแล้ว")
		with self.assertRaises(frappe.PermissionError):
			todo.set_status(name, "submit")
		with self.assertRaises(frappe.PermissionError):
			todo.delete_todo(name)
		frappe.set_user(self.outsider)
		self.assertNotIn(name, names())
		with self.assertRaises(frappe.PermissionError):
			todo.get_todo(name)
		with self.assertRaises(frappe.PermissionError):
			self.make(by=self.outsider)

	def test_review_cannot_be_skipped(self):
		name = self.make()["name"]
		frappe.set_user(self.worker)
		doc = frappe.get_doc(todo.DOCTYPE, name)
		doc.status = "Done"
		with self.assertRaises(frappe.PermissionError):
			doc.save()

	def test_comment_owner(self):
		name = self.make()["name"]
		frappe.set_user(self.worker)
		comment = todo.add_comment(name, "<b>รอของ</b>\nพรุ่งนี้")["timeline"][-1]
		self.assertEqual(comment["text"], "<b>รอของ</b>\nพรุ่งนี้")
		frappe.set_user(self.boss)
		with self.assertRaises(frappe.PermissionError):
			todo.delete_comment(name, comment["name"])
		frappe.set_user(self.worker)
		self.assertNotIn(comment["name"], [c["name"] for c in todo.delete_comment(name, comment["name"])["timeline"]])

	def test_bad_input(self):
		for data in ({"title": " "}, {"assignees": []}, {"assignees": ["Guest"]}, {"project": None}):
			with self.assertRaises(frappe.ValidationError):
				self.make(**data)

	def test_start_after_due(self):
		doc = self.make(start_date=nowdate(), due_date=add_days(nowdate(), 2))
		self.assertEqual(str(doc["start_date"]), nowdate())
		with self.assertRaises(frappe.ValidationError):
			self.make(start_date=add_days(nowdate(), 3), due_date=nowdate())

	def test_calendar_range(self):
		frappe.set_user(self.outsider)
		self.assertIsInstance(todo.get_calendar(nowdate(), add_days(nowdate(), 41)), list)
		with self.assertRaises(frappe.ValidationError):
			todo.get_calendar(nowdate(), add_days(nowdate(), 400))

	def test_my_open(self):
		late = self.make(due_date=add_days(nowdate(), -900), items=[{"title": "a"}, {"title": "b"}])
		done = self.make()["name"]
		frappe.set_user(self.worker)
		todo.set_status(done, "submit")
		mine = todo.my_open(limit=200)
		row = next(r for r in mine["rows"] if r.name == late["name"])
		self.assertEqual((mine["rows"][0].name, row.items_total, row.items_done), (late["name"], 2, 0))
		self.assertNotIn(done, [r.name for r in mine["rows"]])
		frappe.set_user(self.outsider)
		self.assertEqual(todo.my_open(), {"count": 0, "rows": []})

	def test_summary(self):
		frappe.set_user(self.worker)
		before = todo.get_summary()
		self.make(due_date=add_days(nowdate(), -2))
		self.make(due_date=nowdate())
		self.make()
		frappe.set_user(self.worker)
		after = todo.get_summary()
		self.assertEqual([after[k] - before[k] for k in ("mine", "late", "today")], [3, 1, 1])
