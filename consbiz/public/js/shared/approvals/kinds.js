// ชนิดเอกสารที่อนุมัติได้ + โมดูลเจ้าของ (ตรงกับ KINDS / MODULES ใน consbiz/approvals.py)
// โมดูลอนุมัติ (/conserp/approve) เป็นแค่ที่รวม: แต่ละโมดูลอนุมัติในหน้าของตัวเองได้ด้วย ApprovalSheet.vue ชุดเดียวกัน
// ชนิดใหม่: เพิ่มที่ KINDS (+ module) และ to_item / ReviewBody ถ้าแสดงต่างจากเดิม
import { go, thai_date, today } from "../api.js";
import { week_text } from "./dayoff.js";
import { open_doc } from "../docs/kinds.js";
import { advance_status, claim_status, TYPE } from "./status.js";

// method = API อนุมัติของชนิดนั้น reason = ชื่อช่องเหตุผลของ API
// flow = เอกสารที่ใช้ขั้นส่งอนุมัติ/ลงนามของ consbiz/doc_approval.py (อนุมัติ / ส่งกลับแก้ไข) do = ชื่อปุ่ม decline = ไม่อนุมัติแบบปิดเลยได้ด้วย
// open = เปิดเอกสารเต็มใบ ชนิดที่มี open ใช้รายละเอียดจาก consbiz/approval_detail.py
const flow = { flow: true, back: "ส่งกลับแก้ไข" };
export const KINDS = {
	leave: { label: "ใบลา", tone: "teal", icon: "calendar", module: "hr", method: "consbiz.approvals.review_leave", reason: "reason" },
	checkin: { label: "ลงเวลา", tone: "amber", icon: "clock", module: "hr", method: "consbiz.self_service.review_checkin", reason: "note" },
	attendance: { label: "แจ้งมาทำงาน", tone: "blue", icon: "user", module: "hr", method: "consbiz.self_home.review_attendance_request", reason: "reason" },
	// จองกะ (consbiz/day_off.py): 1 แถว = ทั้งทีมของ 1 สัปดาห์ ไม่มีปุ่มไม่อนุมัติ (เปลี่ยนวันให้แทน)
	dayoff: { label: "จองกะ", tone: "teal", icon: "sun", module: "hr", method: "consbiz.day_off.review", no_reject: true },
	advance: { label: "ใบเบิก", tone: "green", icon: "calculator", module: "hr", method: "consbiz.self_advance.review_advance", reason: "reason" },
	claim: { label: "เคลียร์/สำรองจ่าย", tone: "violet", icon: "wallet", module: "hr", method: "consbiz.self_advance.review_claim", reason: "reason" },
	// เบิกล่วงหน้าคนงานรายวัน (consbiz/labour.py) อนุมัติ = ส่งให้บัญชีจ่าย ไม่มีปุ่มจ่ายในกล่องอนุมัติ
	labour_advance: { label: "เบิกคนงาน", tone: "amber", icon: "hardhat", module: "labour", method: "consbiz.labour.review_advance", reason: "reason" },
	mr: { label: "ใบขอซื้อ", tone: "teal", icon: "clipboard", module: "purchase", ...flow, do: "อนุมัติ", decline: true, open: (name) => open_doc("mr", name) },
	po: { label: "ใบสั่งซื้อ", tone: "blue", icon: "cart", module: "purchase", ...flow, do: "ลงนาม", open: (name) => open_doc("po", name) },
	pi: { label: "ใบแจ้งหนี้ซื้อ", tone: "violet", icon: "file", module: "purchase", ...flow, do: "ลงนาม", open: (name) => open_doc("pi", name) },
	sc_claim: { label: "ใบเบิกงวดผู้รับเหมา", tone: "amber", icon: "receive", module: "subcontract", ...flow, do: "อนุมัติ", open: (name) => go("claim", { name }) },
	sc_variation: { label: "ใบงานเพิ่มผู้รับเหมา", tone: "violet", icon: "plus", module: "subcontract", ...flow, do: "อนุมัติ", open: (name) => go("variation", { name }) },
	letter: { label: "หนังสือเข้า", tone: "blue", icon: "mail", module: "saraban", method: "consbiz.saraban.decide", reason: "remark", open: (name) => go("saraban-doc", { kind: "letters-in", name }) },
};
export const kinds_of = (module) => Object.keys(KINDS).filter((k) => !module || KINDS[k].module === module);

// เหตุผลของ Attendance Request (HRMS) → ข้อความ (ตรงกับ REQUEST_REASONS ใน consbiz/self_home.py)
export const REQUEST_REASON = { "On Duty": "มาทำงาน / นอกสถานที่", "Work From Home": "ทำงานที่บ้าน" };

const DONE = {
	Approved: { label: "อนุมัติ", tone: "green" },
	Rejected: { label: "ไม่อนุมัติ", tone: "rose" },
};

export const time_of = (value) => String(value || "").slice(11, 16);
export const days = (value) => {
	const n = Number(value) || 0;
	return Number.isInteger(n) ? String(n) : n.toFixed(1);
};
export function leave_range(row) {
	const from = thai_date(row.from_date, { year: true });
	const text = row.from_date === row.to_date ? from : `${from} – ${thai_date(row.to_date, { year: true })}`;
	return row.half_day ? `${text} (ครึ่งวัน)` : text;
}
// ช่วงวันที่ของเอกสาร (ใช้หาคนในโครงการที่ลาชนวัน)
export function context_dates(item) {
	if (item.kind === "leave" || item.kind === "attendance") return [item.row.from_date, item.row.to_date];
	if (item.kind === "checkin") return [String(item.row.time).slice(0, 10), String(item.row.time).slice(0, 10)];
	return [undefined, undefined];
}

// จำนวนวันที่รอ (นับจากวันที่ส่ง)
const days_since = (value) => (value ? Math.max(0, Math.floor((new Date(`${today()}T00:00`) - new Date(`${String(value).slice(0, 10)}T00:00`)) / 864e5)) : 0);
export const LATE_DAYS = 3; // รอเกินนี้ = สีแดง
export const age_text = (age) => (age ? `รอ ${age} วัน` : "วันนี้");

// แปลงแต่ละชนิดเป็นรายการรูปแบบเดียวกัน history = รายการที่พิจารณาแล้ว (มีป้ายผล)
// head = เรื่องอะไร who = ใครส่ง age = รอมากี่วัน title/sub = แบบเดิม (รายการบนมือถือแบบเดิม, ApprovalSheet)
export function to_item(kind, row, history = false) {
	const item = base_item(kind, row, history);
	item.who = row.employee_name || row.party || (kind === "dayoff" ? row.project_name : "");
	item.head ??= row.summary || item.title;
	item.age = days_since({ checkin: row.time, attendance: row.creation, labour_advance: row.requested_on }[kind] || row.sent_on || row.posting_date || item.date);
	return item;
}
function base_item(kind, row, history) {
	// ref = เลขที่เอกสารที่แสดง
	const item = { kind, row, key: `${kind}:${row.name}`, ref: row.name, amount: null, status: null };
	if (kind === "leave") {
		const type = /^ลา/.test(row.leave_type) ? row.leave_type : `ลา${row.leave_type}`;
		Object.assign(item, { title: type, head: `${type} ${days(row.total_leave_days)} วัน`, sub: `${leave_range(row)} · ${days(row.total_leave_days)} วัน`, date: row.from_date });
		if (history) item.status = DONE[row.status];
	} else if (kind === "checkin") {
		Object.assign(item, {
			title: row.manual ? "แจ้งลืมลงเวลาออก" : "ลงเวลานอกพื้นที่",
			sub: `${row.log_type === "IN" ? "เข้า" : "ออก"} ${thai_date(row.time)} ${time_of(row.time)} น.`,
			date: row.time,
		});
		if (history) item.status = DONE[row.approval];
	} else if (kind === "attendance") {
		Object.assign(item, { title: REQUEST_REASON[row.reason] || "แจ้งมาทำงาน", sub: leave_range(row), date: row.from_date });
		if (history) item.status = DONE[row.approval];
	} else if (kind === "dayoff") {
		Object.assign(item, { title: "จองกะ", head: week_text(row), sub: `${week_text(row)} · ${row.project_name}`, date: history ? row.reviewed_on : row.sent_on, ref: "" });
		if (history) item.status = DONE.Approved;
	} else if (kind === "advance") {
		Object.assign(item, { title: TYPE[row.advance_type], head: row.purpose, sub: row.purpose, amount: row.advance_amount, date: row.posting_date });
		item.status = history ? advance_status(row) : row.over_limit ? { label: "เกินวงเงิน", tone: "violet" } : null;
	} else if (kind === "labour_advance") {
		Object.assign(item, {
			title: `เบิกล่วงหน้า ${row.worker_name}`,
			head: row.reason,
			sub: [row.project_name, row.reason].filter(Boolean).join(" · "),
			amount: row.amount,
			date: history ? row.reviewed_on : row.requested_on,
		});
		if (history) item.status = { label: row.status_label, tone: row.status_tone };
	} else if (kind === "letter") {
		Object.assign(item, { title: KINDS.letter.label, head: row.title, sub: row.document_no || row.name, date: history ? row.approve_date : row.date });
		if (history) item.status = row.status === "อนุมัติ" ? DONE.Approved : DONE.Rejected;
	} else if (KINDS[kind].flow) {
		Object.assign(item, {
			title: `${row.action} ${KINDS[kind].label}`,
			head: row.summary || row.title || row.party,
			sub: [row.name, row.party || row.title].filter(Boolean).join(" · "),
			amount: row.amount || null,
			date: history ? row.signed_on || row.date : row.sent_on || row.date,
		});
		if (history) item.status = { label: row.result, tone: row.docstatus === 1 ? "green" : "rose" };
	} else {
		Object.assign(item, {
			title: row.total_advance_amount ? "เคลียร์เงินทดรองจ่าย" : "เบิกสำรองจ่าย",
			sub: thai_date(row.posting_date, { year: true }),
			amount: row.total_claimed_amount,
			date: row.posting_date,
		});
		if (history) item.status = claim_status(row);
	}
	return item;
}

// รายการจากผลของ get_inbox / get_history เรียงตามวันที่ (รอ = เก่าก่อน, พิจารณาแล้ว = ใหม่ก่อน)
export function inbox_items(data, { history = false, module = null } = {}) {
	if (!data) return [];
	const out = kinds_of(module).flatMap((kind) => (data[kind] || []).map((row) => to_item(kind, row, history)));
	return out.sort((a, b) => (history ? -1 : 1) * String(a.date).localeCompare(String(b.date)));
}

// หาเอกสารนี้ในกล่องอนุมัติของผู้ใช้ (มี = อนุมัติได้) ใช้ในหน้าของแต่ละโมดูล
export async function find_pending(call, kind, name) {
	const data = await call("consbiz.approvals.get_inbox", { module: KINDS[kind].module, quiet: 1 });
	const row = (data?.[kind] || []).find((r) => r.name === name);
	return row ? to_item(kind, row) : null;
}
