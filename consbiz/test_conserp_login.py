# Copyright (c) 2026, Siricons and Contributors
# See license.txt

# หน้าเข้าสู่ระบบในแอป (www/conserp_login.py): ปลายทางหลัง login ต้องเป็น path ในเว็บนี้เท่านั้น

from frappe.tests import IntegrationTestCase

from consbiz.www.conserp_login import DEFAULT_HOME, STAFF_HOME, safe_target


class TestConserpLogin(IntegrationTestCase):
	def test_keeps_local_paths(self):
		self.assertEqual(safe_target("/conserp/purchase"), "/conserp/purchase")
		self.assertEqual(safe_target("/conserp/purchase/buy-doc/po/PO-1"), "/conserp/purchase/buy-doc/po/PO-1")
		self.assertEqual(safe_target("/conserp/desktop?notif=abc"), "/conserp/desktop?notif=abc")

	def test_rejects_other_destinations(self):
		for target in (
			None,
			"",
			"https://evil.example",
			"//evil.example",
			"/\\evil.example",
			"/conserp\\x",
			"evil.example",
			"/conserp/\nx",
		):
			self.assertEqual(safe_target(target), DEFAULT_HOME, target)

	def test_staff_app_has_its_own_home(self):
		self.assertEqual(safe_target(None, STAFF_HOME), STAFF_HOME)
		self.assertEqual(safe_target("/staff/self/leave", STAFF_HOME), "/staff/self/leave")
		self.assertEqual(safe_target("//evil.example", STAFF_HOME), STAFF_HOME)
		self.assertEqual(safe_target("/staff/login", STAFF_HOME), STAFF_HOME)

	def test_never_loops_back_to_login(self):
		for target in ("/login", "/login?redirect-to=/x", "/conserp/login", "/conserp/login/"):
			self.assertEqual(safe_target(target), DEFAULT_HOME, target)
