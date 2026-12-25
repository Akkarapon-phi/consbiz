// สโตร์บนมือถือแบบใหม่: ของที่ใช้ร่วมกันหลายหน้า
import { ref } from "vue";
import { num, relative_date, today } from "../../shared/api.js";

export const round3 = (n) => Math.round((Number(n) || 0) * 1000) / 1000;
// จากหน้าคลัง "เบิกของนี้" → หน้าเบิกหยิบไปใส่ในรายการ
export const take_item = ref(null);
// ใกล้หมด = เหลือไม่ถึงหนึ่งในห้าของที่รับเข้ามาทั้งหมด
export const LOW = 0.2;
export const is_low = (i) => i.balance > 0 && i.received > 0 && i.balance / i.received <= LOW;

export const days_from_today = (date) => Math.round((new Date(String(date).slice(0, 10)) - new Date(today())) / 864e5);
// ป้ายกำหนดส่ง/กำหนดคืน
export function due_tag(date) {
	if (!date) return null;
	const n = days_from_today(date);
	if (n < 0) return { label: `เลย ${-n} วัน`, tone: "is-rose" };
	return { label: relative_date(date), tone: n === 0 ? "is-amber" : "" };
}
export const names_text = (p) => p.names.join(", ") + (p.count > p.names.length ? ` +${p.count - p.names.length}` : "");
export const items_text = (items) => items.map((it) => `${it.item_name || it.item_code} × ${num(it.outstanding_qty)}`).join(", ");
export const issuer_of = (d) => (d.remarks || "").match(/ผู้เบิก: (.+)/)?.[1] || "";
