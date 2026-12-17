<template>
	<!-- table = แถวโครงร่างแบบตาราง (หน้ารายการจอกว้าง) -->
	<div v-if="table" class="ss-sk-table" aria-busy="true" aria-label="กำลังโหลด">
		<div v-for="i in rows" :key="i" class="ss-sk-row" :style="{ '--i': i }">
			<div class="ss-sk ss-sk-check"></div>
			<div class="ss-sk ss-sk-line" style="width: 14%"></div>
			<div class="ss-sk ss-sk-line" style="width: 22%"></div>
			<div class="ss-sk ss-sk-line" style="width: 10%; margin-left: auto"></div>
			<div class="ss-sk ss-sk-line" style="width: 12%"></div>
		</div>
	</div>
	<div v-else class="ss-list">
		<div v-for="i in rows" :key="i" class="ss-card ss-skeleton" :style="{ '--i': i }">
			<div class="ss-sk ss-sk-avatar"></div>
			<div class="ss-sk-lines">
				<div class="ss-sk ss-sk-line" style="width: 62%"></div>
				<div class="ss-sk ss-sk-line" style="width: 88%"></div>
				<div class="ss-sk ss-sk-line" style="width: 40%"></div>
			</div>
		</div>
	</div>
</template>

<script setup>
defineProps({ rows: { type: Number, default: 4 }, table: Boolean });
</script>
