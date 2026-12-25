<!-- ช่องค้นหาในหน้า v-model = คำค้น -->
<template>
	<label class="m-find st-find">
		<Icon name="search" :size="18" />
		<input type="search" :value="modelValue" :placeholder="label" :aria-label="label" enterkeyhint="search" autocomplete="off" @input="$emit('update:modelValue', $event.target.value)" />
		<button v-if="modelValue" type="button" aria-label="ล้างคำค้น" @click="$emit('update:modelValue', '')"><Icon name="x" :size="17" /></button>
	</label>
</template>

<script setup>
import Icon from "../../shared/components/Icon.vue";

defineProps({ modelValue: { type: String, default: "" }, label: { type: String, default: "ค้นหา" } });
defineEmits(["update:modelValue"]);
</script>
