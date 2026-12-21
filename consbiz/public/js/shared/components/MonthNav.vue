<template>
	<span class="ss-month-nav">
		<button type="button" class="ss-icon-btn" aria-label="เดือนก่อน" title="เดือนก่อน" @click="shift(-1)">
			<Icon name="chevron-left" :size="17" />
		</button>
		<DateInput
			:model-value="modelValue"
			@update:model-value="(v) => $emit('update:modelValue', v ? String(v).slice(0, 7) : '')"
			picker="month"
			variant="tool"
			label="เลือกเดือน"
			:max="max || undefined"
			:placeholder="all_label"
			:clearable="clearable"
		/>
		<button
			type="button"
			class="ss-icon-btn"
			aria-label="เดือนถัดไป"
			title="เดือนถัดไป"
			:disabled="!!max && !!modelValue && modelValue >= max"
			@click="shift(1)"
		>
			<Icon name="chevron-right" :size="17" />
		</button>
	</span>
</template>

<script setup>
// เลือกเดือน "YYYY-MM" (ปุ่มเดือนก่อน/ถัดไป + ปฏิทินเดือน) แบบเดียวกับหน้ารายงานภาษี
// clearable = มี "ล้าง" ในปฏิทิน (ค่า "" = ทุกเดือน) ปุ่มก่อน/ถัดไปตอนไม่ได้เลือก = เริ่มจากเดือนนี้
// หน้ารายการล้างผ่านปุ่มตัวกรองของ ListHead (ไม่มีปุ่มกากบาท)
import Icon from "./Icon.vue";
import DateInput from "./DateInput.vue";

const props = defineProps({
	modelValue: { type: String, default: "" },
	clearable: Boolean,
	max: { type: String, default: "" }, // "YYYY-MM" เดือนสุดท้ายที่เลือกได้ (ปุ่มถัดไปปิดเมื่อถึง)
	all_label: { type: String, default: "ทุกเดือน" },
});
const emit = defineEmits(["update:modelValue"]);

function shift(step) {
	const now = new Date();
	const [y, m] = props.modelValue
		? props.modelValue.split("-").map(Number)
		: [now.getFullYear(), now.getMonth() + 1 - step];
	const d = new Date(y, m - 1 + step, 1);
	const next = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
	if (props.max && next > props.max) return;
	emit("update:modelValue", next);
}
</script>
