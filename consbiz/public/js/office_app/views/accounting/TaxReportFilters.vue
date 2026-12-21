<template>
	<div class="report-filters">
		<MonthNav :model-value="month" @update:model-value="$emit('update:month', $event)" />
		<SelectBox
			v-if="addresses.length > 1"
			:model-value="address"
			@update:model-value="$emit('update:address', $event)"
			:options="addresses"
			label="ที่อยู่บริษัท (สาขา)"
			variant="tool"
		/>
	</div>
</template>

<script setup>
import MonthNav from "../../../shared/components/MonthNav.vue";
import SelectBox from "../../../shared/components/SelectBox.vue";

defineProps({
	month: String,
	address: String,
	addresses: Array,
});
defineEmits(["update:month", "update:address"]);
</script>

<style scoped>
.report-filters {
	display: flex;
	align-items: center;
	gap: 4px;
}
.report-filters {
	flex-wrap: wrap;
}
.report-filters :deep(.ss-select) {
	max-width: 100%;
}
</style>
