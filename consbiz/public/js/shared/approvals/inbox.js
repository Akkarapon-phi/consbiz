// ข้อมูลของหน้าอนุมัติ ใช้ร่วมกันทุกแบบจอ (จอคอม / มือถือแบบใหม่ / แบบเดิม) อยู่ข้ามหน้า: กลับเข้ามาเห็นรายการเดิมทันที แล้วโหลดของใหม่ทับ
import { reactive } from "vue";
import { call, show_error } from "../api.js";
import { inbox_items, KINDS } from "./kinds.js";

const API = { pending: "consbiz.approvals.get_inbox", done: "consbiz.approvals.get_history" };
export const inbox = reactive({
	pending: null, // null = ยังไม่เคยโหลด
	done: null,
	loading: { pending: false, done: false },
	failed: { pending: false, done: false },
});
const running = {};
// รายการที่กดไปแล้วแต่ผลของคำขอที่ส่งก่อนหน้ายังมาไม่ถึง: ไม่ให้โผล่กลับมา
const gone = new Set();

export async function load(mode = "pending") {
	const mine = (running[mode] = (running[mode] || 0) + 1);
	const hidden = new Set(gone);
	inbox.loading[mode] = true;
	try {
		const data = await call(API[mode]);
		if (mine !== running[mode]) return;
		inbox[mode] = data;
		inbox.failed[mode] = false;
		// คำขอนี้ส่งหลังจากกดแล้ว: server ตัดออกให้เอง ถ้ายังอยู่ = ยังรออยู่จริง (เช่น ส่งกลับมาใหม่)
		if (mode === "pending") hidden.forEach((key) => gone.delete(key));
	} catch (error) {
		if (mine !== running[mode]) return;
		inbox.failed[mode] = !inbox[mode];
		show_error(error);
	} finally {
		if (mine === running[mode]) inbox.loading[mode] = false;
	}
}
export const items_of = (mode) => inbox_items(inbox[mode], { history: mode === "done" }).filter((i) => mode === "done" || !gone.has(i.key));
export function remove(key) {
	gone.add(key);
	inbox.done = null; // โหลดใหม่เมื่อเปิดดู
}

// กองตามชนิด: กองที่มีใบรอนานสุดอยู่บน ในกองเรียงใบเก่าก่อน
export function piles_of(items) {
	return Object.keys(KINDS)
		.map((kind) => {
			const rows = by_age(items.filter((i) => i.kind === kind));
			return { kind, ...KINDS[kind], items: rows, age: rows[0]?.age || 0, sum: rows.reduce((n, i) => n + (Number(i.amount) || 0), 0) };
		})
		.filter((p) => p.items.length)
		.sort((a, b) => b.age - a.age);
}
export const by_age = (items) => [...items].sort((a, b) => b.age - a.age);

// ---------------------------------------------------------------- รายละเอียดเอกสาร (ชนิดที่แถวมีข้อมูลไม่พอ)

const details = reactive({});
export const detail_of = (item) => details[item?.key];
export const has_detail = (item) => !!item && (item.kind === "claim" || !!KINDS[item.kind].open);
export async function load_detail(item, quiet = false) {
	if (!has_detail(item)) return;
	const { kind, row } = item;
	try {
		details[item.key] =
			kind === "claim" ? await call("consbiz.self_advance.get_claim", { name: row.name }) : await call("consbiz.approval_detail.get_detail", { kind, name: row.name });
	} catch (error) {
		if (!quiet) {
			details[item.key] = { failed: true };
			show_error(error);
		}
	}
}

// ---------------------------------------------------------------- ไล่อนุมัติทีละใบ (มือถือแบบใหม่) อยู่ข้ามหน้าระหว่างเปิดเอกสารเต็มแล้วกลับมา

export const flow = reactive({ kind: null, total: 0, skipped: [], keep: false });
export function start_flow(kind) {
	if (!flow.keep || flow.kind !== kind) Object.assign(flow, { kind, total: 0, skipped: [] });
	flow.keep = false;
}
