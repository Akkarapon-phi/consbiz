<!-- บัญชีของฉัน > การแสดงผล (avatar > บัญชีของฉัน, ตกลง 2026-11-18): โหมดสี ตามเครื่อง / สว่าง / มืด
     + ความกว้างเนื้อหา พอดี / เต็มจอ (2026-12-18) ทั้งสองค่าจำในเครื่องนี้ (shared/theme.js) -->
<template>
	<div class="ss-settings-form">
		<div class="ss-settings-form-inner">
			<header class="as-head">
				<h2>การแสดงผล</h2>
				<p>ค่าที่เลือกใช้กับเครื่องนี้เท่านั้น</p>
			</header>
			<div class="as-row">
				<div class="as-label">
					<b>โหมดสี</b>
					<small>ตามเครื่อง = สว่าง/มืดตามที่ตั้งในโทรศัพท์หรือคอมพิวเตอร์</small>
				</div>
				<div class="as-themes" role="radiogroup" aria-label="โหมดสี">
					<button
						v-for="t in OPTIONS"
						:key="t.value"
						type="button"
						class="as-theme"
						:class="{ 'is-active': theme === t.value }"
						role="radio"
						:aria-checked="theme === t.value"
						@click="pick(t.value)"
					>
						<span class="as-swatch" :class="`as-swatch--${t.value}`"></span>
						<span>{{ t.label }}</span>
					</button>
				</div>
			</div>
			<div class="as-row">
				<div class="as-label">
					<b>ความกว้างเนื้อหา</b>
					<small>พอดี = ฟอร์มและเอกสารกว้างพออ่านง่ายและอยู่กลางจอ / เต็มจอ = ทุกหน้ายืดเต็มความกว้างจอ (ใช้กับจอกว้าง)</small>
				</div>
				<div class="as-themes" role="radiogroup" aria-label="ความกว้างเนื้อหา">
					<button
						v-for="w in WIDTH_OPTIONS"
						:key="w.value"
						type="button"
						class="as-theme"
						:class="{ 'is-active': width === w.value }"
						role="radio"
						:aria-checked="width === w.value"
						@click="pick_width(w.value)"
					>
						<span class="as-swatch as-swatch--width" :class="`as-swatch--${w.value}`"><i></i></span>
						<span>{{ w.label }}</span>
					</button>
				</div>
			</div>
			<div v-if="!STAFF" class="as-row">
				<div class="as-label">
					<b id="lab-label">หน้าตามือถือแบบใหม่</b>
					<small>หน้าแรก จัดซื้อ งาน อนุมัติ และพนักงาน บนจอมือถือ ปิด = กลับไปแบบเดิม</small>
				</div>
				<button type="button" class="ss-switch" role="switch" aria-labelledby="lab-label" :aria-checked="lab" @click="set_lab(!lab)">
					<span class="ss-switch-track" aria-hidden="true"><i></i></span>
				</button>
			</div>
		</div>
	</div>
</template>

<script setup>
import { ref } from "vue";
import { get_theme, get_width, set_theme, set_width } from "../../theme.js";
import { lab, set_lab } from "../../mobile/lab.js";
import { STAFF } from "../../staff.js";

const OPTIONS = [
	{ value: "auto", label: "ตามเครื่อง" },
	{ value: "light", label: "สว่าง" },
	{ value: "dark", label: "มืด" },
];
const theme = ref(get_theme());
function pick(value) {
	theme.value = value;
	set_theme(value);
}

const WIDTH_OPTIONS = [
	{ value: "fit", label: "พอดี" },
	{ value: "full", label: "เต็มจอ" },
];
const width = ref(get_width());
function pick_width(value) {
	width.value = value;
	set_width(value);
}
</script>

<style scoped>
.as-head h2 { margin: 0; font-size: var(--ss-fs-xl); font-weight: 650; }
.as-head p { margin: 4px 0 0; color: var(--ss-muted); font-size: var(--ss-fs); }
.as-row {
	display: flex;
	align-items: center;
	gap: 14px;
	padding: 14px 0;
	border-bottom: 1px solid var(--ss-border);
}
.as-label { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 3px; }
.as-label b { font-weight: 600; }
.as-label small { color: var(--ss-muted); font-size: var(--ss-fs-sm); }
.as-themes { display: flex; gap: 10px; flex: none; }
.as-theme {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 6px;
	padding: 6px;
	background: var(--ss-field);
	border-radius: 14px;

	color: var(--ss-text-2);
	font-size: var(--ss-fs-sm);
	cursor: pointer;
}
.as-theme.is-active { background: var(--ss-brand-soft); color: var(--ss-text); font-weight: 600; }
.as-swatch { display: block; width: 72px; height: 44px; border-radius: 9px; box-shadow: var(--ss-shadow-sm); }
.as-swatch--light { background: linear-gradient(var(--ss-preview-navy) 0 30%, var(--ss-preview-light) 30%); }
.as-swatch--dark { background: linear-gradient(var(--ss-preview-navy) 0 30%, var(--ss-preview-dark) 30%); }
.as-swatch--auto { background: linear-gradient(90deg, transparent 50%, var(--ss-preview-dark) 50%), linear-gradient(var(--ss-preview-navy) 0 30%, var(--ss-preview-light) 30%); }
/* ตัวอย่างความกว้าง: แถบบนกรมท่า + กล่องเนื้อหา (พอดี = กลางแคบ / เต็มจอ = เต็มกว้าง) */
.as-swatch--width {
	position: relative;
	background: linear-gradient(var(--ss-preview-navy) 0 30%, var(--ss-preview-light) 30%);
}
.as-swatch--width i {
	position: absolute;
	top: 40%;
	bottom: 12%;
	border-radius: 3px;
	background: var(--ss-brand-soft);
	box-shadow: inset 0 0 0 1px var(--ss-border);
}
.as-swatch--fit i { left: 28%; right: 28%; }
.as-swatch--full i { left: 8%; right: 8%; }
@media (max-width: 767px) {
	.as-row { flex-direction: column; align-items: stretch; }
	.as-themes { justify-content: space-between; }
	.as-theme { flex: 1; }
	.as-swatch { width: 100%; }
}
</style>
