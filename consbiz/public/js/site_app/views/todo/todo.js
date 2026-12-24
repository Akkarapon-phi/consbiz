// งานที่มอบหมายในโครงการ (API consbiz/project_todo.py): ป้ายสถานะ กำหนดเสร็จ และเวลาที่ใช้ ใช้ร่วมทุกหน้าของหมวด
import { post, thai_date } from "../../../shared/api.js";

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
