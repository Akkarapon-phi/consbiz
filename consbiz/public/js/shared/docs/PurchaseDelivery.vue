<template>
	<div class="ss-purchase-delivery">
		<strong>{{ delivery.warehouse_name || delivery.warehouse || "—" }}</strong>
		<div v-if="delivery.place?.length">{{ delivery.place.join(" ") }}</div>
		<div v-if="delivery.phone">โทร {{ delivery.phone }}</div>
	</div>
</template>

<script setup>
defineProps({ delivery: { type: Object, default: () => ({}) } });
</script>
