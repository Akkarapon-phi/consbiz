// ข้อมูลของ Home มือถือแบบใหม่ (HomeMobile.vue): งานที่รอผู้ใช้ + ทางลัดที่เลือกเองได้
// งานรอทำ อ่านจาก state.summaries ชุดเดียวกับตัวเลขบนเมนู (AppShell โหลดให้ทุกหมวด) + self ที่ HomeMobile โหลดเอง
import { app } from "../app.js";
import { boot, go, post, state, switch_section } from "../api.js";
import { can_doc, go_doc } from "../docs/kinds.js";
import { KINDS } from "../approvals/kinds.js";
import { module_list } from "../modules.js";

export const has_module = (section) => module_list().some((m) => m.section === section);
// เปิดหมวดจาก Home / ☰: แอปงานเปิดหน้าเต็ม (หน้าวันนี้อยู่ที่เมนูล่าง "งาน" ของ Home แล้ว)
export const open_module = (section) => (section === "todo" ? go("todo-all") : switch_section(section));
const open_url = (url) => () => (window.location.href = url);

// ---------------------------------------------------------------- รอคุณทำ

const days_since = (date) => Math.max(0, Math.floor((Date.now() - new Date(`${String(date).slice(0, 10)}T00:00`)) / 864e5));
const oldest = (set) => (set?.oldest ? `เก่าสุด ${days_since(set.oldest)} วัน` : "");
const project_note = () => state.project?.project_name || state.project?.name || "";

// one = จำนวนเป็นหน่วยย่อย (วัน) นับเป็น 1 เรื่องในยอดรวมบนการ์ด
// section = summary ที่ใช้ (และหมวดที่ต้องมีสิทธิ์) count(s) = จำนวน when = เป็นงานของผู้ใช้นี้ไหม tone = สีป้าย
const TODO = [
	{ section: "todo", icon: "search-check", label: "งานรอคุณตรวจ", tone: "blue", first: true, count: (s) => s.review, open: () => go("todo-all", { tab: "review" }) },
	{ section: "todo", icon: "list-checks", label: "งานของคุณเลยกำหนด", tone: "rose", count: (s) => s.late, open: () => go("todo") },
	{ section: "todo", icon: "list-checks", label: "งานของคุณครบกำหนดวันนี้", tone: "amber", count: (s) => s.today, open: () => go("todo") },
	{ section: "store", icon: "truck", label: "ของรอรับเข้า", tone: "blue", count: (s) => s.pending_count, note: project_note, open: () => go("receive") },
	{ section: "store", icon: "wrench", label: "ของยืมเลยกำหนดคืน", tone: "rose", count: (s) => s.overdue_count, note: project_note, open: () => go("borrow") },
	{
		section: "work",
		icon: "clipboard",
		label: "รายงานประจำวันวันนี้ยังไม่มี",
		tone: "rose",
		when: () => boot.can?.daily_report,
		count: (s) => (s.construction_management && !s.reports_today ? 1 : 0),
		note: project_note,
		open: () => go("reports"),
	},
	{ section: "work", icon: "search-check", label: "ขอตรวจงานไม่ผ่าน", tone: "rose", when: () => boot.can?.create_inspection, count: (s) => s.inspections_failed, note: project_note, open: () => go("inspections") },
	{ section: "purchase", icon: "alert", label: "ผู้ขายส่งของช้า", tone: "rose", when: () => can_doc("po", "create"), count: (s) => s.po_late?.count, note: (s) => oldest(s.po_late).replace("เก่าสุด", "ช้าสุด"), open: () => go("po", { filter: "late" }) },
	{ section: "purchase", icon: "clipboard", label: "ใบขอซื้อรอสั่งซื้อ", tone: "amber", when: () => can_doc("po", "create"), count: (s) => s.mr_todo?.count, note: (s) => oldest(s.mr_todo), open: () => go("mr", { filter: "todo" }, { section: "purchase" }) },
	{ section: "purchase", icon: "wallet", label: "ใบแจ้งหนี้ซื้อเลยกำหนดจ่าย", tone: "rose", when: () => can_doc("pi", "create"), count: (s) => s.pi_overdue?.count, open: () => go("pi", { filter: "late" }) },
	{ section: "purchase", icon: "shield", label: "เงินประกันถึงกำหนดคืน", tone: "rose", count: (s) => s.retention_out?.late, open: () => go("buy-retention") },
	{ section: "sales", icon: "file", label: "ใบแจ้งหนี้ขายเลยกำหนดรับ", tone: "rose", when: () => can_doc("si", "create"), count: (s) => s.si_overdue?.count, open: () => go("si", { filter: "todo" }) },
	{ section: "sales", icon: "shield", label: "เงินประกันถึงกำหนดรับ", tone: "rose", count: (s) => s.retention_in?.late, open: () => go("sell-retention") },
	{ section: "accounting", icon: "file", label: "หัก ณ ที่จ่ายรอออกหนังสือ", tone: "amber", count: (s) => s.wht_to_issue?.count, open: () => go("acc-wht") },
	{ section: "accounting", icon: "send", label: "จ่ายชำระเงินค้างร่าง", tone: "gray", count: (s) => s.payments_draft?.count, open: () => go("acc-payments") },
	{ section: "accounting", icon: "receive", label: "รับชำระเงินค้างร่าง", tone: "gray", count: (s) => s.receipts_draft?.count, open: () => go("acc-receipts") },
	{ section: "hr", icon: "calendar", label: "วันทำงานรอตรวจ", one: true, tone: "amber", note: () => "เดือนนี้", count: (s) => s.flag, open: () => go("hr-attendance") },
	{ section: "hr", icon: "file", label: "ครบทดลองงาน รอประเมิน", tone: "amber", count: (s) => s.probation_due?.count, open: () => go("hr-contracts") },
	{ section: "saraban", icon: "clipboard-check", label: "หนังสือเข้ารออนุมัติ", tone: "amber", count: (s) => s.to_approve?.count, open: () => go("letters-in") },
	{ section: "saraban", icon: "inbox", label: "หนังสือเข้าที่มอบหมายให้คุณ", tone: "blue", count: (s) => s["letters-in_todo"]?.count, open: () => go("letters-in") },
	{ section: "saraban", icon: "send", label: "หนังสือออกที่มอบหมายให้คุณ", tone: "blue", count: (s) => s["letters-out_todo"]?.count, open: () => go("letters-out") },
	{ section: "saraban", icon: "layers", label: "ใบนำส่งยังไม่ได้ส่ง", tone: "amber", count: (s) => s.to_send?.count, open: () => go("transmittals") },
	{ section: "subcontract", icon: "receive", label: "ใบเบิกงวดรออนุมัติ", tone: "amber", count: (s) => s.claims_draft?.count, open: () => go("claims") },
	{ section: "subcontract", icon: "file", label: "ใบเบิกงวดรอทำใบแจ้งหนี้", tone: "blue", count: (s) => s.to_invoice?.count, open: () => go("claims") },
	{ section: "subcontract", icon: "plus", label: "ใบงานเพิ่มรออนุมัติ", tone: "amber", count: (s) => s.variations_draft?.count, open: () => go("variations") },
	{ section: "self", icon: "clock", label: "ลืมลงเวลาออก", tone: "rose", count: (s) => s.missing_out, open: open_url("/conserp/self") },
	{ section: "self", icon: "calculator", label: "เงินทดรองเลยกำหนดเคลียร์", tone: "rose", count: (s) => s.overdue_clearing, open: open_url("/conserp/self/advances") },
];
const APPROVE_ICON = { leave: "calendar", checkin: "clock", attendance: "calendar", advance: "calculator", claim: "receive", labour_advance: "hardhat", mr: "clipboard", po: "cart", pi: "file" };
const APPROVE = Object.entries(KINDS).map(([kind, k]) => ({
	section: "approve",
	icon: APPROVE_ICON[kind] || "file",
	label: k.label,
	note: () => "รอคุณอนุมัติ",
	tone: "amber",
	first: true,
	count: (s) => s[kind],
	open: () => go(`approve-${k.module}`),
}));
// ลำดับ: รออนุมัติ > เลยกำหนด > รอทำ > ร่าง
const RANK = { rose: 1, amber: 2, blue: 3, gray: 4 };
export function todo_rows() {
	return [...APPROVE, ...TODO]
		.filter((t) => has_module(t.section) && state.summaries[t.section] && (!t.when || t.when()))
		.map((t, i) => {
			const s = state.summaries[t.section];
			return { ...t, key: i, count: Number(t.count(s)) || 0, note: t.note?.(s) || "", rank: t.first ? 0 : RANK[t.tone] };
		})
		.filter((t) => t.count)
		.sort((a, b) => a.rank - b.rank || b.count - a.count);
}
export const TODO_SECTIONS = [...new Set([...APPROVE, ...TODO].map((t) => t.section))];

// ---------------------------------------------------------------- ทางลัด

export const MAX_SHORTCUTS = 4;
// ชื่อเต็มบนการ์ด: ชื่อเมนูในหมวดสั้นเกินไปเมื่ออยู่นอกหมวด
const LABELS = {
	mr: "ใบขอซื้อ", po: "ใบสั่งซื้อ", pi: "ใบแจ้งหนี้ซื้อ", "buy-retention": "เงินประกันจ่าย",
	approve: "อนุมัติ", "approve-hr": "อนุมัติงานบุคคล", "approve-labour": "อนุมัติเบิกคนงาน", "approve-purchase": "อนุมัติจัดซื้อ",
	qtn: "ใบเสนอราคา", so: "ใบสั่งขาย", si: "ใบแจ้งหนี้ขาย", "sell-retention": "เงินประกันรับ",
	todo: "งานวันนี้", reports: "รายงานประจำ\u2060วัน", issue: "เบิกของ", pm: "ภาพรวมโครงการ", "pm-docs": "เอกสารโครงการ",
};
export const SELF_PAGES = [
	["checkin", "ลงเวลา", "clock", ""],
	["leave", "ขอลา", "calendar", "/leave"],
	["advances", "เบิกเงิน", "calculator", "/advances"],
	["pay", "เงินเดือน", "wallet", "/pay"],
];
const new_doc = (kind, label) => ({ key: `new/${kind}`, label, when: () => can_doc(kind, "create"), open: () => go_doc(kind, "form", { name: "new" }) });
const CREATE = {
	purchase: [new_doc("mr", "สร้างใบขอซื้อ"), new_doc("po", "สร้างใบสั่งซื้อ"), new_doc("pi", "สร้างใบแจ้งหนี้ซื้อ")],
	buy: [new_doc("mr", "สร้างใบขอซื้อ")],
	sales: [new_doc("qtn", "สร้างใบเสนอราคา"), new_doc("so", "สร้างใบสั่งขาย"), new_doc("si", "สร้างใบแจ้งหนี้ขาย")],
	todo: [{ key: "new/todo", label: "มอบหมายงาน", when: () => boot.can?.project, open: () => go("todo-form", { name: "new" }) }],
	work: [{ key: "new/report", label: "เขียนรายงาน", when: () => boot.can?.daily_report, open: () => go("report-form", { kind: "dr", name: "new" }) }],
};

// ทุกหน้าที่ผู้ใช้เปิดได้ (เมนูของหมวดตาม tab.when) + สร้างใหม่ + หน้าของพนักงาน แบ่งตามหมวด key ห้ามเปลี่ยน (ผู้ใช้เก็บไว้)
export function shortcut_groups() {
	const seen = new Set();
	const once = (item) => !seen.has(item.key) && seen.add(item.key);
	return module_list()
		.map((m) => {
			if (m.section === "self")
				return { key: m.key, label: m.label, items: SELF_PAGES.map(([key, label, icon, path]) => ({ key: `self/${key}`, label, icon, open: open_url(`/conserp/self${path}`) })) };
			const section = m.local && app.sections[m.section];
			if (!section) return { key: m.key, label: m.label, items: [{ key: `module/${m.section}`, label: m.label, icon: m.icon, open: open_url(m.url) }] };
			const pages = section.tabs
				.filter((t) => !t.sub && !t.wide_only && (!t.when || t.when(boot)))
				.map((t) => ({
					key: `page/${t.view}`,
					label: LABELS[t.view] || (["หน้าหลัก", "ภาพรวม"].includes(t.label) ? m.label : t.label),
					icon: t.icon === "home" ? m.icon : t.icon,
					open: () => go(t.view, {}, { section: m.section }),
				}));
			const create = (CREATE[m.section] || []).filter((c) => c.when()).map((c) => ({ ...c, icon: "plus" }));
			return { key: m.key, label: m.label, items: [...create, ...pages].filter(once) };
		})
		.filter((g) => g.items.length);
}

// ค่าเริ่มต้นตามสิทธิ์: ผู้อนุมัติ / จัดซื้อ / หน้างาน แล้วเติมให้ครบด้วยหน้าที่เปิดได้
export function default_shortcuts(all) {
	const wanted = has_module("approve")
		? ["page/pm", "page/po", "page/acc-payments", "page/reports"]
		: can_doc("po", "create")
			? ["new/po", "page/mr", "page/po", "page/pi"]
			: ["page/reports", "page/receive", "page/issue", "new/mr"];
	const rest = ["self/checkin", "self/leave", "self/advances", "self/pay", ...all.keys()];
	return [...new Set([...wanted, ...rest])].filter((key) => all.has(key)).slice(0, MAX_SHORTCUTS);
}
// keys = null: กลับเป็นค่าเริ่มต้น
export async function save_shortcuts(keys) {
	boot.home_shortcuts = await post("consbiz.site_app.save_home_shortcuts", { keys: keys ? JSON.stringify(keys) : null });
}
