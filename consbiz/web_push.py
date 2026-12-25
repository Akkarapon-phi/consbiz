# Copyright (c) 2026, Siricons and contributors
# For license information, please see license.txt

"""แจ้งเตือนขึ้นมือถือ/คอมพิวเตอร์ (Web Push, ตกลง 2026-11-25) ไม่ผ่าน LINE หรือบริการภายนอกที่ต้องสมัคร

- ทุก Notification Log (กระดิ่ง) ที่สร้างให้ผู้ใช้ → ส่ง push ไปทุกเครื่องที่ผู้ใช้นั้นเปิดรับ (hooks: after_insert)
- ผู้ใช้เปิด/ปิดรับต่อเครื่องจากเมนูกระดิ่งในแอป (shared/push.js) เก็บใน Push Subscription
- กุญแจ VAPID สร้างครั้งแรกที่ใช้ เก็บใน site_config.json ของ site (ไม่อยู่ใน git): consbiz_vapid_private / consbiz_vapid_public
- service worker เสิร์ฟจาก /api/method/consbiz.web_push.service_worker (Service-Worker-Allowed: /conserp/)
  แตะแจ้งเตือน = เปิด /conserp/desktop?notif=<Notification Log> แอปเปิดเอกสารนั้นให้ (shared/notifications.js)
- iPhone/iPad: iOS 16.4+ และต้อง "เพิ่มไปยังหน้าจอโฮม" ก่อน (Safari ธรรมดารับ push ไม่ได้)
"""

import base64
import json
from urllib.parse import urlparse

import frappe
from frappe import _
from frappe.utils import now_datetime, strip_html

# endpoint ที่ตอบ 404/410 = เครื่องยกเลิกแล้ว ลบทิ้ง error อื่นนับครั้ง ครบนี้ลบ
MAX_FAILURES = 5
# อีเมลติดต่อของผู้ส่งตามมาตรฐาน VAPID (บริการ push ใช้ติดต่อเมื่อมีปัญหา ไม่ต้องเป็นอีเมลจริงของใคร)
VAPID_SUB = "mailto:push@conserp.invalid"
ALLOWED_PUSH_HOSTS = (
	"fcm.googleapis.com",
	"android.googleapis.com",
	"updates.push.services.mozilla.com",
	"push.services.mozilla.com",
)
ALLOWED_PUSH_HOST_SUFFIXES = (
	".push.apple.com",
	".notify.windows.com",
	".push.samsungosp.com",
)


def is_valid_endpoint(endpoint):
	"""อนุญาตเฉพาะ HTTPS ไปยังผู้ให้บริการ Web Push มาตรฐานของเบราว์เซอร์ (กัน SSRF)"""
	if not isinstance(endpoint, str) or not endpoint or len(endpoint) > 2048:
		return False
	try:
		parsed = urlparse(endpoint)
		port = parsed.port
	except ValueError:
		return False
	host = (parsed.hostname or "").lower().rstrip(".")
	if parsed.scheme != "https" or not host or parsed.username or parsed.password or port not in (None, 443):
		return False
	return host in ALLOWED_PUSH_HOSTS or any(host.endswith(suffix) for suffix in ALLOWED_PUSH_HOST_SUFFIXES)


# ---------------------------------------------------------------- กุญแจ VAPID


def vapid_keys():
	"""(private_pem, public_b64url) สร้างและบันทึกใน site_config ครั้งแรก"""
	conf = frappe.get_site_config()
	private, public = conf.get("consbiz_vapid_private"), conf.get("consbiz_vapid_public")
	if private and public:
		return private, public

	from cryptography.hazmat.primitives import serialization
	from frappe.installer import update_site_config
	from py_vapid import Vapid

	vapid = Vapid()
	vapid.generate_keys()
	private = vapid.private_pem().decode()
	raw = vapid.public_key.public_bytes(
		serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
	)
	public = base64.urlsafe_b64encode(raw).rstrip(b"=").decode()
	update_site_config("consbiz_vapid_private", private)
	update_site_config("consbiz_vapid_public", public)
	frappe.local.conf.consbiz_vapid_private = private
	frappe.local.conf.consbiz_vapid_public = public
	return private, public


# ---------------------------------------------------------------- เปิด/ปิดรับ (เรียกจากแอป)


def check_user():
	if frappe.session.user == "Guest":
		frappe.throw(_("เข้าสู่ระบบก่อน"), frappe.PermissionError)


@frappe.whitelist()
def get_config(endpoint=None):
	"""กุญแจสาธารณะ + เครื่องนี้ (endpoint) เปิดรับอยู่ไหม"""
	check_user()
	subscribed = bool(
		endpoint
		and frappe.db.exists("Push Subscription", {"endpoint": endpoint, "user": frappe.session.user})
	)
	return {"public_key": vapid_keys()[1], "subscribed": subscribed}


@frappe.whitelist(methods=["POST"])
def subscribe(subscription, device=None, app="conserp"):
	"""บันทึกเครื่องนี้ (PushSubscription.toJSON() ของเบราว์เซอร์) เครื่องเดิมเปลี่ยนผู้ใช้ = ย้ายมาเป็นของผู้ใช้นี้"""
	check_user()
	try:
		sub = json.loads(subscription) if isinstance(subscription, str) else subscription
	except (ValueError, TypeError):
		frappe.throw(_("ข้อมูลการเปิดรับแจ้งเตือนไม่ถูกต้อง"))
	if not isinstance(sub, dict):
		frappe.throw(_("ข้อมูลการเปิดรับแจ้งเตือนไม่ถูกต้อง"))
	endpoint = sub.get("endpoint")
	keys = sub.get("keys") or {}
	if not endpoint or not isinstance(keys, dict) or not keys.get("p256dh") or not keys.get("auth"):
		frappe.throw(_("ข้อมูลการเปิดรับแจ้งเตือนไม่ครบ"))
	if not is_valid_endpoint(endpoint):
		frappe.throw(_("ข้อมูลการเปิดรับแจ้งเตือนไม่ถูกต้อง"))
	values = {
		"user": frappe.session.user,
		"device": (device or "")[:140],
		"app": app if app in HOMES else "conserp",
		"p256dh": keys["p256dh"],
		"auth": keys["auth"],
		"failures": 0,
	}
	name = frappe.db.get_value("Push Subscription", {"endpoint": endpoint})
	if name:
		frappe.db.set_value("Push Subscription", name, values)
	else:
		frappe.get_doc({"doctype": "Push Subscription", "endpoint": endpoint, **values}).insert(
			ignore_permissions=True
		)
	return {"subscribed": True}


@frappe.whitelist(methods=["POST"])
def unsubscribe(endpoint):
	check_user()
	for name in frappe.get_all(
		"Push Subscription", filters={"endpoint": endpoint, "user": frappe.session.user}, pluck="name"
	):
		frappe.delete_doc("Push Subscription", name, ignore_permissions=True, force=True)
	return {"subscribed": False}


@frappe.whitelist(methods=["POST"])
def send_test():
	"""ปุ่มทดสอบในเมนูกระดิ่ง: ส่งถึงทุกเครื่องของผู้ใช้นี้ (ไม่สร้างรายการในกระดิ่ง)"""
	check_user()
	sent = push_to_user(
		frappe.session.user,
		{
			"body": _("ทดสอบการแจ้งเตือน: เครื่องนี้รับแจ้งเตือนได้แล้ว"),
			"path": "",
			# แอปที่เปิดอยู่ขึ้น toast ด้วย: ได้ toast แต่ไม่เห็นแจ้งเตือน = เครื่อง/ระบบปฏิบัติการซ่อนไว้
			"test": True,
		},
	)
	if not sent:
		frappe.throw(_("ส่งไม่สำเร็จ ลองปิดแล้วเปิดรับแจ้งเตือนบนเครื่องนี้ใหม่"))
	return {"sent": sent}


# ---------------------------------------------------------------- ส่ง


def on_notification_log(doc, method=None):
	"""hooks: Notification Log after_insert → push (งานเบื้องหลัง) เฉพาะผู้ใช้ที่มีเครื่องเปิดรับ"""
	if not doc.for_user or not frappe.db.exists("Push Subscription", {"user": doc.for_user}):
		return
	frappe.enqueue(
		"consbiz.web_push.send_notification_log",
		queue="short",
		name=doc.name,
		enqueue_after_commit=True,
	)


def send_notification_log(name):
	log = frappe.db.get_value(
		"Notification Log",
		name,
		["for_user", "subject", "document_type", "document_name", "from_user"],
		as_dict=True,
	)
	if not log:
		return
	body = " ".join(strip_html(log.subject or "").split())
	push_to_user(
		log.for_user,
		{
			"body": body[:300],
			"path": f"?notif={name}",
			# แจ้งเตือนของเอกสารเดียวกันแทนที่อันเก่าบนเครื่อง ไม่ซ้อนกันเป็นกอง
			"tag": f"{log.document_type}:{log.document_name}" if log.document_name else name,
			"notif": name,
		},
		app=app_for(log),
	)


# หน้าแรกของแต่ละแอป (PWA แยกกัน ผู้ใช้คนเดียวติดตั้งได้ทั้งสอง)
HOMES = {"conserp": ("ConsERP", "/conserp/desktop"), "staff": ("ConsERP พนักงาน", "/staff/self")}
# เอกสารของพนักงานเอง → ช่องที่บอกว่าเป็นของใคร
OWN_DOCS = ("Leave Application", "Employee Checkin", "Attendance Request", "Employee Advance", "Expense Claim", "Salary Slip", "Weekly Day Off")


def app_for(log):
	"""แอปที่ควรเด้ง: เรื่องของตัวเอง (ใบลา ลงเวลา เบิกเงินของฉัน) = แอพพนักงาน ที่เหลือ = ConsERP"""
	if log.document_type in OWN_DOCS and log.document_name:
		employee = frappe.db.get_value(log.document_type, log.document_name, "employee")
		if employee and frappe.db.get_value("Employee", employee, "user_id") == log.for_user:
			return "staff"
	return "conserp"


def vapid_signer():
	"""กุญแจส่วนตัวเป็น Vapid object (pywebpush อ่าน PEM ที่เป็นข้อความตรงๆ ไม่ได้)"""
	from py_vapid import Vapid

	return Vapid.from_pem(vapid_keys()[0].encode())


def push_to_user(user, payload, app=None):
	"""ส่งไปทุกเครื่องของผู้ใช้ คืนจำนวนเครื่องที่ส่งสำเร็จ
	app = ส่งเฉพาะแอปนั้น (ผู้ใช้ที่เปิดรับทั้งสองแอปไม่ได้แจ้งเตือนซ้ำ) ไม่มีเครื่องของแอปนั้น = ส่งอีกแอป
	error ห้ามบันทึกเป็น traceback (log ของ Frappe เก็บค่าตัวแปร กุญแจจะติดไปด้วย) บันทึกเฉพาะข้อความ"""
	from pywebpush import WebPushException, webpush

	signer = vapid_signer()
	sent = 0
	subs = frappe.get_all(
		"Push Subscription", filters={"user": user}, fields=["name", "endpoint", "p256dh", "auth", "failures", "app"]
	)
	for sub in only_app(subs, app):
		title, home = HOMES[sub.app if sub.app in HOMES else "conserp"]
		data = json.dumps({"title": title, **payload, "url": home + payload.get("path", "")}, ensure_ascii=False)
		if not is_valid_endpoint(sub.endpoint):
			frappe.db.delete("Push Subscription", {"name": sub.name})
			continue
		status = None
		try:
			webpush(
				subscription_info={
					"endpoint": sub.endpoint,
					"keys": {"p256dh": sub.p256dh, "auth": sub.auth},
				},
				data=data,
				vapid_private_key=signer,
				vapid_claims={"sub": VAPID_SUB},
				ttl=24 * 3600,
				timeout=10,
			)
		except WebPushException as e:
			status = getattr(e.response, "status_code", None) or "error"
			error = f"{status}: {str(e)[:300]}"
		except Exception as e:
			status = "error"
			error = f"{type(e).__name__}: {str(e)[:300]}"
		if status is None:
			frappe.db.set_value(
				"Push Subscription",
				sub.name,
				{"last_sent": now_datetime(), "failures": 0},
				update_modified=False,
			)
			sent += 1
		elif status in (404, 410) or sub.failures + 1 >= MAX_FAILURES:
			# เครื่องยกเลิกแล้ว / ส่งไม่ได้ติดกันหลายครั้ง
			frappe.db.delete("Push Subscription", {"name": sub.name})
		else:
			frappe.db.set_value(
				"Push Subscription", sub.name, "failures", sub.failures + 1, update_modified=False
			)
			frappe.log_error("Web push failed", f"{user} {sub.name}\n{error}")
	return sent


def only_app(subs, app=None):
	mine = [s for s in subs if (s.app or "conserp") == app] if app else subs
	return mine or subs


# ---------------------------------------------------------------- service worker


SERVICE_WORKER = """
// ConsERP service worker (consbiz/web_push.py): รับ push แสดงแจ้งเตือน แตะ = เปิดแอปที่หน้าเอกสาร
// และแคชไฟล์ static ของแอป (/assets/consbiz/) เพื่อโหลดเร็วและใช้งานได้เมื่อสัญญาณหน้างานอ่อน (ไม่แคช /api/method/)
const CACHE_NAME = "conserp-static-v1";
const STATIC_PREFIX = "/assets/consbiz/";

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) =>
	event.waitUntil(
		(async () => {
			const keys = await caches.keys();
			await Promise.all(keys.filter((k) => k.startsWith("conserp-static-") && k !== CACHE_NAME).map((k) => caches.delete(k)));
			await self.clients.claim();
		})()
	)
);

self.addEventListener("fetch", (event) => {
	const req = event.request;
	if (req.method !== "GET") return;
	const url = new URL(req.url);
	if (url.origin !== self.location.origin || !url.pathname.startsWith(STATIC_PREFIX)) return;
	event.respondWith(
		(async () => {
			const cache = await caches.open(CACHE_NAME);
			const hit = await cache.match(req);
			if (hit) return hit;
			try {
				const res = await fetch(req);
				if (res && res.ok && res.type === "basic") cache.put(req, res.clone()).catch(() => {});
				return res;
			} catch (err) {
				if (hit) return hit;
				throw err;
			}
		})()
	);
});

self.addEventListener("push", (event) => {
	let data = {};
	try {
		data = event.data ? event.data.json() : {};
	} catch (e) {
		data = { body: event.data ? event.data.text() : "" };
	}
	event.waitUntil(
		(async () => {
			let shown = true;
			await self.registration.showNotification(data.title || "ConsERP", {
				body: data.body || "",
				icon: `/assets/consbiz/site_app/${self.registration.scope.includes("/staff/") ? "hrms" : "erp"}-v2-192.png`,
				// badge = ไอคอนเล็กบนแถบสถานะ Android ใช้แค่รูปร่าง (alpha) จึงต้องเป็นรูปขาวพื้นโปร่งใส ไม่ใช่โลโก้สี่เหลี่ยม
				badge: `/assets/consbiz/site_app/${self.registration.scope.includes("/staff/") ? "hrms" : "erp"}-v2-badge.png`,
				tag: data.tag || undefined,
				renotify: !!data.tag,
				data: { url: data.url || "/conserp/desktop" },
			}).catch(() => (shown = false));
			// แอปที่เปิดอยู่: อัปเดตกระดิ่งทันที ไม่ต้องรอรอบ 60 วินาที
			const list = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
			list.forEach((c) =>
				c.postMessage({ type: "consbiz-push", notif: data.notif || null, test: !!data.test, shown })
			);
		})()
	);
});

self.addEventListener("notificationclick", (event) => {
	event.notification.close();
	const url = new URL(event.notification.data?.url || "/conserp/desktop", self.location.origin).href;
	event.waitUntil(
		(async () => {
			const list = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
			// แต่ละแอป (scope /conserp/ หรือ /staff/) เปิดในหน้าต่างของตัวเอง
			const base = new URL(self.registration.scope).pathname;
			const client = list.find((c) => new URL(c.url).pathname.startsWith(base));
			if (client) {
				await client.focus();
				try {
					return await client.navigate(url);
				} catch (e) {
					// navigate ใช้ไม่ได้กับหน้าที่ SW ไม่ได้ควบคุม: เปิดหน้าต่างใหม่
				}
			}
			return self.clients.openWindow(url);
		})()
	);
});
"""


@frappe.whitelist(allow_guest=True, methods=["GET"])
def service_worker():
	from werkzeug.wrappers import Response

	response = Response(SERVICE_WORKER, mimetype="application/javascript")
	# ลงทะเบียนได้ 2 scope: /conserp/ และ /staff/ (shared/push.js)
	response.headers["Service-Worker-Allowed"] = "/"
	response.headers["Cache-Control"] = "no-cache"
	return response
