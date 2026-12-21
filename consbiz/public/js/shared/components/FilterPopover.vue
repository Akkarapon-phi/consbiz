<!-- กล่องตัวกรองละเอียดใต้ปุ่มตัวกรอง (จอ ≥768) มือถือใส่ FilterRows ใน sheet ของหน้าเอง
     anchor = element ของปุ่ม; ปิดด้วย Esc หรือกดนอกกล่อง = ทิ้งที่แก้ค้าง -->
<template>
	<Teleport to="#ss-layer">
		<div v-if="anchor" ref="box" class="ss-fpop" role="dialog" aria-label="ตัวกรองละเอียด" :style="style">
			<slot />
			<div class="ss-fpop-foot">
				<button type="button" class="ss-btn ss-btn--ghost" @click="$emit('clear')">ล้างตัวกรอง</button>
				<button type="button" class="ss-btn ss-btn--primary" @click="$emit('apply')">ใช้ตัวกรอง</button>
			</div>
		</div>
	</Teleport>
</template>

<script setup>
import { nextTick, onBeforeUnmount, ref, watch } from "vue";

const props = defineProps({ anchor: Object });
const emit = defineEmits(["close", "apply", "clear"]);

const box = ref(null);
const style = ref({});

function place() {
	const r = props.anchor?.getBoundingClientRect();
	if (!r) return;
	style.value = {
		top: `${r.bottom + 6}px`,
		right: `${Math.max(8, window.innerWidth - r.right)}px`,
		maxHeight: `${window.innerHeight - r.bottom - 16}px`,
	};
}
// เมนูของช่องในกล่อง (ปฏิทิน ตัวเลือก รายการค้นหา) อยู่นอกกล่องใน DOM ไม่นับเป็นกดข้างนอก
const INSIDE = ".ss-fpop, .ss-select-menu, .ss-combo-list, .ss-cal-pop, [role='listbox'], [role='grid']";
function outside(event) {
	if (!event.target.closest?.(INSIDE) && !props.anchor?.contains(event.target)) emit("close");
}
function key(event) {
	if (event.key === "Escape" && !event.defaultPrevented) emit("close");
}
function listen(on) {
	const method = on ? "addEventListener" : "removeEventListener";
	window[method]("pointerdown", outside, true);
	window[method]("keydown", key);
	window[method]("resize", place);
}
watch(
	() => props.anchor,
	async (anchor) => {
		listen(false);
		if (!anchor) return;
		place();
		await nextTick();
		listen(true);
	}
);
onBeforeUnmount(() => listen(false));
</script>
