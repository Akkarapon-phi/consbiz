<!-- รายละเอียดสลิป 1 งวด (รายรับ รายการหัก รับสุทธิ) + พิมพ์ ใช้ทั้ง Pay.vue และ mobile/StaffPay.vue -->
<template>
	<Sheet :open="!!slip" :title="slip ? period(slip) : ''" :subtitle="slip?.name" @close="$emit('close')">
		<Skeleton v-if="slip && !slip.earnings" :rows="2" />
		<template v-else-if="slip">
			<h2 class="ss-section-title">รายรับ</h2>
			<div class="ss-facts">
				<div v-for="r in slip.earnings" :key="r.component" class="ss-fact">
					<span>{{ r.component }}</span><b>{{ money(r.amount) }}</b>
				</div>
				<div class="ss-fact"><span>รวมรายรับ</span><b>{{ money(slip.gross_pay) }}</b></div>
			</div>
			<template v-if="slip.deductions.length">
				<h2 class="ss-section-title">รายการหัก</h2>
				<div class="ss-facts">
					<div v-for="r in slip.deductions" :key="r.component" class="ss-fact">
						<span>{{ r.component }}</span><b>{{ money(r.amount) }}</b>
					</div>
					<div class="ss-fact"><span>รวมรายการหัก</span><b>{{ money(slip.total_deduction) }}</b></div>
				</div>
			</template>
			<div class="ss-facts">
				<div class="ss-fact">
					<span>รับสุทธิ</span><b class="ss-slip-net">{{ money(slip.rounded_total || slip.net_pay) }} บาท</b>
				</div>
				<div class="ss-fact">
					<span>วันทำงาน</span><b>{{ num(slip.payment_days) }} / {{ num(slip.total_working_days) }} วัน</b>
				</div>
			</div>
		</template>
		<template v-if="slip?.html_url || slip?.pdf_url" #footer>
			<button type="button" class="ss-btn ss-btn--primary ss-btn--block ss-btn--lg" @click="printer?.print()">
				<Icon name="printer" :size="18" />
				<span>พิมพ์สลิป</span>
			</button>
		</template>
	</Sheet>

	<DocPrint
		v-if="slip?.html_url || slip?.pdf_url"
		ref="printer"
		doctype="Salary Slip"
		:name="slip.name"
		title="สลิปเงินเดือน"
		:html_url="slip.html_url"
		:pdf_url="slip.pdf_url"
	/>
</template>

<script setup>
import { ref } from "vue";
import Icon from "../../shared/components/Icon.vue";
import Sheet from "../../shared/components/Sheet.vue";
import Skeleton from "../../shared/components/Skeleton.vue";
import DocPrint from "../../shared/docs/DocPrint.vue";
import { money, num } from "../../shared/api.js";

defineProps({ slip: { type: Object, default: null }, period: { type: Function, required: true } });
defineEmits(["close"]);
const printer = ref(null);
</script>
