// โหมดสี (ตกลง 2026-11-18): auto = ตามเครื่อง / light / dark จำในเครื่อง (คีย์เดียวกับ script ใน www/*.html ที่ตั้งก่อนวาดหน้า)
const KEY = "consbiz.theme";
export const THEMES = ["auto", "light", "dark"];

export function get_theme() {
	try {
		const value = localStorage.getItem(KEY);
		return THEMES.includes(value) ? value : "auto";
	} catch {
		return "auto";
	}
}

// ความกว้างเนื้อหา (ตกลง 2026-12-18): fit = จำกัดตามชนิดหน้า (DESIGN.md) / full = เต็มจอทุกหน้า
// จำในเครื่อง ตั้ง html[data-width="full"] (www/*.html ตั้งก่อนวาดหน้าด้วยคีย์เดียวกัน)
const WIDTH_KEY = "consbiz.width";
export const WIDTHS = ["fit", "full"];

export function get_width() {
	try {
		return localStorage.getItem(WIDTH_KEY) === "full" ? "full" : "fit";
	} catch {
		return "fit";
	}
}

export function set_width(value) {
	try {
		if (value === "full") localStorage.setItem(WIDTH_KEY, "full");
		else localStorage.removeItem(WIDTH_KEY);
	} catch {
		// เก็บไม่ได้ (โหมดส่วนตัว) ใช้เฉพาะหน้านี้
	}
	if (value === "full") document.documentElement.setAttribute("data-width", "full");
	else document.documentElement.removeAttribute("data-width");
}

export function set_theme(value) {
	try {
		if (value === "auto") localStorage.removeItem(KEY);
		else localStorage.setItem(KEY, value);
	} catch {
		// เก็บไม่ได้ (โหมดส่วนตัว) ใช้เฉพาะหน้านี้
	}
	if (window.__consbiz_theme) window.__consbiz_theme();
	if (value !== "auto") {
		document.documentElement.setAttribute("data-theme", value);
		document.documentElement.style.colorScheme = value;
	}
}
