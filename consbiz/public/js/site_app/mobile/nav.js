// ซ่อนเมนูล่างชั่วคราวในหน้าเมนูหลัก ตอนหน้านั้นมีแถบปุ่มของตัวเอง (page_nav = [] ใน AppShell)
import { inject, onBeforeUnmount, watch } from "vue";

export function use_hidden_nav(hidden) {
	const page_nav = inject("page_nav");
	// ของหน้านี้เท่านั้น: ตอนเปลี่ยนหน้า หน้าใหม่ตั้งค่าก่อนหน้าเก่าปิด
	const mine = [];
	const show = () => page_nav.value === mine && (page_nav.value = null);
	watch(hidden, (on) => (on ? (page_nav.value = mine) : show()), { immediate: true });
	onBeforeUnmount(show);
}
