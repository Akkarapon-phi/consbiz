<!-- ปุ่มตัวกรองของรายการ (ตกลง 2026-12-18) ใช้ที่เดียวทุกหน้า: ไอคอนกรวย + "ตัวกรอง" (+ จำนวน)
     มีตัวกรองอยู่และหน้าส่ง @clear มา = ปุ่ม × ติดท้าย ล้างตัวกรองทั้งหมดในคลิกเดียว -->
<template>
	<span class="ss-filter-btn" :class="{ 'is-active': count }">
		<button type="button" class="ss-filter-btn-main" @click="$emit('open', $event)">
			<Icon name="filter" :size="15" />
			<span>ตัวกรอง</span>
			<span v-if="count" class="ss-tab-count">{{ count }}</span>
		</button>
		<button
			v-if="count && clearable && onClear"
			type="button"
			class="ss-filter-btn-clear"
			aria-label="ล้างตัวกรอง"
			title="ล้างตัวกรอง"
			@click="onClear"
		>
			<Icon name="x" :size="14" :stroke="2.4" />
		</button>
	</span>
</template>

<script setup>
import Icon from "./Icon.vue";

defineProps({
	count: Number,
	// มีตัวกรองที่นับรวมแต่ล้างที่ปุ่มนี้ไม่ได้ (เช่น โครงการ ล้างที่ ProjectFilter) ส่ง false เมื่อเหลือแต่ตัวนั้น
	clearable: { type: Boolean, default: true },
	onClear: Function,
});
defineEmits(["open"]);
</script>
