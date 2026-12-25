<!-- ช่องจำนวน: − พิมพ์เลข + ค่าเปลี่ยนทันทีที่พิมพ์ พิมพ์เกิน max ได้ (หน้าที่ใช้เป็นคนบอกว่าเกิน) ปุ่ม + ไม่ให้เกิน v-model = ตัวเลข -->
<template>
	<div class="st-qty">
		<button type="button" :aria-label="`ลด${label}`" :disabled="!(modelValue > 0)" @click="set((Number(modelValue) || 0) - step)"><Icon name="minus" :size="20" /></button>
		<input ref="box" :value="text" inputmode="decimal" autocomplete="off" placeholder="0" :aria-label="label" :aria-invalid="(max !== null && modelValue > max) || undefined" @focus="$event.target.select()" @input="type" @blur="text = show(modelValue)" />
		<button type="button" :aria-label="`เพิ่ม${label}`" :disabled="max !== null && modelValue >= max" @click="set((Number(modelValue) || 0) + step)"><Icon name="plus" :size="20" /></button>
	</div>
</template>

<script setup>
import { onMounted, ref, watch } from "vue";
import Icon from "../../shared/components/Icon.vue";
import { vibrate } from "../../shared/api.js";

const props = defineProps({ modelValue: { type: [Number, String], default: 0 }, max: { type: Number, default: null }, step: { type: Number, default: 1 }, label: { type: String, default: "จำนวน" }, autofocus: Boolean });
const emit = defineEmits(["update:modelValue"]);
const box = ref(null);
const show = (v) => (v > 0 ? String(v) : "");
const text = ref(show(props.modelValue));
watch(() => props.modelValue, (v) => Number(text.value || 0) !== Number(v || 0) && (text.value = show(v)));

function set(value) {
	vibrate(8);
	const top = props.max === null ? value : Math.min(value, Math.max(props.max, 0));
	emit("update:modelValue", Math.round(Math.max(0, top) * 1000) / 1000);
}
function type(event) {
	const clean = event.target.value.replace(/[^0-9.]/g, "").replace(/(\..*)\./g, "$1").replace(/(\.\d{3})\d+/, "$1");
	if (clean !== event.target.value) event.target.value = clean;
	text.value = clean;
	emit("update:modelValue", Number(clean) || 0);
}
onMounted(() => props.autofocus && box.value?.focus({ preventScroll: true }));
</script>
