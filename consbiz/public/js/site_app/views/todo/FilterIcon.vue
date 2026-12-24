<!-- ปุ่มตัวกรองของแอปงานบนมือถือแบบใหม่: อยู่ขวาสุดของแถวแรกใต้หัว (ปฏิทิน = ต่อจากปุ่มวันนี้) -->
<template>
	<button type="button" class="ss-icon-btn td-filter" :class="{ 'is-on': count }" :aria-label="`ตัวกรอง${count ? ` (${count})` : ''}`" aria-haspopup="dialog"><Icon name="filter" :size="21" /><i v-if="count">{{ count }}</i></button>
</template>

<script setup>
import Icon from "../../../shared/components/Icon.vue";

defineProps({ count: Number });
</script>
