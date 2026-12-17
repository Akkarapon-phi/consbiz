<script setup>
// การ์ดตัวเลข (KPI) แบบเดียวกับ Dashboard โครงการ (PmHome): ป้าย + ไอคอนวงกลมสีตามสถานะ,
// ตัวเลขใหญ่ + หน่วย, บรรทัดหมายเหตุ; มี view/onclick เป็นปุ่ม ไม่มีเป็นการ์ดเฉยๆ (DESIGN.md "การ์ดตัวเลข")
import Icon from "./Icon.vue";

defineProps({
	label: { type: String, required: true },
	value: { type: [String, Number], default: 0 },
	unit: String,
	note: String,
	icon: { type: String, default: "list" },
	tone: { type: String, default: "blue" }, // teal / blue / amber / green / rose / orange
	meter: Number,
	meter_tone: { type: String, default: "rose" }, // 0-100 แถบสัดส่วน (เช่น เกินกำหนดกี่ %)
	zero: Boolean, // ค่าเป็นศูนย์: ตัวเลขสีจาง
	alert: Boolean, // ตัวเลขสีแดง
	clickable: Boolean,
});
defineEmits(["click"]);
</script>

<template>
	<component
		:is="clickable ? 'button' : 'article'"
		:type="clickable ? 'button' : undefined"
		class="ss-kcard"
		@click="clickable && $emit('click')"
	>
		<span class="ss-kcard-head">
			<span class="ss-kcard-label">{{ label }}</span>
			<span class="ss-kcard-icon" :class="`tone-${tone}`"><Icon :name="icon" :size="16" /></span>
		</span>
		<span class="ss-kcard-number" :class="{ 'is-zero': zero, 'is-alert': alert }">
			{{ value }}<small v-if="unit"> {{ unit }}</small>
		</span>
		<span v-if="meter != null" class="ss-meter" :class="`tone-${meter_tone}`" role="img" :aria-label="note">
			<i :style="{ width: `${meter}%` }"></i>
		</span>
		<span v-if="note" class="ss-kcard-note">{{ note }}</span>
		<slot />
	</component>
</template>
