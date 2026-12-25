// หมวดของ Self Service (/conserp/self/<หน้า>/<params...>) ตั้งค่าแอปที่ self_app.bundle.js (configure)
// ชื่อหน้า (view) ห้ามซ้ำข้ามหมวด เพราะ go("<view>") หาหมวดจากชื่อหน้า

import { lab_on } from "../shared/mobile/lab.js";
import { MODULE_META } from "../shared/modules.js";

const old_look = () => !lab_on.value;

export const SECTIONS = {
	self: {
		key: "self",
		...MODULE_META.self.self,
		home: "checkin",
		tabs: [
			// หน้าแรก (ตกลง 2026-11-17) = แดชบอร์ด + ลงเวลา (view ชื่อเดิม checkin ให้ลิงก์/การแจ้งเตือนเดิมใช้ได้)
			{
				view: "checkin",
				label: "หน้าแรก",
				icon: "home",
				badge: (s) => s?.missing_out,
				alert: (s) => s?.missing_out,
			},
			// มือถือแบบใหม่ / แอพพนักงาน (ตกลง 2026-12-25): เมนูล่าง 4 ช่อง หน้าเดิมทั้ง 4 อยู่ใต้ คำขอ และ ฉัน
			{ view: "self-calendar", label: "ปฏิทิน", icon: "calendar", when: () => lab_on.value, menu_only: true },
			{ view: "self-requests", label: "คำขอ", icon: "send", when: () => lab_on.value, menu_only: true, badge: (s) => s?.overdue_clearing, alert: (s) => s?.overdue_clearing },
			{ view: "self-me", label: "ฉัน", icon: "user", when: () => lab_on.value, menu_only: true },
			{ view: "leave", label: "ลา", icon: "calendar", when: old_look, menu_only: true },
			// จองกะ = Weekly Day Off เดิม เลือกวันเสาร์/อาทิตย์ที่มาทำงาน อีกวันเป็นวันหยุด (ตกลง 2026-11-17)
			{ view: "dayoff", label: "จองกะ", icon: "sun", when: old_look, menu_only: true },
			{ view: "advances", label: "เบิกเงิน", icon: "calculator", when: old_look, menu_only: true, badge: (s) => s?.overdue_clearing, alert: (s) => s?.overdue_clearing },
			// เงินเดือน (เดิม สลิป) ค่าจ้าง + ที่จะปรับ + สะสมของปี + สลิป
			{ view: "pay", label: "เงินเดือน", icon: "wallet", when: old_look, menu_only: true },
		],
		badge: (s) => (s?.missing_out || 0) + (s?.overdue_clearing || 0),
	},
};

// view → หมวด + ชื่อ params ตามลำดับใน URL
export const ROUTES = {
	checkin: { section: "self", params: [] },
	// leave/new = ฟอร์ม, leave/<เลขที่> = ใบลา / advances/<ชนิด> = ฟอร์ม, advances/<advance|claim|clear>/<เลขที่> = ใบเบิก ใบเคลียร์ ฟอร์มเคลียร์
	leave: { section: "self", params: ["action"] },
	pay: { section: "self", params: [] },
	slips: { section: "self", params: [] },
	dayoff: { section: "self", params: [] },
	advances: { section: "self", params: ["action", "name"] },
	// แอพพนักงาน (self_app/mobile/) จอใหญ่/แบบเดิม = กลับหน้าแรก
	"self-calendar": { section: "self", params: [] },
	"self-requests": { section: "self", params: [] },
	"self-me": { section: "self", params: [] },
	"self-clock": { section: "self", params: [] },
};

// เมนูล่างที่ไฮไลต์ของหน้าย่อย (เฉพาะแบบใหม่: แบบเดิมหน้าเหล่านี้เป็นเมนูเอง)
const under = (view) => (lab_on.value ? view : undefined);
export const PARENT_TAB = {
	get leave() {
		return under("self-requests");
	},
	get advances() {
		return under("self-requests");
	},
	get pay() {
		return under("self-me");
	},
	get dayoff() {
		return under("self-me");
	},
};
