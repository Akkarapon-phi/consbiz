<!-- แถบล่างของฟอร์มหน้าเดียวจบ (แอพพนักงาน สโตร์ ควบคุมงาน): ผลที่คำนวณได้ (จำนวนวัน / ยอดเงิน) + ปุ่มส่ง -->
<template>
	<Teleport to="#ss-layer">
		<div class="ss-bottom-bar ss-form-bar ap-bar">
			<div class="sf-sum" role="status"><b>{{ title }}</b><small>{{ note }}</small></div>
			<button type="button" class="ss-btn ss-btn--primary ss-btn--lg ss-grow" :disabled="disabled || busy" @click="$emit('send')"><span v-if="busy" class="ss-spinner"></span><span>{{ label }}</span></button>
		</div>
	</Teleport>
</template>

<script setup>
defineProps({ title: { type: String, default: "" }, note: { type: String, default: "" }, label: { type: String, required: true }, disabled: Boolean, busy: Boolean });
defineEmits(["send"]);
</script>
