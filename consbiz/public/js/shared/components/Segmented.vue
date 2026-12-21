<!-- มือถือ (<768): เกิน 4 ตัวเลือก = เลื่อนแนวนอนได้ (ไม่ตัดคำ) ตัวที่เลือกไฮไลต์ที่ปุ่มเอง -->
<template>
	<div
		ref="root"
		class="ss-segmented"
		:class="{ 'ss-segmented--scroll': options.length > 4 }"
		:style="{ '--count': options.length, '--index': index }"
	>
		<span class="ss-segmented-thumb"></span>
		<button
			v-for="option in options"
			:key="option.value"
			type="button"
			:class="{ 'is-active': option.value === modelValue }"
			@click="$emit('update:modelValue', option.value)"
		>
			{{ option.label }}
			<span v-if="option.count" class="ss-count">{{ option.count }}</span>
		</button>
	</div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref, watch } from "vue";

const props = defineProps({
	modelValue: String,
	options: { type: Array, required: true },
});
defineEmits(["update:modelValue"]);
const root = ref(null);
const index = computed(() =>
	Math.max(
		0,
		props.options.findIndex((o) => o.value === props.modelValue)
	)
);
// โหมดเลื่อน: พาปุ่มที่เลือกเข้ามาในกรอบ (เลื่อนเฉพาะกล่องนี้ ไม่เลื่อนหน้า)
function reveal() {
	const el = root.value;
	const btn = el?.querySelector("button.is-active");
	if (!btn || el.scrollWidth <= el.clientWidth) return;
	el.scrollLeft = btn.offsetLeft - (el.clientWidth - btn.offsetWidth) / 2;
}
onMounted(reveal);
watch(index, () => nextTick(reveal));
</script>
