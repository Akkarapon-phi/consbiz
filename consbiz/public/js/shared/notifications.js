// การแจ้งเตือนของผู้ใช้ (Notification Log ของ Frappe ชุดเดียวกับกระดิ่งในระบบเต็ม) ใช้ร่วมทุกหน้า: TopBar สร้างใหม่ทุกครั้งที่เปลี่ยนหน้า
// ใช้ POST เพราะ get_notification_logs ตั้ง http_cache ไว้ (GET ได้ค่าเก่าหลังกดอ่าน)
import { reactive } from "vue";
import { boot, call, desk_url, go, post, state } from "./api.js";
import { app } from "./app.js";
import { STAFF } from "./staff.js";
import { DOC_KINDS, open_doc } from "./docs/kinds.js";

const API = "frappe.desk.doctype.notification_log.notification_log";
const REFRESH_INTERVAL = 60000;

export const notifications = reactive({ items: [], loaded: false });

export async function refresh_notifications() {
	try {
		const message = await post(`${API}.get_notification_logs`, { limit: 30 });
		notifications.items = message.notification_logs || [];
	} catch {
		// ไม่ใช่งานหลักของหน้า: ไม่แจ้ง error รอรอบถัดไป
	}
	notifications.loaded = true;
}

// แตะแจ้งเตือนที่เด้งขึ้นเครื่อง (Web Push) = /conserp/desktop?notif=<Notification Log>: อ่านแล้วเปิดเอกสาร
// อ่าน ?notif= ตอนโหลดโมดูล เพราะ router ของแอปเขียน URL ใหม่ (ตัด query) ก่อน TopBar/กระดิ่ง mount
const PUSH_NOTIF = new URLSearchParams(window.location.search).get("notif");
async function open_from_push() {
	const name = PUSH_NOTIF;
	if (!name) return;
	const params = new URLSearchParams(window.location.search);
	if (params.has("notif")) {
		params.delete("notif");
		const query = params.toString();
		history.replaceState(history.state, "", window.location.pathname + (query ? `?${query}` : ""));
	}
	try {
		const log = await call("frappe.client.get_value", {
			doctype: "Notification Log",
			filters: name,
			fieldname: JSON.stringify(["document_type", "document_name", "link", "read"]),
		});
		if (!log) return;
		if (!log.read) post(`${API}.mark_as_read`, { docname: name }).catch(() => {});
		if (log.link) window.location.href = log.link;
		else if (log.document_type && log.document_name) open_document(log.document_type, log.document_name);
	} catch {
		// แจ้งเตือนถูกลบ/ไม่ใช่ของผู้ใช้นี้: อยู่หน้าแรก
	}
}

let started = false;
export function start_notifications() {
	if (started) return;
	started = true;
	open_from_push();
	refresh_notifications();
	setInterval(() => !document.hidden && refresh_notifications(), REFRESH_INTERVAL);
	document.addEventListener("visibilitychange", () => !document.hidden && refresh_notifications());
}

export function mark_read(item) {
	if (item.read) return;
	item.read = 1;
	post(`${API}.mark_as_read`, { docname: item.name }).catch(() => {});
}

export function mark_all_read() {
	notifications.items.forEach((item) => (item.read = 1));
	post(`${API}.mark_all_as_read`).catch(() => {});
}

// เอกสารนอก DOC_KINDS ที่มีหน้าในแอป: args เรียงตาม params ของหน้านั้นใน ROUTES (ใส่ name ต่อท้าย)
// project = หน้าผูกกับโครงการ ต้องสลับไปโครงการของเอกสารก่อน (ตรงกับ PROJECT_PAGE_DOCTYPES ใน site_app.py)
const APP_PAGES = {
	"Project Todo": { section: "todo", view: "todo-item", args: {} },
	"Daily Report": { section: "work", view: "report-view", args: { kind: "dr" }, project: true },
	"Daily Request": { section: "work", view: "report-view", args: { kind: "drq" }, project: true },
	"Inspection Request": { section: "work", view: "site-doc", args: { kind: "inspection" }, project: true },
	"Punch List": { section: "work", view: "site-doc", args: { kind: "punch" }, project: true },
	"Concrete Usage": { section: "work", view: "concrete-form", args: {}, project: true },
	"Variation Order": { section: "pm", view: "pm-doc", args: { kind: "vo" }, project: true },
	"Extension of Time": { section: "pm", view: "pm-doc", args: { kind: "eot" }, project: true },
	"Equipment Borrowing": { section: "store", view: "borrow-detail", args: {}, project: true },
	"Purchase Receipt": { section: "store", view: "receipt", args: { doctype: "Purchase Receipt" } },
	BOQ: { section: "boq", view: "boq-form", args: {} },
	// ใบเบิกงวด ผรม.: เจ้าหน้าที่ = หมวด ผรม. ของออฟฟิศ / ผู้รับเหมา (คนนอก) = แอป /contractor
	"Subcontract Claim": [
		{ section: "subcontract", view: "claim", args: {} },
		{ section: "contractor", view: "contractor-claim", args: {} },
	],
	"Subcontract Variation": { section: "subcontract", view: "variation", args: {} },
	"Letter In": { section: "saraban", view: "saraban-doc", args: { kind: "letters-in" } },
	// งาน HR: ผู้อนุมัติ = โมดูลอนุมัติ (เปิดใบนั้น) ไม่มีสิทธิ์ = หน้าของตัวเองใน Self Service (หน้าแรกที่เข้าหมวดได้)
	"Employee Checkin": [
		{ section: "approve", view: "approve", args: {} },
		{ section: "self", view: "checkin", args: {}, no_name: true },
	],
	"Leave Application": [
		{ section: "approve", view: "approve", args: {} },
		{ section: "self", view: "leave", args: {}, name_as: "action" },
	],
	"Weekly Day Off": [
		{ section: "approve", view: "approve", args: {} },
		{ section: "self", view: "dayoff", args: {}, no_name: true },
	],
	// แจ้งมาทำงาน (self_home): เจ้าของเปิดภาพรวม (ปฏิทิน)
	"Attendance Request": [
		{ section: "approve", view: "approve", args: {} },
		{ section: "self", view: "checkin", args: {}, no_name: true },
	],
	"Employee Advance": [
		{ section: "approve", view: "approve", args: {} },
		{ section: "self", view: "advances", args: { action: "advance" } },
	],
	"Expense Claim": [
		{ section: "approve", view: "approve", args: {} },
		{ section: "self", view: "advances", args: { action: "claim" } },
	],
};

// เปิดเอกสารจากการแจ้งเตือน: ในแอปถ้ามีหน้าและผู้ใช้เข้าหมวดนั้นได้ ที่เหลือเปิดระบบเต็มในแท็บใหม่
export async function open_document(doctype, name) {
	const kind = Object.keys(DOC_KINDS).find((key) => DOC_KINDS[key].doctype === doctype);
	if (kind) return open_doc(kind, name);

	// หลายหน้า = หน้าแรกที่ผู้ใช้เข้าหมวดนั้นได้
	// แอปที่ไม่มี boot.modules (แอปผู้รับเหมา) = เฉพาะหมวดของแอปนี้
	const modules = boot.modules || (boot.sections || []).map((section) => ({ section }));
	const can_open = (p) => modules.some((m) => m.section === p.section);
	const pages = [APP_PAGES[doctype]].flat().filter(Boolean);
	// แอพพนักงาน: หน้าของตัวเองก่อน (ผู้อนุมัติเปิดหน้าอนุมัติใน ConsERP)
	const page = (STAFF && pages.find((p) => can_open(p) && app.routes[p.view])) || pages.find(can_open);
	if (!page) {
		window.open(desk_url(doctype, name), "_blank", "noopener");
		return;
	}
	let project = null;
	if (page.project) {
		project = await call("consbiz.site_app.get_doc_project", { doctype, name }).catch(() => null);
		// หลัง await เบราว์เซอร์มือถือบล็อก window.open จึงเปลี่ยนหน้าเดิม
		if (!project) {
			window.location.href = desk_url(doctype, name);
			return;
		}
	}
	const args = page.no_name ? { ...page.args } : { ...page.args, [page.name_as || "name"]: name };
	if (app.routes[page.view] && (!project || state.project?.name === project)) {
		go(page.view, args);
		return;
	}
	// คนละกลุ่มแอป หรือคนละโครงการ: โหลดหน้าใหม่ (AppShell เลือกโครงการจาก ?project=)
	// หมวดที่ไม่ได้อยู่ในแอปนี้อยู่ใน ConsERP เสมอ (แอพพนักงานมี base เป็น /staff)
	const path = [app.routes[page.view] ? app.base : "/conserp", page.section, page.view, ...Object.values(args).map(encodeURIComponent)].join("/");
	window.location.href = project ? `${path}?project=${encodeURIComponent(project)}` : path;
}
