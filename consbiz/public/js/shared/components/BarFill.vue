<!-- เนื้อของแถบความคืบหน้า: กว้างตาม % (0–100) รางกับสีเป็นของ CSS ที่ครอบอยู่
     ใช้ตัวนี้แทนการเขียน :style="{ width }" ในหน้า (scripts/ui_audit นับ inline style) -->
<template>
	<component :is="tag" :style="{ width: `${Math.min(Math.max(Number(value) || 0, 0), 100)}%` }"><slot /></component>
</template>

<script setup>
defineProps({ value: [Number, String], tag: { type: String, default: "u" } });
</script>
