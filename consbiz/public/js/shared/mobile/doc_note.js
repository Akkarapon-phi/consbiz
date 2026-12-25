// ป้ายสถานะของเอกสารบนมือถือแบบใหม่ (รายการ + หน้าดู) ลำดับ: ช้า > วันนี้ > ทำไปบางส่วน > สถานะ
import { thai_date, today } from "../api.js";

const DAY = 86400000;
export const days_to = (date) => Math.round((new Date(String(date).slice(0, 10)) - new Date(today())) / DAY);
const VERB = { po: "ส่ง", pi: "จ่าย", qtn: "ยืนราคาถึง", so: "ส่งมอบ", si: "รับเงิน" };

export function partial(kind, row) {
	const [field, label] = { po: ["per_received", "รับ"], mr: ["per_ordered", "สั่ง"], so: ["per_delivered", "ส่งมอบ"] }[kind] || [];
	const value = Math.round(Number(row[field]) || 0);
	return row.docstatus === 1 && value > 0 && value < 100 ? `${label} ${value}%` : "";
}

// row = { docstatus, status_label, status_tone, date, due, overdue, per_received?, per_ordered? }
export function note(kind, row) {
	const waiting = row.docstatus === 1 && (row.overdue || ["amber", "rose"].includes(row.status_tone));
	const received = (kind === "po" && Number(row.per_received) >= 100) || (kind === "so" && Number(row.per_delivered) >= 100);
	const part = partial(kind, row);
	const plain = { text: part || row.status_label, tone: part ? "blue" : row.status_tone };
	if (!waiting || !row.due || received) return { ...plain, detail: thai_date(row.date) };
	const days = days_to(row.due);
	const verb = VERB[kind] || "ใช้";
	if (days < 0 && kind === "qtn") return { text: `หมดอายุ ${-days} วัน`, tone: "rose", detail: part, late: -days };
	if (days < 0) return { text: `ช้า ${-days} วัน`, tone: "rose", detail: part, late: -days };
	if (days === 0) return { text: kind === "qtn" ? "หมดอายุวันนี้" : `${verb}วันนี้`, tone: "amber", detail: part };
	return { ...plain, detail: `${verb} ${thai_date(row.due, { year: days > 180 })}` };
}
