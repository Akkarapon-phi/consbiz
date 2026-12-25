<!-- แถบล่างของหน้าดูและฟอร์มเอกสารบนมือถือแบบใหม่ (ตกลง 2026-12-24): ยอดรวมติดจอ + ปุ่มคำสั่ง
     แตะยอด/ขีดด้านบน หรือปัดขึ้น = กางสรุปยอด ปัดลง/แตะนอกแถบ/Esc = หุบ -->
<template>
	<div class="m-barspace" :class="{ 'is-stacked': stacked }" aria-hidden="true"></div>
	<Teleport to="#ss-layer">
		<div ref="bar" class="ss-bottom-bar m-sumbar" @keydown.esc="open = false" @pointerdown="press">
			<button type="button" class="m-grip" :aria-label="open ? 'ย่อสรุปยอด' : 'กางสรุปยอด'" :aria-expanded="open" aria-controls="m-sum-more" @click="toggle"><i></i></button>
			<div id="m-sum-more" class="m-sum-more" :class="{ 'is-open': open }" :inert="!open">
				<div>
					<div class="m-sum-head">
						<h2>สรุปยอด</h2>
						<button v-if="discount" type="button" @click="run_discount">ส่วนลดท้ายบิล</button>
					</div>
					<dl class="m-sum">
						<div v-for="r in summary.rows" :key="r.label"><dt>{{ r.label }}</dt><dd>{{ money(r.value) }}</dd></div>
						<template v-if="summary.deductions?.length">
							<div class="is-grand"><dt>{{ summary.grand_label }}</dt><dd>{{ money(summary.grand) }}</dd></div>
							<div v-for="r in summary.deductions" :key="r.label"><dt>{{ r.label }}</dt><dd>{{ money(r.value) }}</dd></div>
						</template>
						<div v-if="has_net" class="is-grand"><dt>{{ summary.net_label }}</dt><dd>{{ money(summary.net) }}</dd></div>
						<div v-if="outstanding" class="is-due"><dt>ค้าง{{ due_word }}</dt><dd>{{ money(outstanding) }}</dd></div>
					</dl>
					<p v-if="stacked && summary.in_words" class="m-words">{{ summary.in_words }}</p>
				</div>
			</div>
			<!-- หน้าดู: ยอดมีแถวของตัวเอง เพราะปุ่มมีได้ 3 ปุ่ม / ฟอร์ม: ยอดอยู่แถวเดียวกับบันทึก -->
			<button v-if="stacked" type="button" class="m-sumbar-line" aria-controls="m-sum-more" :aria-expanded="open" @click="toggle">
				<span>{{ summary.grand_label }} (บาท)</span><b>{{ money(summary.grand) }}</b><Icon :name="open ? 'chevron-down' : 'chevron-up'" :size="18" />
			</button>
			<div class="m-sumbar-row">
				<button v-if="menu.length" ref="more" type="button" class="ss-btn ss-btn--ghost m-sumbar-more" aria-label="คำสั่งอื่น" aria-haspopup="menu" :aria-expanded="menu_open" @click="menu_open = !menu_open"><Icon name="more" :size="18" :stroke="2.6" /></button>
				<button v-if="!stacked" type="button" class="m-sumbar-total" :class="{ 'is-stale': previewing }" aria-controls="m-sum-more" :aria-expanded="open" @click="toggle">
					<small>{{ summary.grand_label }} (บาท)</small>
					<b aria-live="polite">{{ money(summary.grand) }}</b>
				</button>
				<button v-for="(a, i) in actions" :key="a.key" type="button" class="ss-btn ss-btn--lg" :class="[`ss-btn--${a.tone}`, { 'is-main': stacked && i === actions.length - 1 }]" :disabled="busy || a.disabled" @click="a.onClick">
					<span v-if="busy && i === actions.length - 1" class="ss-spinner"></span>
					<template v-else><Icon :name="a.icon" :size="18" /> {{ a.label }}</template>
				</button>
			</div>
		</div>
		<DockMenu :open="menu_open" :anchor="more" :groups="groups" placement="above" @close="menu_open = false" />
	</Teleport>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import DockMenu from "../components/DockMenu.vue";
import Icon from "../components/Icon.vue";
import { money } from "../api.js";

const props = defineProps({
	summary: { type: Object, required: true },
	actions: { type: Array, required: true }, // จาก step_actions ปุ่มหลักอยู่ท้ายสุด
	stacked: Boolean, // ยอดอยู่แถวของตัวเองเหนือปุ่ม
	outstanding: Number,
	due_word: { type: String, default: "จ่าย" },
	menu: { type: Array, default: () => [] },
	previewing: Boolean,
	busy: Boolean,
	discount: Function, // เปิดช่องส่วนลดท้ายบิลในฟอร์ม (ไม่ส่ง = ชนิดนี้ไม่มีส่วนลด)
});
const bar = ref(null);
const more = ref(null);
const open = ref(false);
const menu_open = ref(false);
// ไม่มีรายการหัก ยอดสุทธิ = ยอดรวม ไม่แสดงซ้ำ
const has_net = computed(() => props.summary.net !== undefined && props.summary.net !== props.summary.grand);
const groups = computed(() =>
	[props.menu.filter((m) => !m.danger), props.menu.filter((m) => m.danger)]
		.filter((items) => items.length)
		.map((items) => ({ items: items.map((m) => ({ ...m, onclick: m.onClick })) }))
);

let start = 0;
let swiped = false;
// ปล่อยนิ้วนอกแถบได้ (ปัดขึ้นยาว) จึงฟังที่ document
function press(event) {
	start = event.clientY;
	swiped = false;
	document.addEventListener("pointerup", swipe, { once: true });
}
function swipe(event) {
	const moved = event.clientY - start;
	swiped = Math.abs(moved) > 24;
	if (swiped) open.value = moved < 0;
}
// นิ้วที่ปัดจบบนปุ่ม browser ส่ง click ตามมา ไม่ให้สลับกลับ
function toggle() {
	if (!swiped) open.value = !open.value;
	swiped = false;
}
function run_discount() {
	open.value = false;
	props.discount();
}
const outside = (event) => open.value && !bar.value?.contains(event.target) && (open.value = false);
onMounted(() => document.addEventListener("pointerdown", outside));
onBeforeUnmount(() => {
	document.removeEventListener("pointerdown", outside);
	document.removeEventListener("pointerup", swipe);
});
</script>
