<template>
	<HtmlViewer
		v-if="format"
		:open="html_open"
		:html="print_html"
		:width="landscape ? PRINT_H : PRINT_W"
		:height="landscape ? PRINT_W : PRINT_H"
		:document_kind="doctype"
		fit_height
		:name="name"
		:title="title"
		:fetch_file="fetch_pdf"
		:file_key="copies.join(',')"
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
	with_copies: { type: Boolean, default: true }, // false = แบบที่ไม่มีต้นฉบับ/สำเนา (เช่น รายงานประจำวัน)
	landscape: Boolean, // A4 แนวนอน (print_html.landscape เช่น ใบลงเวลาคนงาน)
});
const pdf = ref(false);
defineExpose({ print });

// ---------------------------------------------------------------- พิมพ์ (ตกลง 2026-11-19 ใช้จริง)
// แบบพิมพ์ที่ตั้งในแอปเป็น HTML ของ ConsERP (doc.print_html, ตั้งค่าจัดซื้อ > แบบฟอร์มพิมพ์ เช่น ใบสั่งซื้อรูปแบบที่ 4)
// = หน้าตัวอย่าง iframe ของหน้าพิมพ์ Frappe (/printview เอกสารแบ่งหน้าเองด้วย paginate.js) ติ๊กต้นฉบับ/สำเนา PDF แชร์/ดาวน์โหลด = แบบเดียวกันผ่าน Chrome
// แบบอื่น (Print Designer ฯลฯ) = PdfViewer ตามเดิม
const PRINT_W = 794;
const PRINT_H = 1123;
function print() {
	if (props.format) open_html();
	else if (props.pdf_url) pdf.value = true;
}
const html_open = ref(false);
const print_html = ref("");
const PRINT_FIX = `<style>
.action-banner { display: none !important; }
html, body { margin: 0 !important; padding: 0 !important; background: #fff !important; }
.print-format-gutter { margin: 0 !important; padding: 0 !important; background: #fff !important; }
@media screen {
	html, body, .print-format-gutter { background: #e9ebef !important; }
	.print-format { margin: 0 !important; padding: 0 !important; max-width: none !important; width: auto !important;
		min-height: 0 !important; box-shadow: none !important; border-radius: 0 !important; background: none !important; }
	.ec-sheet { margin: 0 0 14px; box-shadow: 0 1px 6px rgba(0,0,0,.18); }
}
</style>`;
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
const print_args = () => ({
	doctype: props.doctype,
	name: props.name,
	format: props.format,
	no_letterhead: "1",
	copies: copies.value.join(","),
});
// แบบ HTML ไม่มีต้นฉบับ/สำเนา (Daily Report, Daily Request) = PDF จาก HTML ที่ฝังฟอนต์เอง (site_docs.html_format_pdf) เร็วกว่า download_pdf มาก
const fetch_pdf = () =>
	props.with_copies
		? fetch(
				`/api/method/frappe.utils.print_format.download_pdf?${new URLSearchParams({ ...print_args(), pdf_generator: "chrome" })}`,
				{ credentials: "same-origin" }
			)
		: fetch(
				`/api/method/consbiz.site_docs.html_format_pdf?${new URLSearchParams({ doctype: props.doctype, name: props.name })}`,
				{ credentials: "same-origin" }
			);
let preview_request = 0;
function close_html() {
	preview_request++;
	html_open.value = false;
}
onBeforeUnmount(close_html);

async function open_html() {
	const request = ++preview_request;
	const q = new URLSearchParams(print_args());
	try {
		const res = await fetch(`/printview?${q}`, { credentials: "same-origin" });
		if (!res.ok) throw new Error(`เปิดหน้าพิมพ์ไม่สำเร็จ (${res.status})`);
		let html = await res.text();
		if (request !== preview_request) return;
		// ลิงก์ CSS/ฟอนต์แบบ path ของไซต์ต้องอ้างจากไซต์ (iframe ที่เขียนด้วย document.write ไม่มี URL ของตัวเอง)
		// ฟอนต์ใน Print Format อ้างด้วย URL เต็มของไซต์ (get_url: อาจมีพอร์ต เช่น :8000) ที่เบราว์เซอร์ผู้ใช้เข้าไม่ถึง = ตัวอักษรว่าง/ช้า
		html = html.replace(/url\((["']?)https?:\/\/[^/"')]+\/assets\//g, `url($1${location.origin}/assets/`);
		html = html.replace(/<head([^>]*)>/i, `<head$1><base href="${location.origin}/">`);
		html = html.replace(/<\/head>/i, `${PRINT_FIX}</head>`);
		print_html.value = html;
		html_open.value = true;
	} catch (error) {
		if (request === preview_request) show_error(error);
	}
}
</script>
