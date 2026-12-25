// หมวดอนุมัติ (/conserp/approve): เอกสารที่รอผู้ใช้อนุมัติทุกชนิด (API consbiz/approvals.py)
// อยู่ใน bundle หลัก (ย้ายจาก self_app 2026-12-25) เปิดจาก Home และไปหน้าเอกสารจัดซื้อได้โดยไม่โหลดหน้าใหม่
import { MODULE_META } from "../modules.js";
import ApproveInbox from "./ApproveInbox.vue";

export const APPROVE = {
	key: "approve",
	...MODULE_META.self.approve,
	home: "approve",
	tabs: [
		// เมนูย่อย = โมดูล (ทั้งหมด + รายโมดูล) รออนุมัติ/พิจารณาแล้วสลับในหน้า (ApproveInbox.vue)
		{ view: "approve", label: "ทั้งหมด", icon: "inbox", badge: (s) => s?.total },
		// เมนูย่อยรายโมดูล (MODULES ใน shared/approvals/kinds.js) เห็นเมื่ออนุมัติชนิดในโมดูลนั้นได้
		{
			view: "approve-hr",
			label: "บุคคล",
			icon: "users",
			badge: (s) => s?.hr,
			when: (b) => ["leave", "checkin", "attendance", "advance", "claim"].some((k) => b.can?.[`approve_${k}`]),
		},
		// เบิกล่วงหน้าคนงานรายวัน (consbiz/labour.py)
		{
			view: "approve-labour",
			label: "คนงานรายวัน",
			icon: "hardhat",
			badge: (s) => s?.labour,
			when: (b) => b.can?.approve_labour_advance,
		},
		// ใบขอซื้อ / ใบสั่งซื้อ / ใบแจ้งหนี้ซื้อ ที่รอผู้ใช้อนุมัติ/ลงนาม (consbiz/doc_approval.py)
		{
			view: "approve-purchase",
			label: "จัดซื้อ",
			icon: "cart",
			badge: (s) => s?.purchase,
			when: (b) => ["mr", "po", "pi"].some((k) => b.can?.[`approve_${k}`]),
		},
	],
	badge: (s) => s?.total,
};
const VIEWS = ["approve", "approve-hr", "approve-labour", "approve-purchase"];
// name = เปิดเอกสารนั้นทันที (จากการแจ้งเตือน)
export const APPROVE_ROUTES = Object.fromEntries(VIEWS.map((view) => [view, { section: "approve", params: ["name"] }]));
export const APPROVE_VIEWS = Object.fromEntries(VIEWS.map((view) => [view, ApproveInbox]));
