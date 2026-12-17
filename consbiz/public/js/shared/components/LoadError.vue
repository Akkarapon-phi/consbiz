<!-- โหลดข้อมูลไม่สำเร็จ: แยกจาก "ไม่มีรายการ" ไม่ให้ผู้ใช้เข้าใจว่าไม่มีข้อมูลจริง + ปุ่มลองใหม่ (emit retry) -->
<template>
	<Empty icon="cloud" :title="title" :text="text">
		<button type="button" class="ss-btn ss-btn--soft" @click="$emit('retry')">
			<Icon name="refresh" :size="16" />
			<span>ลองใหม่</span>
		</button>
	</Empty>
</template>

<script setup>
import Empty from "./Empty.vue";
import Icon from "./Icon.vue";

defineProps({
	title: { type: String, default: "โหลดข้อมูลไม่สำเร็จ" },
	text: { type: String, default: "ตรวจการเชื่อมต่อแล้วกดลองใหม่" },
});
defineEmits(["retry"]);
</script>
