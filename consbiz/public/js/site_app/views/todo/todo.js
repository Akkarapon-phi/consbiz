// งานที่มอบหมายในโครงการ (API consbiz/project_todo.py): ป้ายสถานะ กำหนดเสร็จ และเวลาที่ใช้ ใช้ร่วมทุกหน้าของหมวด
import { ask, post, thai_date } from "../../../shared/api.js";

export const API = "consbiz.project_todo.";
export const STEPS = [
	{ key: "Open", label: "ต้องทำ" },
	{ key: "Working", label: "กำลังทำ" },
	{ key: "To Review", label: "รอตรวจ" },
	{ key: "Done", label: "เสร็จ" },
];

const day_gap = (from, to) => Math.round((Date.parse(`${to}T00:00Z`) - Date.parse(`${from}T00:00Z`)) / 864e5);

// ป้ายท้ายแถว: ขั้นที่ต้องสนใจก่อน แล้วค่อยกำหนดเสร็จ
export function pill(row, today) {
	if (row.status === "Done") return { label: "เสร็จแล้ว", tone: "green" };
	if (row.status === "To Review") return { label: "รอตรวจ", tone: "blue" };
	const gap = row.due_date ? day_gap(today, row.due_date) : null;
	if (gap < 0) return { label: `ช้า ${-gap} วัน`, tone: "rose" };
	if (row.rework_count && row.status === "Working") return { label: "ต้องแก้", tone: "amber" };
	if (gap === null) return null;
	if (gap === 0) return { label: "วันนี้", tone: "amber" };
	return { label: gap === 1 ? "พรุ่งนี้" : thai_date(row.due_date), tone: "gray" };
}
export const GROUPS = ["เลยกำหนด", "วันนี้", "ถัดไป", "ไม่มีกำหนด"];
export function group_of(row, today) {
	if (!row.due_date) return 3;
	const gap = day_gap(today, row.due_date);
	return gap < 0 ? 0 : gap ? 2 : 1;
}

// เวลาตามปฏิทินตั้งแต่สั่งงาน (วินาทีจาก server)
export function duration(seconds) {
	const minutes = Math.floor((Number(seconds) || 0) / 60);
	if (minutes < 1) return "เพิ่งสั่ง";
	if (minutes < 60) return `${minutes} นาที`;
	const hours = Math.floor(minutes / 60);
	if (hours < 24) return `${hours} ชม.`;
	return `${Math.floor(hours / 24)} วัน${hours % 24 ? ` ${hours % 24} ชม.` : ""}`;
}
export const date_time = (value) => (value ? `${thai_date(value, { year: true })} ${String(value).slice(11, 16)} น.` : "");
export const act = (method, args) => post(API + method, args);

// ---------------------------------------------------------------- วันที่ (YYYY-MM-DD ไม่ผ่านเขตเวลา)

export const DOW = ["อา", "จ", "อ", "พ", "พฤ", "ศ", "ส"];
export const add_day = (date, n) => new Date(Date.parse(`${date}T00:00Z`) + n * 864e5).toISOString().slice(0, 10);
export const dow = (date) => new Date(`${date}T00:00Z`).getUTCDay();
export const gap_days = day_gap;

// ---------------------------------------------------------------- เปลี่ยนขั้นจากรายการ/บอร์ด (server ตรวจสิทธิ์อีกชั้น)

const can_work = (r) => r.mine || r.can_review;
// ผู้สั่งกดเสร็จเอง = จบเลย (ตรงกับ finishes_now ใน project_todo.py)
const finishes_now = (r) => r.by_me;
// ลากการ์ดไปขั้นไหนได้: คืนคำสั่งของ set_status หรือ null = ย้ายไม่ได้
export function move_action(row, to) {
	const from = row.status;
	if (from === to || !can_work(row)) return null;
	if (from === "Open" && to === "Working") return "start";
	if (["Open", "Working"].includes(from) && to === "To Review") return finishes_now(row) ? null : "submit";
	if (["Open", "Working"].includes(from) && to === "Done") return finishes_now(row) ? "submit" : null;
	if (from === "To Review" && to === "Working") return row.can_review ? "rework" : "withdraw";
	if (from === "To Review" && to === "Done") return row.can_review ? "approve" : null;
	if (from === "Done" && to === "Working") return row.can_review ? "reopen" : null;
	return null;
}
export const can_finish = (r) => ["Open", "Working"].includes(r.status) && can_work(r);
export const close_note = (left, others) =>
	[left && `ยังมีรายการย่อยที่ไม่ได้ติ๊ก ${left} รายการ`, others && "ผู้รับผิดชอบจะได้รับแจ้งว่าปิดงานแล้ว"].filter(Boolean).join(" · ");
// ถามก่อนส่งตรวจ คืน true = ส่งแล้ว
export async function finish(row, reviewer) {
	const left = row.items_total - row.items_done;
	const self = finishes_now(row);
	const ok = await ask(row.title, {
		title: self ? "ทำเสร็จแล้ว ปิดงานเลย?" : `ทำเสร็จแล้ว ส่งให้ ${reviewer} ตรวจ?`,
		note: close_note(left, self && row.assignees.some((u) => u !== row.assigned_by)),
		ok: self ? "ปิดงาน" : "ส่งตรวจ",
	});
	if (ok) await act("set_status", { name: row.name, action: "submit" });
	return ok;
}
