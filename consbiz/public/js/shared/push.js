// แจ้งเตือนขึ้นเครื่อง (Web Push, consbiz/web_push.py, ตกลง 2026-11-25): เปิด/ปิดรับต่อเครื่องจากแผงกระดิ่ง (NotificationBell.vue)
// service worker เสิร์ฟจาก server (Service-Worker-Allowed: /conserp/) รับ push → แสดงแจ้งเตือน → แตะ = /conserp/desktop?notif=<Notification Log>
// iPhone/iPad: รับ push ได้เฉพาะแอปที่ "เพิ่มไปยังหน้าจอโฮม" แล้ว (iOS 16.4+) ใน Safari ธรรมดาไม่มี PushManager
import { reactive } from "vue";
import { call, post } from "./api.js";
import { BASE, STAFF } from "./staff.js";

const API = "consbiz.web_push";
const SW_URL = `/api/method/${API}.service_worker`;
// ConsERP กับแอพพนักงานลงทะเบียนแยกกัน (คนละ PWA) server เลือกว่าเรื่องไหนเด้งแอปไหน (web_push.app_for)
const SCOPE = `${BASE}/`;

// status: unsupported (เบราว์เซอร์นี้ไม่รองรับ) / install (iPhone ต้องเพิ่มไปหน้าจอโฮมก่อน) / denied (ผู้ใช้บล็อกไว้ในเครื่อง)
//         off / on / loading
export const push = reactive({ status: "loading", busy: false });

const is_ios = () =>
	/iphone|ipad|ipod/i.test(navigator.userAgent) ||
	(navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
const standalone = () =>
	window.matchMedia?.("(display-mode: standalone)").matches || navigator.standalone === true;

function supported() {
	return (
		"serviceWorker" in navigator &&
		"PushManager" in window &&
		"Notification" in window &&
		window.isSecureContext
	);
}

function key_bytes(b64) {
	const pad = "=".repeat((4 - (b64.length % 4)) % 4);
	const raw = atob((b64 + pad).replace(/-/g, "+").replace(/_/g, "/"));
	return Uint8Array.from(raw, (c) => c.charCodeAt(0));
}

function device_name() {
	const ua = navigator.userAgent;
	const os = /iphone/i.test(ua)
		? "iPhone"
		: /ipad/i.test(ua) || is_ios()
			? "iPad"
			: /android/i.test(ua)
				? "Android"
				: /windows/i.test(ua)
					? "Windows"
					: /mac os/i.test(ua)
						? "Mac"
						: /linux/i.test(ua)
							? "Linux"
							: "อื่นๆ";
	const browser = /edg\//i.test(ua)
		? "Edge"
		: /firefox/i.test(ua)
			? "Firefox"
			: /chrome|crios/i.test(ua)
				? "Chrome"
				: /safari/i.test(ua)
					? "Safari"
					: "";
	return [os, browser, standalone() ? "แอป" : ""].filter(Boolean).join(" · ");
}

async function registration() {
	return navigator.serviceWorker.register(SW_URL, { scope: SCOPE });
}

// คำสั่งของเบราว์เซอร์บางตัวไม่ตอบเลย (เช่น serviceWorker.ready บน Samsung Internet แท็บเล็ต) = ปุ่มค้าง จึงจำกัดเวลา
function within(promise, ms, message) {
	let timer;
	return Promise.race([
		promise,
		new Promise((_, reject) => {
			timer = setTimeout(() => reject(new Error(message)), ms);
		}),
	]).finally(() => clearTimeout(timer));
}

// ลงทะเบียนแล้วรอจน service worker ทำงาน (ใช้ตัวที่ register คืนมา ไม่ใช้ navigator.serviceWorker.ready
// ที่ผูกกับหน้าที่เปิดอยู่และไม่ตอบถ้า worker ติดตั้งไม่ผ่าน)
async function active_registration() {
	const reg = await within(registration(), 15000, "ลงทะเบียนตัวรับแจ้งเตือนไม่สำเร็จ โหลดหน้าใหม่แล้วลองอีกครั้ง");
	if (reg.active) return reg;
	const worker = reg.installing || reg.waiting;
	if (!worker) throw new Error("ตัวรับแจ้งเตือนไม่ทำงาน โหลดหน้าใหม่แล้วลองอีกครั้ง");
	await within(
		new Promise((resolve, reject) => {
			const check = () => {
				if (worker.state === "activated") resolve();
				else if (worker.state === "redundant") reject(new Error("ติดตั้งตัวรับแจ้งเตือนไม่สำเร็จ โหลดหน้าใหม่แล้วลองอีกครั้ง"));
			};
			worker.addEventListener("statechange", check);
			check();
		}),
		15000,
		"ตัวรับแจ้งเตือนเริ่มทำงานไม่ทัน โหลดหน้าใหม่แล้วลองอีกครั้ง"
	);
	return reg;
}

let started = false;
// เรียกครั้งเดียวต่อหน้า (NotificationBell mount): ลงทะเบียน SW + อ่านสถานะของเครื่องนี้
export async function init_push(on_message) {
	if (started) return;
	started = true;
	if (!supported()) {
		push.status = is_ios() && !standalone() ? "install" : "unsupported";
		return;
	}
	navigator.serviceWorker.addEventListener("message", (event) => {
		if (event.data?.type === "consbiz-push") on_message?.(event.data);
	});
	try {
		const reg = await registration();
		await refresh_status(reg);
	} catch {
		push.status = "unsupported";
	}
}

async function refresh_status(reg) {
	if (Notification.permission === "denied") {
		push.status = "denied";
		return;
	}
	const sub = await reg.pushManager.getSubscription();
	if (!sub || Notification.permission !== "granted") {
		push.status = "off";
		return;
	}
	const config = await call(`${API}.get_config`, { endpoint: sub.endpoint });
	push.status = config.subscribed ? "on" : "off";
}

export async function enable_push() {
	push.busy = true;
	try {
		const permission = await Notification.requestPermission();
		if (permission !== "granted") {
			// "default" = เบราว์เซอร์ไม่ถามหรือผู้ใช้ปัดทิ้ง (เช่น Samsung Internet / Chrome แบบเงียบในแอปที่ติดตั้ง) ไม่ใช่บล็อก
			push.status = permission === "denied" ? "denied" : "off";
			push.asked = permission;
			return false;
		}
		const reg = await active_registration();
		const { public_key } = await call(`${API}.get_config`);
		let sub = await reg.pushManager.getSubscription();
		// กุญแจของ server เปลี่ยน (เช่น ย้ายเครื่อง) = สมัครใหม่
		const current = sub?.options?.applicationServerKey;
		if (
			sub &&
			current &&
			btoa(String.fromCharCode(...new Uint8Array(current)))
				.replace(/\+/g, "-")
				.replace(/\//g, "_")
				.replace(/=+$/, "") !== public_key
		) {
			await sub.unsubscribe();
			sub = null;
		}
		sub ||= await within(
			reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: key_bytes(public_key) }),
			20000,
			"ติดต่อบริการแจ้งเตือนของเครื่องไม่ได้ ตรวจอินเทอร์เน็ตแล้วลองใหม่ หรือลองใช้ Chrome"
		);
		await post(`${API}.subscribe`, {
			subscription: JSON.stringify(sub),
			device: device_name(),
			app: STAFF ? "staff" : "conserp",
		});
		push.status = "on";
		return true;
	} finally {
		push.busy = false;
	}
}

export async function disable_push() {
	push.busy = true;
	try {
		const reg = await navigator.serviceWorker.getRegistration(SCOPE);
		const sub = await reg?.pushManager.getSubscription();
		if (sub) {
			await post(`${API}.unsubscribe`, { endpoint: sub.endpoint });
			await sub.unsubscribe();
		}
		push.status = "off";
	} finally {
		push.busy = false;
	}
}

export async function test_push() {
	push.busy = true;
	try {
		return await post(`${API}.send_test`);
	} finally {
		push.busy = false;
	}
}
