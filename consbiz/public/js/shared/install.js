// ปุ่มติดตั้งแอป ConsERP (PWA, ตกลง 2026-11-25): การ์ดบนหน้าแรก (InstallCard.vue) + เมนู avatar (AppShell.vue)
// Android / คอมพิวเตอร์ (Chrome, Edge, Samsung Internet): เก็บ beforeinstallprompt ไว้ แตะปุ่ม = หน้าต่างติดตั้งของเบราว์เซอร์
//   www/*.html จับ event ไว้ที่ window.__consbiz_install ก่อน bundle โหลด (event มาครั้งเดียว อาจมาก่อน)
// iPhone / iPad: เว็บติดตั้งเองไม่ได้ แตะปุ่ม = แผ่นวิธี "เพิ่มไปยังหน้าจอโฮม" (install.help)
// เปิดอยู่ในแอปที่ติดตั้งแล้ว / หน้าที่ไม่มี manifest (ผู้รับเหมา) / เบราว์เซอร์ที่ติดตั้งไม่ได้ = ไม่แสดงปุ่ม
import { computed, reactive } from "vue";

const DISMISS_KEY = "consbiz.install.dismissed";

const is_ios = () =>
	/iphone|ipad|ipod/i.test(navigator.userAgent) ||
	(navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
const standalone = () =>
	window.matchMedia?.("(display-mode: standalone)").matches || navigator.standalone === true;
const has_manifest = () => !!document.querySelector('link[rel="manifest"]');

function read_dismissed() {
	try {
		return localStorage.getItem(DISMISS_KEY) === "1";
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
	dismissed: read_dismissed(),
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
export function dismiss_install() {
	install.dismissed = true;
	try {
		localStorage.setItem(DISMISS_KEY, "1");
	} catch {
		// ปิดได้เฉพาะครั้งนี้
	}
}
