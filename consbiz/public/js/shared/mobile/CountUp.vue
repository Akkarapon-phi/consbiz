<!-- ตัวเลขวิ่งไปหาค่าใหม่ (ลดการเคลื่อนไหว = เปลี่ยนทันที) -->
<template><span>{{ format(shown) }}</span></template>

<script setup>
import { onBeforeUnmount, ref, watch } from "vue";
import { money } from "../api.js";

const props = defineProps({ value: { type: Number, default: 0 }, format: { type: Function, default: (n) => money(n) } });
const MS = 550;
const still = window.matchMedia("(prefers-reduced-motion: reduce)");
const shown = ref(props.value);
let frame = 0;

watch(
	() => props.value,
	(to) => {
		cancelAnimationFrame(frame);
		if (still.matches) return (shown.value = to);
		const from = shown.value;
		const begin = performance.now();
		const step = (now) => {
			const t = Math.min(1, Math.max(0, (now - begin) / MS));
			shown.value = t === 1 ? to : from + (to - from) * (1 - (1 - t) ** 3);
			if (t < 1) frame = requestAnimationFrame(step);
		};
		frame = requestAnimationFrame(step);
	}
);
onBeforeUnmount(() => cancelAnimationFrame(frame));
</script>
