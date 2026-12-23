<!-- แถบล่างของฟอร์มเอกสารบนมือถือแบบใหม่ (ตกลง 2026-12-23): ยอดรวมติดจอ + ปุ่มบันทึก
     แตะยอด/ขีดด้านบน หรือปัดขึ้น = กางสรุปยอด (แถวเดียวกับการ์ดสรุปท้ายฟอร์ม) ปัดลง/แตะนอกแถบ/Esc = หุบ -->
<template>
	<div class="m-barspace" aria-hidden="true"></div>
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
							<div v-if="summary.net !== undefined" class="is-grand"><dt>{{ summary.net_label }}</dt><dd>{{ money(summary.net) }}</dd></div>
						</template>
					</dl>
				</div>
			</div>
			<div class="m-sumbar-row">
				<button v-if="menu.length" ref="more" type="button" class="ss-btn ss-btn--ghost m-sumbar-more" aria-label="คำสั่งอื่น" aria-haspopup="menu" :aria-expanded="menu_open" @click="menu_open = !menu_open"><Icon name="more" :size="18" :stroke="2.6" /></button>
				<button type="button" class="m-sumbar-total" :class="{ 'is-stale': previewing }" aria-controls="m-sum-more" :aria-expanded="open" @click="toggle">
					<small>{{ summary.grand_label }} (บาท)</small>
					<b aria-live="polite">{{ money(summary.grand) }}</b>
				</button>
				<button type="button" class="ss-btn ss-btn--primary ss-btn--lg" :disabled="busy || action.disabled" @click="action.onClick">
					<span v-if="busy" class="ss-spinner"></span>
					<template v-else><Icon :name="action.icon" :size="18" /> {{ action.label }}</template>
				</button>
			</div>
		</div>
		<DockMenu :open="menu_open" :anchor="more" :groups="[{ items: menu.map((m) => ({ ...m, onclick: m.onClick })) }]" placement="above" @close="menu_open = false" />
	</Teleport>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref } from "vue";
import DockMenu from "../components/DockMenu.vue";
import Icon from "../components/Icon.vue";
import { money } from "../api.js";

const props = defineProps({
	summary: { type: Object, required: true },
	action: { type: Object, required: true }, // ปุ่มหลักจาก step_actions
	menu: { type: Array, default: () => [] },
	previewing: Boolean,
	busy: Boolean,
	discount: Function, // เปิดช่องส่วนลดท้ายบิลในฟอร์ม (ไม่ส่ง = ชนิดนี้ไม่มีส่วนลด)
});
const bar = ref(null);
const more = ref(null);
const open = ref(false);
const menu_open = ref(false);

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
