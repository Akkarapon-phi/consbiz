<!-- เลือกมุมมองของงานทั้งหมด -->
<template>
	<div class="td-modes" role="group" aria-label="มุมมอง">
		<button v-for="m in modes" :key="m.value" type="button" :class="{ 'is-active': m.value === modelValue }" :aria-pressed="m.value === modelValue" @click="$emit('update:modelValue', m.value)"><Icon :name="m.icon" :size="17" />{{ m.label }}</button>
	</div>
</template>

<script setup>
import Icon from "../../../shared/components/Icon.vue";

defineProps({ modelValue: String, modes: Array });
defineEmits(["update:modelValue"]);
</script>
