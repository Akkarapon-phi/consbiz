// หมวดอนุมัติ (/conserp/approve): เอกสารที่รอผู้ใช้อนุมัติทุกชนิด (API consbiz/approvals.py)
// อยู่ใน bundle หลัก (ย้ายจาก self_app 2026-12-25) เปิดจาก Home และไปหน้าเอกสารได้โดยไม่โหลดหน้าใหม่
import { MODULE_META } from "../modules.js";
import ApproveInbox from "./ApproveInbox.vue";

export const APPROVE = {
	key: "approve",
	...MODULE_META.self.approve,
	home: "approve",
	// เมนูเดียว (ตกลง 2026-12-25: เมนูย่อยรายหมวด + แท็บชนิดเอกสารเยอะไป แยกเป็นกองในหน้าแทน)
	tabs: [{ view: "approve", label: "อนุมัติ", icon: "clipboard-check", badge: (s) => s?.total }],
	badge: (s) => s?.total,
};
// name = เปิดเอกสารนั้นทันที (จากการแจ้งเตือน) approve-pile = ไล่ทีละใบ (kind = ชนิด หรือ all) approve-done = พิจารณาแล้ว (มือถือแบบใหม่)
export const APPROVE_ROUTES = {
	approve: { section: "approve", params: ["name"] },
	"approve-pile": { section: "approve", params: ["kind", "name"] },
	"approve-done": { section: "approve", params: [] },
};
export const APPROVE_VIEWS = Object.fromEntries(Object.keys(APPROVE_ROUTES).map((view) => [view, ApproveInbox]));
