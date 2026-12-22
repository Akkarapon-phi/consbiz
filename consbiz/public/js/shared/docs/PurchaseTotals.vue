<template>
	<section class="ss-doc-totals ss-doc-card ss-purchase-totals">
		<h2 class="ss-doc-card-title"><Icon name="calculator" :size="18" /> สรุป <small v-if="currency">หน่วย: {{ currency_unit(currency) }}</small></h2>
		<div class="ss-totals" :class="{ 'is-stale': previewing }">
			<div class="is-grand">
				<span>{{ summary.grand_label }} <span v-if="previewing" class="ss-spinner ss-spinner--sm"></span></span>
				<b>{{ money(summary.grand) }}</b>
			</div>
			<div v-for="(row, index) in summary.rows" :key="index">
				<span>{{ row.label }}</span>
				<slot v-if="row.tax" name="tax" :row="row"><b>{{ money(row.value) }}</b></slot>
				<b v-else>{{ money(row.value) }}</b>
			</div>
			<div v-for="row in summary.deductions" :key="row.label" class="is-deduct">
				<span>{{ row.label.replace(/\s[\d.]+%$/, "") }}</span><b>{{ money(row.value) }}</b>
			</div>
			<div v-if="summary.in_words" class="ss-totals-words">
				<span>จำนวนเงิน (ตัวอักษร)</span>
				<span>{{ summary.in_words }}</span>
			</div>
			<!-- ไม่มีรายการหัก = เท่ายอดรวม ไม่แสดงซ้ำ -->
			<div v-if="summary.net !== undefined && summary.net !== summary.grand" class="is-net">
				<span>{{ summary.net_label }}</span><b>{{ money(summary.net) }}</b>
			</div>
			<div v-if="outstanding" class="is-due">
				<span>ค้างจ่าย</span><b>{{ money(outstanding) }}</b>
			</div>
		</div>
	</section>
</template>

<script setup>
import Icon from "../components/Icon.vue";
import { currency_unit, money } from "../api.js";

defineProps({
	summary: { type: Object, required: true },
	previewing: Boolean,
	currency: String,
	outstanding: Number,
});
</script>
