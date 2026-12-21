<template>
	<HtmlViewer
		v-if="format || html_url"
		:open="html_open"
		:html="print_html"
		:width="page_w"
		:height="page_h"
		:document_kind="doctype || 'doc'"
		fit_height
		:name="name"
		:title="title"
		:fetch_file="fetch_pdf"
		:file_key="`${doctype || ''}|${name || ''}|${format || ''}|${html_url || ''}|${copies.join(',')}`"
		@close="close_html"
	>
		<template #tools>
			<template v-if="with_copies">
				<label v-for="c in COPY_OPTIONS" :key="c.value" class="ss-checkline ss-pdf-check">
					<input
						type="checkbox"
						:checked="copies.includes(c.value)"
						:disabled="copies.length === 1 && copies.includes(c.value)"
						@change="toggle_copy(c.value)"
					/>
					<span>{{ c.label }}</span>
				</label>
			</template>
		</template>
	</HtmlViewer>

	<PdfViewer
		:open="pdf"
		:url="pdf_url"
		:name="name"
		:title="title"
		@close="pdf = false"
	/>
</template>

<script setup>
import { onBeforeUnmount, ref } from "vue";
import HtmlViewer from "../components/HtmlViewer.vue";
import PdfViewer from "../components/PdfViewer.vue";
import { show_error } from "../api.js";

const props = defineProps({
	doctype: String,
	name: String,
	title: String,
	format: String,
	pdf_url: String,
	html_url: String,
	with_copies: { type: Boolean, default: false }, // true = แบบที่เลือกต้นฉบับ/สำเนาได้ (COPIES_FORMATS)
	fast_pdf: Boolean, // true = แบบ HTML_FORMATS (สร้าง PDF เร็วผ่าน site_docs.html_format_pdf)
	landscape: Boolean, // A4 แนวนอน (print_html.landscape เช่น ใบลงเวลาคนงาน)
	no_letterhead: Boolean,
});
const pdf = ref(false);
defineExpose({ print });

// ---------------------------------------------------------------- พิมพ์
// เอกสารที่มี format หรือ html_url = หน้าตัวอย่าง iframe (/printview หรือ html_url) รองรับทั้ง paginate.js,
// Print Designer, หนังสือรับรอง 50 ทวิ และแบบมาตรฐาน/print_style.html ส่วนแชร์/ดาวน์โหลด PDF สร้างเบื้องหลัง
const MM_TO_PX = 96 / 25.4;
const page_w = ref(Math.round(210 * MM_TO_PX));
const page_h = ref(Math.round(297 * MM_TO_PX));
function print() {
	if (props.format || props.html_url) open_html();
	else if (props.pdf_url) pdf.value = true;
}
const html_open = ref(false);
const print_html = ref("");

function parse_page_size(html, fallback_landscape) {
	// 1. paginate.js (เช่น ใบลงเวลาคนงาน data-page="297 210")
	const data_page = html.match(/data-page=["']\s*([\d.]+)\s+([\d.]+)\s*["']/i);
	if (data_page) return { w_mm: parseFloat(data_page[1]), h_mm: parseFloat(data_page[2]) };

	// 2. Print Designer (.print-format { page-width: ...mm; page-height: ...mm; })
	// ตรวจก่อน @page เพราะ Print Designer ปล่อย @page หลายบล็อก (เช่น ซอง DL 220x110mm)
	const pd_w = html.match(/page-width:\s*([\d.]+)\s*mm/i);
	const pd_h = html.match(/page-height:\s*([\d.]+)\s*mm/i);
	if (pd_w && pd_h) return { w_mm: parseFloat(pd_w[1]), h_mm: parseFloat(pd_h[1]) };

	// 3. @page บล็อกสุดท้ายที่ระบุขนาด
	const page_rules = [...html.matchAll(/@page\s*\{([^}]*)\}/gi)];
	for (let i = page_rules.length - 1; i >= 0; i--) {
		const rule = page_rules[i][1];
		const mm = rule.match(/size:\s*([\d.]+)\s*mm\s+([\d.]+)\s*mm/i);
		if (mm) return { w_mm: parseFloat(mm[1]), h_mm: parseFloat(mm[2]) };
		if (/size:\s*a4\s+landscape/i.test(rule)) return { w_mm: 297, h_mm: 210 };
		if (/size:\s*a4/i.test(rule)) return { w_mm: 210, h_mm: 297 };
	}

	// 4. ค่าเริ่มต้นตาม prop landscape
	return fallback_landscape ? { w_mm: 297, h_mm: 210 } : { w_mm: 210, h_mm: 297 };
}

function build_print_fix(html, h_mm) {
	const common = `
.action-banner { display: none !important; }
html, body { margin: 0 !important; padding: 0 !important; background: #fff !important; }
.print-format-gutter { margin: 0 !important; padding: 0 !important; background: #fff !important; }
@media screen {
	html, body, .print-format-gutter { background: #e9ebef !important; }
}`;
	let family_css;
	if (/\bec-sheet\b/.test(html)) {
		family_css = `
@media screen {
	.print-format { margin: 0 !important; padding: 0 !important; max-width: none !important; width: auto !important;
		min-height: 0 !important; box-shadow: none !important; border-radius: 0 !important; background: none !important; }
	.ec-sheet { margin: 0 0 14px; box-shadow: 0 1px 6px rgba(0,0,0,.18); }
	.ec-sheet:last-child { margin-bottom: 0; }
}`;
	} else {
		const full_bleed = /#__print_designer\b/.test(html) || /\bo_report_withholding_tax_cert\b/.test(html);
		const pad = full_bleed ? "padding: 0 !important;" : "box-sizing: border-box !important; padding: 8mm 10mm 10mm !important;";
		family_css = `
@media screen {
	.print-format { display: flow-root !important; margin: 0 !important; ${pad} max-width: none !important;
		width: 100% !important; min-height: ${h_mm}mm !important; box-shadow: 0 1px 6px rgba(0,0,0,.18) !important;
		border-radius: 0 !important; background: white !important; }
}
@media print {
	.print-format { margin: 0 !important; padding: 0 !important; max-width: none !important;
		min-height: 0 !important; box-shadow: none !important; background: white !important; }
}`;
	}
	return `<style>${common}${family_css}\n</style>`;
}

// ฉบับที่พิมพ์ (ติ๊กในหน้าตัวอย่าง อย่างน้อย 1 ฉบับ) ต้นฉบับ + สำเนา = ไฟล์เดียว เลขหน้านับใหม่ต่อฉบับ (purchase_order_print.copies_of)
const COPY_OPTIONS = [
	{ value: "original", label: "ต้นฉบับ" },
	{ value: "copy", label: "สำเนา" },
];
const copies = ref(["original"]);
function toggle_copy(value) {
	const next = copies.value.includes(value) ? copies.value.filter((v) => v !== value) : [...copies.value, value];
	if (!next.length) return;
	copies.value = COPY_OPTIONS.map((c) => c.value).filter((v) => next.includes(v));
	open_html();
}
const print_args = () => {
	const args = {
		doctype: props.doctype,
		name: props.name,
		format: props.format,
		no_letterhead: props.no_letterhead ? "1" : "0",
	};
	if (props.with_copies) args.copies = copies.value.join(",");
	return args;
};
// แชร์/ดาวน์โหลด PDF:
// - with_copies = download_pdf ผ่าน Chrome (ส่ง ?copies=)
// - fast_pdf = HTML_FORMATS ฝังฟอนต์เอง (site_docs.html_format_pdf) เร็วกว่า download_pdf มาก
// - pdf_url = endpoint เฉพาะ (เช่น Print Designer / Self-Service slip_pdf)
// - ไม่มีเลย = download_pdf มาตรฐาน
const fetch_pdf = () => {
	if (props.with_copies) {
		return fetch(
			`/api/method/frappe.utils.print_format.download_pdf?${new URLSearchParams({ ...print_args(), pdf_generator: "chrome" })}`,
			{ credentials: "same-origin" }
		);
	}
	if (props.fast_pdf) {
		const args = { doctype: props.doctype, name: props.name };
		if (props.format) args.print_format = props.format;
		return fetch(`/api/method/consbiz.site_docs.html_format_pdf?${new URLSearchParams(args)}`, {
			credentials: "same-origin",
		});
	}
	if (props.pdf_url) return fetch(props.pdf_url, { credentials: "same-origin" });
	return fetch(`/api/method/frappe.utils.print_format.download_pdf?${new URLSearchParams(print_args())}`, {
		credentials: "same-origin",
	});
};
let preview_request = 0;
function close_html() {
	preview_request++;
	html_open.value = false;
}
onBeforeUnmount(close_html);

async function open_html() {
	const request = ++preview_request;
	const url = props.html_url || `/printview?${new URLSearchParams(print_args())}`;
	try {
		const res = await fetch(url, { credentials: "same-origin" });
		if (!res.ok) throw new Error(`เปิดหน้าพิมพ์ไม่สำเร็จ (${res.status})`);
		let html = await res.text();
		if (request !== preview_request) return;
		const { w_mm, h_mm } = parse_page_size(html, props.landscape);
		page_w.value = Math.round(w_mm * MM_TO_PX);
		page_h.value = Math.round(h_mm * MM_TO_PX);
		// ลิงก์ CSS/ฟอนต์/ไฟล์แบบ URL เต็มของไซต์ (get_url: อาจมีพอร์ต เช่น :8000) แปลงเป็น origin ของผู้ใช้
		// ไม่แตะ URL ภายนอกอย่าง fonts.googleapis.com / fonts.gstatic.com
		html = html.replace(
			/(url\(["']?|src=["']|href=["'])https?:\/\/[^/"'\s)]+(\/(?:assets|files|private\/files)\/)/gi,
			`$1${location.origin}$2`
		);
		html = html.replace(/<head([^>]*)>/i, `<head$1><base href="${location.origin}/">`);
		html = html.replace(/<\/head>/i, `${build_print_fix(html, h_mm)}</head>`);
		print_html.value = html;
		html_open.value = true;
	} catch (error) {
		if (request === preview_request) show_error(error);
	}
}
</script>
