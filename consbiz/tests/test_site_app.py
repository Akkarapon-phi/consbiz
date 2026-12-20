# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

from unittest.mock import patch

import frappe
from frappe.tests import UnitTestCase

from consbiz import site_app


def icons():
	return [
		{"app": "consbiz", "label": "Consbiz"},
		{"app": "consbiz", "label": "ConsERP"},
		{"app": "consbiz", "label": "ConsOffice"},
		{"app": "erpnext", "label": "ConsOffice"},
	]


def labels(sections):
	bootinfo = frappe._dict(desktop_icons=icons())
	fake = {app: (lambda app=app: sections.get(app, [])) for app in ("site", "office", "self")}
	with patch.dict(site_app.APP_SECTIONS, fake):
		site_app.hide_desktop_icons(bootinfo)
	return [(icon["app"], icon["label"]) for icon in bootinfo.desktop_icons]


class TestHideDesktopIcons(UnitTestCase):
	def test_no_sections_hides_app_icons(self):
		self.assertEqual(labels({}), [("consbiz", "Consbiz"), ("erpnext", "ConsOffice")])

	def test_site_only_shows_conserp(self):
		self.assertEqual(
			labels({"site": ["store"]}),
			[("consbiz", "Consbiz"), ("consbiz", "ConsERP"), ("erpnext", "ConsOffice")],
		)

	def test_office_shows_both(self):
		self.assertEqual(len(labels({"office": ["purchase"]})), 4)

	def test_no_icons_is_noop(self):
		bootinfo = frappe._dict()
		site_app.hide_desktop_icons(bootinfo)
		self.assertIsNone(bootinfo.get("desktop_icons"))


class TestSectionsNeedProject(UnitTestCase):
	"""หมวดที่ต้องเลือกโครงการ (หน้างานทุกหมวด + คนงาน) ไม่แสดงเมื่ออ่าน Project ไม่ได้ และ get_projects ไม่ error"""

	def no_project(self, doctype, ptype="read", *args, **kwargs):
		return doctype != "Project"

	def test_hidden_without_project_read(self):
		from consbiz import store_app

		with patch("frappe.has_permission", side_effect=self.no_project):
			self.assertEqual(site_app.site_sections({"bar_cut": True, "receive": True}), [])
			self.assertNotIn("labour", site_app.office_sections())
			self.assertEqual(store_app.get_projects(), [])
