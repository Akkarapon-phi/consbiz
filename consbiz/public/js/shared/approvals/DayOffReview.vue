<!-- รายละเอียดใบจองกะรายทีมในหน้าอนุมัติ (ReviewBody.vue): จำนวนคนแต่ละวัน → รายชื่อเรียงตามเวลาที่กดขอ (ขอก่อนอยู่บน) แตะอีกวัน = เปลี่ยนให้ → คนที่ยังไม่ลง -->
<template>
	<dl class="do-count" aria-live="polite">
		<div v-for="d in DAYS" :key="d" :class="{ 'is-none': !count_work(now, d) }"><dt>มา{{ DAY_NAME[d] }} {{ thai_date(row.dates[d]) }}</dt><dd>{{ count_work(now, d) }} คน</dd></div>
	</dl>
	<section class="ap-card">
		<h3>เรียงตามเวลาที่ขอ<small>{{ row.people.length }} คน</small></h3>
		<ol class="do-list">
			<li v-for="(p, i) in now" :key="p.name">
				<span class="do-no">{{ i + 1 }}</span>
				<span class="do-who"><b>{{ p.employee_name }}{{ p.mine ? " (ฉัน)" : "" }}</b><small>ขอ {{ asked(p) }}</small><small v-if="note(p, i)" class="do-note">{{ note(p, i) }}</small></span>
				<span class="do-days" role="radiogroup" :aria-label="`วันที่ ${p.employee_name} มาทำงาน`">
					<button v-for="d in DAYS" :key="d" type="button" role="radio" :aria-checked="WORK_ON[p.day_off] === d" :disabled="history || p.mine || !row.open.Saturday || !row.open.Sunday" @click="pick(row.people[i], d)">{{ DAY_NAME[d] }}</button>
				</span>
			</li>
		</ol>
	</section>
	<section v-if="row.none.length" class="ap-card"><h3>ยังไม่ได้ลง<small>{{ row.none.length }} คน</small></h3><p class="do-none">{{ row.none.join(", ") }}</p></section>
</template>

<script setup>
import { computed } from "vue";
import { thai_date } from "../api.js";
import { count_work, DAY_NAME, decided, WORK_ON } from "./dayoff.js";

const props = defineProps({ row: { type: Object, required: true }, picks: { type: Object, default: () => ({}) }, history: Boolean });
const DAYS = ["Saturday", "Sunday"];
const now = computed(() => decided(props.row.people, props.picks));
const asked = (p) => `${thai_date(p.requested_on)} ${String(p.requested_on || "").slice(11, 16)} น.`;
function note(p, i) {
	if (p.day_off !== props.row.people[i].day_off) return `คุณเปลี่ยนให้ เดิมขอมา${DAY_NAME[WORK_ON[props.row.people[i].day_off]]}`;
	if (p.requested_day && p.requested_day !== p.day_off) return `หัวหน้าเปลี่ยนให้ เดิมขอมา${DAY_NAME[WORK_ON[p.requested_day]]}`;
	if (p.approval_status !== "Pending") return "อนุมัติแล้ว";
	return p.mine ? "ต้องให้คนอื่นอนุมัติ" : "";
}
function pick(person, work) {
	const day_off = WORK_ON[work]; // จับคู่สลับกันสองทาง
	const picks = props.picks;
	if (day_off === person.day_off) delete picks[person.name];
	else picks[person.name] = day_off;
}
</script>
