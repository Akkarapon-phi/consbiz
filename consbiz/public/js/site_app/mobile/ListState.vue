<!-- สถานะของรายการ: กำลังโหลด / โหลดไม่สำเร็จ / ว่าง ถ้ามีข้อมูลแล้วแสดง slot -->
<template>
	<Skeleton v-if="loading && !ready" :rows="5" />
	<div v-else-if="failed && !ready" class="m-alert is-rose sf-flat" role="alert"><Icon name="alert" :size="20" /><span>โหลดข้อมูลไม่สำเร็จ</span><button type="button" @click="$emit('retry')">ลองใหม่</button></div>
	<div v-else-if="empty" class="m-empty"><i><Icon :name="icon" :size="26" /></i><b>{{ title }}</b><span v-if="note" class="st-mute">{{ note }}</span></div>
	<slot v-else />
</template>

<script setup>
import Icon from "../../shared/components/Icon.vue";
import Skeleton from "../../shared/components/Skeleton.vue";

defineProps({ loading: Boolean, ready: Boolean, failed: Boolean, empty: Boolean, icon: { type: String, default: "check" }, title: { type: String, default: "ไม่มีรายการ" }, note: { type: String, default: "" } });
defineEmits(["retry"]);
</script>
