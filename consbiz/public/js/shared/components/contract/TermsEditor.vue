<!-- เนื้อหาสัญญา (แม่แบบ / เฉพาะฉบับ) แบบกระดาษ (ตกลง 2026-12-19, เดิม 2026-11-18): ช่องแก้คือกระดาษ A4 ตามรูปแบบหน้ากระดาษของสัญญา
     (ฟอนต์ ขนาด ระยะบรรทัด ขอบ ย่อหน้าจริง = ตัดบรรทัดตรงกับตอนพิมพ์) ย่อทั้งแผ่นเมื่อพื้นที่แคบ เส้นแดง = ขึ้นหน้าใหม่โดยประมาณ
     (หน้าจริงดูที่ตัวอย่างก่อนพิมพ์ ContractPreview) ตัวแปร {{ key }} แสดงเป็นป้าย (เก็บเป็นข้อความ {{ key }} เหมือนเดิม)
     ตัวแปรตาราง (variables[].block) = กล่องที่ระบบสร้าง แก้ข้างในไม่ได้ ปุ่ม "แสดงค่าจริง" ใช้ values (ค่าจาก contract_terms.preview_values)
     ข้อย่อย 1.1 ใช้ปุ่มเยื้อง (ql-indent-N) ตัวแปรแทนค่าตอนพิมพ์ที่ server (consbiz/contract_terms.py) -->
<template>
	<div
		ref="root"
		class="ec-editor ec-editor--paper"
		:class="[
			`ec-editor--${layout_value.indent_style}`,
			{ 'is-values': show_values && values, 'is-justify': layout_value.text_align === 'justify', 'has-breaks': breaks_css },
		]"
		:style="paper_style"
	>
		<RichEditor
			ref="editor"
			:model-value="modelValue"
			label="เนื้อหาสัญญา"
			placeholder="พิมพ์เนื้อหาสัญญา"
			doc_tools
			:disabled="disabled"
			:to_view="to_view"
			:from_view="from_view"
			@update:model-value="$emit('update:modelValue', $event)"
		>
			<template #tools>
				<span class="ec-tools-end">
					<button
						v-if="values"
						type="button"
						class="ss-rich-tool ec-tool-text"
						:class="{ 'is-on': show_values }"
						:aria-pressed="show_values"
						title="แสดงข้อมูลจริงของสัญญาแทนชื่อข้อมูล"
						@mousedown.prevent="show_values = !show_values"
					>
						<Icon name="eye" :size="14" /><span>แสดงค่าจริง</span>
					</button>
					<button
						v-if="!disabled"
						ref="menu_btn"
						type="button"
						class="ss-rich-tool ec-insert"
						title="แทรกข้อมูลของสัญญา (แทนค่าตอนพิมพ์)"
						@mousedown.prevent="menu = !menu"
					>
						<Icon name="plus" :size="14" /><span>แทรกข้อมูล</span>
					</button>
				</span>
			</template>
		</RichEditor>
		<p class="ec-paper-note">
			<span class="ec-paper-break" aria-hidden="true"></span>
			<template v-if="breaks_css">เส้นแดง = ขึ้นหน้าใหม่ (ตรงกับตัวอย่างก่อนพิมพ์) · รวม {{ pages }} หน้า</template>
			<template v-else-if="preview">กำลังคำนวณการแบ่งหน้า…</template>
			<template v-else>เส้นแดง = ขึ้นหน้าใหม่โดยประมาณ หน้าจริงดูที่ตัวอย่างก่อนพิมพ์</template>
		</p>
		<DockMenu :open="menu" :anchor="menu_btn" :groups="groups" placement="below-start" @close="menu = false" />
	</div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import Icon from "../Icon.vue";
import DockMenu from "../DockMenu.vue";
import RichEditor from "../RichEditor.vue";
import { post } from "../../api.js";
import { measure_breaks } from "./page_breaks.js";

const props = defineProps({
	modelValue: { type: String, default: "" },
	variables: { type: Array, default: () => [] },
	disabled: Boolean,
	// รูปแบบหน้ากระดาษของสัญญา/แม่แบบ (contract_terms.LAYOUT) object หรือ JSON
	layout: { type: [Object, String], default: null },
	// ค่าจริงของตัวแปร (key → ข้อความ, ตาราง = HTML) null = ไม่มีปุ่มแสดงค่าจริง
	values: { type: Object, default: null },
	// ข้อมูลเดียวกับ ContractPreview (contract_terms.preview) ให้ = เส้นขึ้นหน้าใหม่จริง ไม่ให้ = เส้นโดยประมาณ
	preview: { type: Object, default: null },
});
defineEmits(["update:modelValue"]);

const MM = 96 / 25.4;
const DEFAULT_LAYOUT = {
	font: "Sarabun",
	font_size: 16,
	line_height: 1.5,
	margin_top: 25,
	margin_bottom: 20,
	margin_left: 30,
	margin_right: 20,
	indent_style: "first_line",
	indent_cm: 1.25,
	letterhead: 1,
	footer_sign: 1,
	text_align: "left",
};
const FONT_FAMILY = { Sarabun: '"EC Sarabun", "Noto Sans Thai", sans-serif', "Noto Sans Thai": '"Noto Sans Thai", sans-serif' };

const root = ref(null);
const editor = ref(null);
const menu_btn = ref(null);
const menu = ref(false);
const show_values = ref(false);
const zoom = ref(1);

const layout_value = computed(() => {
	let v = props.layout;
	if (typeof v === "string") {
		try {
			v = JSON.parse(v || "{}");
		} catch {
			v = {};
		}
	}
	return { ...DEFAULT_LAYOUT, ...(v || {}) };
});

// ความสูงเนื้อหาต่อหน้า (มม.) โดยประมาณ: กระดาษ - ขอบ - หัวกระดาษบริษัท (~27, โลโก้กลาง ~41) - ท้ายกระดาษ (ช่องลงชื่อ ~19 / เลขหน้า ~11)
// หน้าแรกมีชื่อเอกสาร + เลขที่/วันที่ (ไม่อยู่ในช่องแก้) กินที่ประมาณ 3.2 บรรทัด
const page_body_mm = computed(() => {
	const l = layout_value.value;
	// หัวกระดาษโลโก้กลาง (โลโก้อยู่บนชื่อ) สูงขึ้นอีก ~14 มม.
	const head = l.letterhead ? (l.head_logo !== 0 && l.head_align === "center" ? 41 : 27) : 0;
	return 297 - l.margin_top - l.margin_bottom - head - (l.footer_sign ? 19 : 11);
});
const paper_style = computed(() => {
	const l = layout_value.value;
	const line_mm = (l.font_size * l.line_height * 25.4) / 72;
	return {
		"--ec-font": FONT_FAMILY[l.font] || FONT_FAMILY.Sarabun,
		"--ec-size": `${l.font_size}pt`,
		"--ec-line": l.line_height,
		"--ec-pad": `${l.margin_top}mm ${l.margin_right}mm ${l.margin_bottom}mm ${l.margin_left}mm`,
		"--ec-indent": `${l.indent_cm}cm`,
		"--ec-page": `${Math.max(40, page_body_mm.value)}mm`,
		"--ec-first": `${-line_mm * 3.2}mm`,
		"--ec-zoom": zoom.value,
		...(breaks_css.value ? { "--ec-breaks": breaks_css.value } : {}),
	};
});

// ---------------------------------------------------------------- ป้ายตัวแปร ({{ key }} ↔ ป้ายในช่อง)
const VAR_RE = /\{\{(?:\s|&nbsp;| )*([A-Za-z_][A-Za-z0-9_]*)(?:\s|&nbsp;| )*\}\}/g;
const by_key = computed(() => Object.fromEntries(props.variables.map((v) => [v.key, v])));
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

function chip(key) {
	const v = by_key.value[key];
	if (!v) return null;
	if (v.block)
		return (
			`<div class="ec-chip-block" contenteditable="false" data-var="${key}">` +
			`<span class="ec-chip-tag">${esc(v.label)} · ระบบสร้างจากข้อมูลสัญญา</span>` +
			`<div class="ec-chip-body"></div></div>`
		);
	return (
		`<span class="ec-chip" contenteditable="false" data-var="${key}">` +
		`<span class="ec-chip-k">${esc(v.label)}</span><span class="ec-chip-v"></span></span>`
	);
}

function to_view(html) {
	// ตัวแปรตาราง: ย่อหน้าที่มีแต่ตัวแปรนั้น → กล่อง (ตารางอยู่ใน <p> ไม่ได้)
	const out = html
		.replace(/<p[^>]*>\s*\{\{(?:\s|&nbsp;| )*([A-Za-z_][A-Za-z0-9_]*)(?:\s|&nbsp;| )*\}\}\s*(?:<br\s*\/?>)?<\/p>/g, (m, key) =>
			by_key.value[key]?.block ? chip(key) : m
		)
		.replace(VAR_RE, (m, key) => (by_key.value[key] && !by_key.value[key].block ? chip(key) : m));
	nextTick(fill_values);
	return out;
}

function from_view(html) {
	if (!html.includes("data-var")) return html;
	const box = document.createElement("div");
	box.innerHTML = html;
	box.querySelectorAll("[data-var]").forEach((el) => {
		const text = `{{ ${el.dataset.var} }}`;
		if (el.classList.contains("ec-chip-block")) {
			const p = document.createElement("p");
			p.textContent = text;
			el.replaceWith(p);
		} else el.replaceWith(document.createTextNode(text));
	});
	return box.innerHTML;
}

// ค่าจริงในป้าย/ตาราง (แก้ DOM ตรง ๆ ไม่ส่งค่าใหม่ออก) ไม่มีค่า = ป้ายเส้นจุด
function fill_values() {
	const area = editor.value?.area;
	if (!area) return;
	const values = props.values || {};
	area.querySelectorAll(".ec-chip").forEach((el) => {
		const v = el.querySelector(".ec-chip-v");
		const text = values[el.dataset.var] || "";
		if (v && v.textContent !== text) v.textContent = text;
		el.classList.toggle("is-empty", !text);
	});
	area.querySelectorAll(".ec-chip-block").forEach((el) => {
		const body = el.querySelector(".ec-chip-body");
		// HTML ของตารางสร้างที่ server (escape แล้ว, subcontract_terms.items_table)
		const html = values[el.dataset.var] || "";
		if (body && body.dataset.html !== html) {
			body.innerHTML = html || '<p class="ec-chip-empty">ไม่มีข้อมูล (ตารางนี้จะไม่แสดงตอนพิมพ์)</p>';
			body.dataset.html = html;
		}
	});
}
watch(() => props.values, fill_values, { deep: true });

const groups = computed(() => {
	const insert = (v) => {
		if (v.block) editor.value?.insert_html(chip(v.key) + "<p><br></p>");
		else editor.value?.insert_html(chip(v.key) + "&nbsp;");
		nextTick(fill_values);
	};
	const inline = props.variables.filter((v) => !v.block);
	const blocks = props.variables.filter((v) => v.block);
	return [
		{
			label: "แทรกตรงเคอร์เซอร์ (แทนค่าตอนพิมพ์)",
			items: inline.map((v) => ({
				key: v.key,
				label: v.label,
				sub: props.values?.[v.key] || v.sample || `{{ ${v.key} }}`,
				onclick: () => insert(v),
			})),
		},
		...(blocks.length
			? [
					{
						label: "ตาราง (ระบบสร้างจากข้อมูลสัญญา)",
						items: blocks.map((v) => ({ key: v.key, label: v.label, icon: "list", onclick: () => insert(v) })),
					},
			  ]
			: []),
	];
});

// ฟอนต์ Sarabun ของกระดาษ (ไฟล์เดียวกับที่ PDF ฝัง contract_terms.FONTS) ประกาศครั้งเดียวต่อหน้า:
// esbuild ของ Frappe แปลง url("/assets/...") ใน CSS ไม่ได้ จึงใส่ <style> เอง
function ensure_fonts() {
	if (document.getElementById("ec-sarabun-faces")) return;
	const THAI = "U+02D7, U+0303, U+0331, U+0E01-0E5B, U+200C-200D, U+25CC";
	const faces = [];
	for (const [weight, style] of [["400", "normal"], ["700", "normal"], ["400", "italic"], ["700", "italic"]])
		for (const [subset, range] of [["thai", THAI], ["latin", ""]])
			faces.push(
				`@font-face { font-family: "EC Sarabun"; font-weight: ${weight}; font-style: ${style}; font-display: swap; ` +
					`src: url("/assets/consbiz/fonts/sarabun/sarabun-${subset}-${weight}-${style}.woff2") format("woff2");` +
					(range ? ` unicode-range: ${range};` : "") +
					" }"
			);
	const el = document.createElement("style");
	el.id = "ec-sarabun-faces";
	el.textContent = faces.join("\n");
	document.head.appendChild(el);
}

// ---------------------------------------------------------------- เส้นขึ้นหน้าใหม่จริง (page_breaks.js)
// ผลวัด = ย่อหน้าที่ index ของเนื้อหา + ลึกจากบนย่อหน้า (px ตอนพิมพ์ = px ในกระดาษก่อนย่อ) วาดเป็นพื้นหลังของช่อง (ไม่แทรกอะไรในเนื้อหา)
const measured = ref(null);
const breaks_css = ref("");
const pages = computed(() => measured.value?.pages || 1);
let breaks_timer = null;
let breaks_seq = 0;

async function refresh_breaks() {
	if (!props.preview) return;
	const mine = ++breaks_seq;
	try {
		const html = await post("consbiz.contract_terms.preview", { data: JSON.stringify(props.preview) });
		const res = await measure_breaks(html);
		if (mine !== breaks_seq) return;
		measured.value = res;
		draw_breaks();
	} catch {
		if (mine === breaks_seq) measured.value = null;
		draw_breaks();
	}
}

function draw_breaks() {
	const area = editor.value?.area;
	const res = measured.value;
	if (!area || !res) {
		breaks_css.value = "";
		return;
	}
	const box = area.getBoundingClientRect();
	const z = box.width / (area.offsetWidth || 1) || 1;
	const kids = area.children;
	const RED = "rgba(196, 43, 61, 0.65)";
	const lines = [];
	for (const b of res.breaks) {
		const el = kids[b.index];
		if (!el) continue;
		const y = Math.round((el.getBoundingClientRect().top - box.top) / z + b.offset);
		lines.push(`linear-gradient(${RED}, ${RED}) 0 ${y - 1}px / 100% 1.5px no-repeat border-box`);
	}
	// ไม่มีหน้าใหม่ = ยังวาดพื้นขาว (has-breaks) ไม่กลับไปเส้นโดยประมาณ
	breaks_css.value = lines.length ? lines.join(", ") : "linear-gradient(transparent, transparent)";
}

watch(
	() => JSON.stringify(props.preview),
	() => {
		clearTimeout(breaks_timer);
		breaks_timer = setTimeout(refresh_breaks, 800);
	}
);
// ความสูงย่อหน้าในช่องเปลี่ยน (พิมพ์/สลับค่าจริง/ย่อกระดาษ) = วาดเส้นใหม่ตามตำแหน่งย่อหน้า (ผลวัดเดิม)
let resize_breaks = null;

// ---------------------------------------------------------------- ย่อกระดาษให้พอดีพื้นที่ (ตัดบรรทัดเท่าเดิม)
let observer = null;
function fit() {
	const width = root.value?.clientWidth || 0;
	if (!width) return;
	zoom.value = Math.min(1, (width - 24) / (210 * MM));
}
onMounted(() => {
	ensure_fonts();
	observer = new ResizeObserver(fit);
	observer.observe(root.value);
	fit();
	fill_values();
	if (props.preview) {
		refresh_breaks();
		resize_breaks = new ResizeObserver(() => draw_breaks());
		if (editor.value?.area) resize_breaks.observe(editor.value.area);
	}
});
watch(show_values, () => nextTick(draw_breaks));
onBeforeUnmount(() => {
	observer?.disconnect();
	resize_breaks?.disconnect();
	clearTimeout(breaks_timer);
});
</script>
