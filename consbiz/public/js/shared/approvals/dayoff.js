// ใบจองกะรายทีมต่อสัปดาห์ (consbiz/day_off.py) day_off = วันหยุด หน้าจอพูดถึงวันที่มาทำงาน (อีกวัน) เหมือนหน้าจองกะของพนักงาน
import { thai_date } from "../api.js";

export const WORK_ON = { Sunday: "Saturday", Saturday: "Sunday" }; // วันหยุด → วันที่มาทำงาน
export const DAY_NAME = { Saturday: "เสาร์", Sunday: "อาทิตย์" };

export const week_text = (row) => `เสาร์ ${thai_date(row.dates.Saturday)} – อาทิตย์ ${thai_date(row.dates.Sunday, { year: true })}`;
// วันหยุดหลังรวมที่หัวหน้าเปลี่ยนให้
export const decided = (people, picks = {}) => people.map((p) => ({ ...p, day_off: picks[p.name] || p.day_off }));
export const count_work = (people, day) => people.filter((p) => WORK_ON[p.day_off] === day).length;
export const work_counts = (people) => `มาเสาร์ ${count_work(people, "Saturday")} คน อาทิตย์ ${count_work(people, "Sunday")} คน`;
// ส่งวันที่เห็นตอนตัดสินใจไปด้วย (was): มีคนเปลี่ยนวันระหว่างนั้น server ไม่บันทึก
export const review_items = (people, picks) =>
	people.filter((p) => !p.mine && (p.approval_status === "Pending" || (picks[p.name] && picks[p.name] !== p.day_off))).map((p) => ({ name: p.name, was: p.day_off, day_off: picks[p.name] || p.day_off }));
