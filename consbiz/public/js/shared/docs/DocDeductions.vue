<template>
	<div v-for="d in deductions" :key="d.subject" class="ss-deduct">
		<label class="ss-checkline">
			<input v-model="form[d.subject]" type="checkbox" :true-value="1" :false-value="0" />
			<span>{{ d.label }}</span>
		</label>
		<template v-if="form[d.subject]">
			<label class="ss-deduct-pct">
				<input
					v-model.number="form[d.percent]"
					class="ss-cell ss-cell--num"
					type="number"
					inputmode="decimal"
					min="0"
					step="any"
					:aria-label="`${d.label} (%)`"
				/>
				<span>%</span>
			</label>
			<template v-if="form.fields.includes(d.edit)">
				<label class="ss-checkline ss-deduct-edit">
					<input v-model="form[d.edit]" type="checkbox" :true-value="1" :false-value="0" />
					<span>กรอกยอดเอง</span>
				</label>
				<MoneyInput
					v-if="form[d.edit]"
					v-model="form[d.amount]"
					class="ss-cell ss-cell--num ss-deduct-amount"
					:aria-label="`ยอด${d.label}`"
				/>
			</template>
		</template>
	</div>
</template>

<script setup>
import MoneyInput from "../components/MoneyInput.vue";

defineProps({ form: { type: Object, required: true }, deductions: { type: Array, required: true } });
</script>
