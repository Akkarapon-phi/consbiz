// คีย์ลัดของแอปที่เปิด app.shortcuts (ออฟฟิศ, จอใช้คีย์บอร์ด) เรียกใน setup ของหน้า: use_shortcuts({ "/": fn, n: fn })
// ไม่ทำงานขณะพิมพ์ในช่องกรอก, กดคู่ Ctrl/Alt/⌘ หรือมีหน้าต่าง (sheet) เปิดอยู่
import { onBeforeUnmount, onMounted, reactive } from "vue";
import { app } from "./app.js";

// แผ่นรวมคีย์ลัด (ShortcutHelp.vue ใน AppShell) เปิดด้วย "?" หรือเมนู avatar รายการต้องตรงกับ use_shortcuts ของแต่ละหน้า
export const shortcut_help = reactive({ open: false });
export const SHORTCUT_GROUPS = [
	{ label: "ทั่วไป", keys: [["Ctrl/⌘ G", "ค้นหาทั้งระบบ"], ["?", "เปิดหน้านี้"]] },
	{ label: "รายการเอกสาร", keys: [["/", "ค้นหาในรายการ"], ["n", "สร้างเอกสารใหม่"], ["j / k", "ไปแถวแรก / แถวสุดท้าย"], ["↑ ↓", "เลื่อนแถว"], ["Enter", "เปิดเอกสาร"]] },
	{ label: "หน้าเอกสาร", keys: [["e", "แก้ไขร่าง"], ["p", "PDF"], ["i", "แผงข้อมูลเอกสาร"]] },
	{ label: "ฟอร์ม", keys: [["Ctrl/⌘ Enter", "ขั้นถัดไป / ส่ง"], ["Esc", "ปิดหน้าต่าง"]] },
];
export function on_help_key(event) {
	if (!app.shortcuts || event.key !== "?" || event.ctrlKey || event.metaKey || event.altKey) return;
	if (typing(event.target) || document.querySelector(".ss-sheet")) return;
	event.preventDefault();
	shortcut_help.open = true;
}

const typing = (el) =>
	el?.closest?.("input, textarea, select, [contenteditable=''], [contenteditable='true']");

export function use_shortcuts(keys) {
	if (!app.shortcuts) return;
	const handler = (event) => {
		if (event.ctrlKey || event.metaKey || event.altKey || event.defaultPrevented) return;
		if (typing(event.target) || document.querySelector(".ss-sheet")) return;
		const run = keys[event.key];
		if (!run) return;
		event.preventDefault();
		run(event);
	};
	onMounted(() => window.addEventListener("keydown", handler));
	onBeforeUnmount(() => window.removeEventListener("keydown", handler));
}
