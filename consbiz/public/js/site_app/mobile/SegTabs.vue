<!-- แท็บ 2-3 ช่องเต็มความกว้าง options = [{ value, label, count? }] -->
<template>
	<div class="sf-seg" role="tablist">
		<button v-for="o in options" :key="o.value" type="button" role="tab" :aria-selected="o.value === modelValue" @click="$emit('update:modelValue', o.value)">{{ o.label }}{{ o.count ? ` ${o.count}` : "" }}</button>
	</div>
</template>

<script setup>
defineProps({ modelValue: { type: String, default: "" }, options: { type: Array, required: true } });
defineEmits(["update:modelValue"]);
</script>
