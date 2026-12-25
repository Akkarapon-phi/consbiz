// หน้าตามือถือแบบใหม่: ค่าเริ่มต้นของทุกคนตั้งแต่ 2026-12-25 กลับแบบเดิมได้ที่ บัญชีของฉัน > การแสดงผล จำในเครื่อง (แบบเดิมจะลบเมื่อใช้จริงแล้วไม่มีปัญหา)
// มีผลเฉพาะจอ <768 และหมวดใน LAB_SECTIONS หน้าอื่นใช้แบบเดิมทั้งหมด
import { computed, ref, watch } from "vue";
import { state } from "../api.js";
import { app } from "../app.js";
import { STAFF } from "../staff.js";

const KEY = "consbiz.lab.mobile";
// desktop = Home (เฉพาะ bundle หลัก: Self Service พาไป Home ของ bundle หลักใน Desktop.vue)
// todo = งานที่มอบหมาย ใช้เมนูล่างชุดเดียวกับ Home
// approve = หน้าอนุมัติ ใช้เมนูล่างชุดเดียวกับ Home เช่นกัน
// self = Self Service ในแอพพนักงาน (/staff) ใช้แบบใหม่เสมอ ไม่ขึ้นกับสวิตช์
// store / work / rebar = หน้างาน (site_app/mobile/ หน้าแผนการตัด ใบขอตรวจงาน และ Punch List ใช้ไฟล์เดิม เปลี่ยนแค่ CSS)
const LAB_SECTIONS = ["purchase", "desktop", "todo", "approve", "self", "store", "work", "rebar", "pm", "buy", "sales", "saraban", "subcontract", "master"];
// แถบสถานะของเครื่อง = สีพื้นหน้า (--ss-bg ใน styles/13-mobile-lab.css) ตามโหมดสี
const PAGE = { light: "#f3f3f7", dark: "#121212" };

function saved() {
	try {
		return localStorage.getItem(KEY) !== "0";
	} catch {
		return true;
	}
}
export const lab = ref(saved());
export function set_lab(value) {
	lab.value = value;
	try {
		if (value) localStorage.removeItem(KEY);
		else localStorage.setItem(KEY, "0");
	} catch {
		// เก็บไม่ได้ (โหมดส่วนตัว) ใช้เฉพาะหน้านี้
	}
}

const mq = window.matchMedia("(max-width: 767px)");
const narrow = ref(mq.matches);
mq.addEventListener("change", () => (narrow.value = mq.matches));
export const lab_on = computed(
	() => (lab.value || STAFF) && narrow.value && LAB_SECTIONS.includes(state.section) && (state.section !== "desktop" || app.key === "site")
);
// มือถือที่ใช้แบบใหม่ ไม่ว่าอยู่หมวดไหน
export const lab_phone = () => (lab.value || STAFF) && narrow.value;

// AppShell เรียกครั้งเดียว: html[data-lab] (CSS) + สีแถบสถานะของเครื่องให้ต่อกับหัว
export function install_lab() {
	const root = document.documentElement;
	const apply_theme = window.__consbiz_theme;
	const paint = () => {
		apply_theme?.();
		const meta = document.getElementById("theme-color");
		if (meta && lab_on.value) meta.content = PAGE[root.dataset.theme === "dark" ? "dark" : "light"];
	};
	window.__consbiz_theme = paint;
	// www/*.html ฟังโหมดสีของเครื่องด้วยฟังก์ชันเดิม: ทาสีพื้นของแบบใหม่ทับหลังจากนั้น
	const dark = window.matchMedia("(prefers-color-scheme: dark)");
	const repaint = () => setTimeout(paint);
	dark.addEventListener("change", repaint);
	const stop = watch(
		lab_on,
		(on) => {
			if (on) root.dataset.lab = "";
			else delete root.dataset.lab;
			paint();
		},
		{ immediate: true }
	);
	return () => {
		stop();
		dark.removeEventListener("change", repaint);
		delete root.dataset.lab;
		window.__consbiz_theme = apply_theme;
	};
}

// ภาพเคลื่อนไหวตอนเปิดเล่นครั้งแรกของแต่ละหน้าเท่านั้น กลับมาหน้าเดิมไม่เล่นซ้ำ
const played = new Set();
export function first_play(key) {
	if (played.has(key)) return false;
	played.add(key);
	return true;
}
