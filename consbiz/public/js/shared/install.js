// ปุ่มติดตั้งแอป ConsERP (PWA, ตกลง 2026-11-25): การ์ดบนหน้าแรก (InstallCard.vue) + เมนู avatar (AppShell.vue)
// Android / คอมพิวเตอร์ (Chrome, Edge, Samsung Internet): เก็บ beforeinstallprompt ไว้ แตะปุ่ม = หน้าต่างติดตั้งของเบราว์เซอร์
//   www/*.html จับ event ไว้ที่ window.__consbiz_install ก่อน bundle โหลด (event มาครั้งเดียว อาจมาก่อน)
// iPhone / iPad: เว็บติดตั้งเองไม่ได้ แตะปุ่ม = แผ่นวิธี "เพิ่มไปยังหน้าจอโฮม" (install.help)
// เปิดอยู่ในแอปที่ติดตั้งแล้ว / หน้าที่ไม่มี manifest (ผู้รับเหมา) / เบราว์เซอร์ที่ติดตั้งไม่ได้ = ไม่แสดงปุ่ม
import { computed, reactive } from "vue";
import { STAFF } from "./staff.js";

// สองแอพอยู่เว็บเดียวกันจึงใช้ localStorage ร่วมกัน: ปิดการ์ดของแอพหนึ่งต้องไม่ซ่อนของอีกแอพ
const DISMISS_KEY = STAFF ? "consbiz.staff.install.dismissed" : "consbiz.install.dismissed";
const STAFF_CARD_KEY = "consbiz.staff.card.dismissed";

const is_ios = () =>
	/iphone|ipad|ipod/i.test(navigator.userAgent) ||
	(navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
const standalone = () =>
	window.matchMedia?.("(display-mode: standalone)").matches || navigator.standalone === true;
const has_manifest = () => !!document.querySelector('link[rel="manifest"]');

function read_dismissed(key) {
	try {
		return localStorage.getItem(key) === "1";
	} catch {
		return false;
	}
}

export const install = reactive({
	prompt: window.__consbiz_install || null,
	installed: standalone(),
	ios: is_ios(),
	// iOS ใน Chrome/Edge/Firefox: ปุ่มแชร์อยู่บนแถบที่อยู่ ไม่ใช่แถบล่างแบบ Safari
	ios_other: /crios|edgios|fxios/i.test(navigator.userAgent),
	help: false,
	dismissed: read_dismissed(DISMISS_KEY),
	// การ์ดชวนติดตั้งแอพพนักงานในหน้าพนักงานของ ConsERP
	staff_dismissed: read_dismissed(STAFF_CARD_KEY),
});

window.addEventListener("beforeinstallprompt", (event) => {
	event.preventDefault();
	install.prompt = event;
});
window.addEventListener("appinstalled", () => {
	install.prompt = null;
	install.installed = true;
	install.help = false;
});

// "prompt" = ติดตั้งได้ทันที / "ios" = แสดงวิธีเพิ่มไปหน้าจอโฮม / null = ไม่แสดงปุ่ม
export const install_mode = computed(() => {
	if (install.installed || !has_manifest()) return null;
	if (install.prompt) return "prompt";
	if (install.ios) return "ios";
	return null;
});

export async function start_install() {
	if (install_mode.value === "ios") {
		install.help = true;
		return;
	}
	const event = install.prompt;
	if (!event) return;
	// prompt() ใช้ได้ครั้งเดียว ผู้ใช้กดยกเลิก = รอ beforeinstallprompt รอบใหม่
	install.prompt = null;
	window.__consbiz_install = null;
	await event.prompt();
	const choice = await event.userChoice.catch(() => null);
	if (choice?.outcome === "accepted") install.installed = true;
}

// ปิดการ์ดบนหน้าแรก (เมนู avatar ยังมีปุ่มติดตั้ง)
function remember(key) {
	try {
		localStorage.setItem(key, "1");
	} catch {
		// ปิดได้เฉพาะครั้งนี้
	}
}
export function dismiss_install() {
	install.dismissed = true;
	remember(DISMISS_KEY);
}
export function dismiss_staff_card() {
	install.staff_dismissed = true;
	remember(STAFF_CARD_KEY);
}
