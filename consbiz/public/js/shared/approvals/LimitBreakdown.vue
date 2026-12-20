<!-- วงเงินเบิกล่วงหน้าคนงาน (consbiz.labour.advance_limit) ใช้ในฟอร์มขอเบิก รายละเอียด และกล่องอนุมัติ
     limit = ผลของ advance_limit, amount = ยอดของใบนี้ (แสดงคงเหลือหลังใบนี้ / เกินเท่าไร)
     วงเงินเป็นเกณฑ์เตือน (2026-12-19): เกินหรือวงเงิน 0 ส่งได้ mode = request (ฟอร์มขอ) / review (ผู้อนุมัติ) / view (ดูอย่างเดียว) เปลี่ยนแค่ข้อความเตือน -->
<template>
	<div class="lm">
		<div class="lm-head">
			<b>งวด {{ period }}</b>
			<small v-if="limit.is_open">ลงเวลา {{ fmt(limit.hours) }} ชม. · {{ money(limit.daily_rate) }} บาท/วัน</small>
			<small v-else>งวดนี้อนุมัติแล้ว (ปิด) ยังเบิกจากงวดนี้ไม่ได้</small>
		</div>
		<dl>
			<dt>ค่าแรงสะสม</dt>
			<dd>{{ money(limit.earned) }}</dd>
			<dt>ประกันสังคมและหักอื่น</dt>
			<dd :class="{ 'is-zero': !deductions }">{{ deductions ? `-${money(deductions)}` : "–" }}</dd>
			<dt>ค้างหักคืน</dt>
			<dd :class="{ 'is-zero': !limit.outstanding }">{{ limit.outstanding ? `-${money(limit.outstanding)}` : "–" }}</dd>
			<dt>กันไว้ (รออนุมัติ / รอจ่าย)</dt>
			<dd :class="{ 'is-zero': !limit.reserved }">{{ limit.reserved ? `-${money(limit.reserved)}` : "–" }}</dd>
		</dl>
		<div class="lm-total">
			<span>เบิกได้{{ amount != null ? "" : "ตอนนี้" }}</span>
			<b>{{ money(limit.limit) }} <small>บาท</small></b>
		</div>
		<p v-if="amount && over > 0" class="lm-msg is-warn">
			<b>เกินวงเงิน {{ money(over) }} บาท</b>
			<template v-if="mode === 'request'"> · ส่งให้พิจารณาได้ ระบุเหตุผลให้ชัด ผู้อนุมัติต้องให้เหตุผลถ้าอนุมัติเกินวงเงิน</template>
			<template v-else-if="mode === 'review'"> · อนุมัติได้ แต่ต้องระบุเหตุผลที่อนุมัติเกินวงเงิน</template>
		</p>
		<p v-else-if="!amount && !limit.limit && mode === 'request'" class="lm-msg is-warn">
			ยังไม่มีวงเงิน{{ limit.is_open && !limit.hours ? " (ยังไม่ได้ลงเวลารอบนี้)" : "" }} · ขอเบิกส่งให้พิจารณาได้
		</p>
		<p v-else-if="amount" class="lm-msg is-ok">อยู่ในวงเงิน · หลังใบนี้เหลือ {{ money(limit.limit - amount) }} บาท</p>
	</div>
</template>

<script setup>
import { computed } from "vue";
import { money, thai_date } from "../api.js";

const props = defineProps({
	limit: { type: Object, required: true },
	amount: Number,
	mode: { type: String, default: "request" },
});
const deductions = computed(() => (props.limit.sso || 0) + (props.limit.other_deduction || 0));
const over = computed(() => Number(props.amount || 0) - Number(props.limit.limit || 0));
const period = computed(() => `${thai_date(props.limit.from_date)}–${thai_date(props.limit.to_date, { year: true })}`);
const fmt = (v) => (Number.isInteger(Number(v)) ? String(Number(v)) : Number(v).toFixed(1));
</script>

<style scoped>
.lm {
	display: flex;
	flex-direction: column;
	gap: 8px;
	padding: 12px;
	border-radius: var(--ss-radius-sm);
	background: var(--ss-surface-2);
}
.lm-head {
	display: flex;
	flex-direction: column;
}
.lm-head small,
.lm dt {
	color: var(--ss-muted);
	font-size: var(--ss-fs-sm);
}
.lm dl {
	display: grid;
	grid-template-columns: 1fr auto;
	gap: 4px 12px;
	margin: 0;
}
.lm dd {
	margin: 0;
	text-align: right;
	font-variant-numeric: tabular-nums;
}
.lm dd.is-zero {
	color: var(--ss-muted);
}
.lm-total {
	display: flex;
	justify-content: space-between;
	align-items: baseline;
	padding: 8px 10px;
	border-radius: var(--ss-radius-sm);
	background: var(--ss-accent-soft);
	color: var(--ss-accent-ink);
	font-weight: 600;
}
.lm-total b {
	font-size: var(--ss-fs-lg, 17px);
	font-variant-numeric: tabular-nums;
}
.lm-msg {
	margin: 0;
	font-size: var(--ss-fs-sm);
}
.lm-msg.is-warn {
	padding: 8px 10px;
	border-radius: var(--ss-radius-sm);
	background: var(--ss-warning-soft);
	color: var(--ss-warning);
}
.lm-msg.is-ok {
	color: var(--ss-success);
}
</style>
