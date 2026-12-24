# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from consbiz import web_push

SUB = {
	"endpoint": "https://fcm.googleapis.com/fcm/send/_test-abc",
	"keys": {"p256dh": "BTestKey", "auth": "TestAuth"},
}

IGNORE_TEST_RECORD_DEPENDENCIES = ["User"]


class TestPushSubscription(IntegrationTestCase):
	def setUp(self):
		frappe.db.delete("Push Subscription", {"endpoint": SUB["endpoint"]})
		frappe.set_user("Administrator")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.delete("Push Subscription", {"endpoint": SUB["endpoint"]})

	def test_vapid_keys_are_stable(self):
		first = web_push.vapid_keys()
		self.assertTrue(first[0].startswith("-----BEGIN"))
		self.assertEqual(first, web_push.vapid_keys())

	def test_subscribe_moves_device_to_current_user(self):
		web_push.subscribe(frappe.as_json(SUB), device="Test")
		self.assertTrue(web_push.get_config(SUB["endpoint"])["subscribed"])

		frappe.set_user("Guest")
		self.assertRaises(frappe.PermissionError, web_push.subscribe, frappe.as_json(SUB))
		frappe.set_user("Administrator")

		other = frappe.get_all(
			"User", filters={"name": ("not in", ["Administrator", "Guest"])}, pluck="name", limit=1
		)
		if other:
			frappe.set_user(other[0])
			web_push.subscribe(frappe.as_json(SUB))
			self.assertEqual(frappe.db.count("Push Subscription", {"endpoint": SUB["endpoint"]}), 1)
			self.assertEqual(
				frappe.db.get_value("Push Subscription", {"endpoint": SUB["endpoint"]}, "user"), other[0]
			)

	def test_unsubscribe(self):
		web_push.subscribe(frappe.as_json(SUB))
		web_push.unsubscribe(SUB["endpoint"])
		self.assertFalse(frappe.db.exists("Push Subscription", {"endpoint": SUB["endpoint"]}))

	def test_rejects_non_https_endpoint(self):
		bad = {**SUB, "endpoint": "http://push.example.invalid/x"}
		self.assertRaises(frappe.ValidationError, web_push.subscribe, frappe.as_json(bad))

	def test_gone_endpoint_is_removed(self):
		from pywebpush import WebPushException

		web_push.subscribe(frappe.as_json(SUB))
		response = type("R", (), {"status_code": 410})()
		with patch("pywebpush.webpush", side_effect=WebPushException("gone", response=response)):
			self.assertEqual(web_push.push_to_user("Administrator", {"body": "x"}), 0)
		self.assertFalse(frappe.db.exists("Push Subscription", {"endpoint": SUB["endpoint"]}))

	def test_sent_counts_and_payload(self):
		web_push.subscribe(frappe.as_json(SUB))
		with patch("pywebpush.webpush") as send:
			self.assertEqual(web_push.push_to_user("Administrator", {"body": "สวัสดี"}), 1)
		self.assertIn("สวัสดี", send.call_args.kwargs["data"])
