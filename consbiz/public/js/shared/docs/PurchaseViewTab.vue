<template>
	<div class="ss-doc-sheet ss-purchase-paper ss-purchase-tab" role="tabpanel" :aria-label="tab.label">
		<section v-for="group in tab.groups" :key="group.label" class="ss-doc-card">
			<h2 class="ss-doc-card-title">{{ group.label }}</h2>
			<dl v-if="group.fields.length" class="ss-doc-fields">
				<div v-for="field in group.fields" :key="field.label" :class="{ 'is-wide': field.html && group.full_width }">
					<dt>{{ field.label }}</dt>
					<dd><RichText v-if="field.html" :html="field.value" /><template v-else>{{ field.value }}</template></dd>
				</div>
			</dl>
				<div v-if="group.schedule?.length" class="ss-doc-table-wrap ss-purchase-schedule">
					<table class="ss-table ss-table--doc" aria-label="กำหนดชำระเงิน">
						<thead>
							<tr>
								<th scope="col">งวดชำระ</th>
								<th scope="col">วันครบกำหนด</th>
								<th scope="col" class="is-num">สัดส่วน</th>
								<th scope="col" class="is-num">ยอดชำระ ({{ currency_unit(currency) }})</th>
							</tr>
						</thead>
						<tbody>
							<tr v-for="(row, index) in group.schedule" :key="index">
								<td>
									<b>{{ row.payment_term || `งวดที่ ${index + 1}` }}</b>
									<RichText v-if="row.description" :html="row.description" />
								</td>
								<td>{{ thai_date(row.due_date, { year: 'full' }) }}</td>
								<td class="is-num">{{ num(row.invoice_portion) }}%</td>
								<td class="is-num">{{ money(row.payment_amount) }}</td>
							</tr>
						</tbody>
					</table>
				</div>
		</section>
	</div>
</template>

<script setup>
import RichText from "../components/RichText.vue";
import { currency_unit, money, num, thai_date } from "../api.js";

defineProps({ tab: { type: Object, required: true }, currency: String });
</script>

<style scoped>
.ss-purchase-tab :deep(.ss-rich) {
	max-inline-size: 70ch;
	font-weight: 400;
}
.ss-purchase-tab .ss-doc-fields {
	gap: 8px 12px;
	grid-template-columns: repeat(auto-fit, minmax(min(100%, 220px), 1fr));
}
.ss-purchase-schedule {
	margin-top: 8px;
}
.ss-purchase-schedule table {
	min-width: 420px;
}
.ss-purchase-schedule th {
	background: var(--ss-surface-2);
}
</style>
