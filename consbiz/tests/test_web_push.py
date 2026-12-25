# Copyright (c) 2026, Siricons and Contributors
# See license.txt

import frappe
from frappe.tests import UnitTestCase

from consbiz import web_push


class TestWebPushEndpointValidation(UnitTestCase):
	def test_accepts_known_push_services(self):
		valid = (
			"https://fcm.googleapis.com/fcm/send/abc123",
			"https://android.googleapis.com/gcm/send/xyz789",
			"https://updates.push.services.mozilla.com/wpush/v2/token",
			"https://push.services.mozilla.com/wpush/v2/token",
			"https://web.push.apple.com/Qxyz123",
			"https://wns2-sg2p.notify.windows.com/w/?token=abc",
			"https://kr.push.samsungosp.com:443/v1/send",
		)
		for endpoint in valid:
			with self.subTest(endpoint=endpoint):
				self.assertTrue(web_push.is_valid_endpoint(endpoint))

	def test_rejects_ssrf_and_invalid_endpoints(self):
		invalid = (
			"",
			None,
			123,
			"http://fcm.googleapis.com/fcm/send/abc",
			"https://localhost/push",
			"https://127.0.0.1/push",
			"https://169.254.169.254/latest/meta-data/",
			"https://10.0.0.1/internal",
			"https://evil.example.com/push",
			"https://fcm.googleapis.com.evil.com/push",
			"https://user:pass@fcm.googleapis.com/fcm/send/abc",
			"https://fcm.googleapis.com:8443/fcm/send/abc",
			"https://fcm.googleapis.com/" + ("a" * 2048),
		)
		for endpoint in invalid:
			with self.subTest(endpoint=endpoint):
				self.assertFalse(web_push.is_valid_endpoint(endpoint))

	def test_each_notification_goes_to_one_app(self):
		"""ผู้ใช้ที่เปิดรับทั้ง ConsERP และแอพพนักงานต้องไม่ได้แจ้งเตือนซ้ำ ไม่มีเครื่องของแอปนั้น = ส่งอีกแอป"""
		both = [frappe._dict(name="a", app="conserp"), frappe._dict(name="b", app="staff"), frappe._dict(name="c", app=None)]
		names = lambda rows: [r.name for r in rows]
		self.assertEqual(names(web_push.only_app(both, "staff")), ["b"])
		self.assertEqual(names(web_push.only_app(both, "conserp")), ["a", "c"])
		self.assertEqual(names(web_push.only_app(both[:1], "staff")), ["a"])
		self.assertEqual(names(web_push.only_app(both)), ["a", "b", "c"])
