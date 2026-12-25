// ควบคุมงานบนมือถือแบบใหม่: ของที่ใช้ร่วมกันหลายหน้า
import { go, today } from "../../shared/api.js";

const DAYS = ["อาทิตย์", "จันทร์", "อังคาร", "พุธ", "พฤหัสบดี", "ศุกร์", "เสาร์"];
export const day_name = (date) => {
	const [y, m, d] = String(date).split("-").map(Number);
	return DAYS[new Date(y, m - 1, d).getDay()];
};
export const pct = (value, digits = 2) => (Number(value) || 0).toLocaleString("th-TH", { maximumFractionDigits: digits });
export const new_report = (date = today()) => go("report-form", { kind: "dr", name: "new", date });
export const new_request = (date = today()) => go("report-form", { kind: "drq", name: "new", date });
// สถานะงานในแผน (delay.STATUS) → สีป้าย / สีจุด
export const TASK_TONE = { done: "is-green", on_track: "is-blue", behind: "is-amber", not_started: "is-rose", overdue: "is-rose", not_due: "" };
