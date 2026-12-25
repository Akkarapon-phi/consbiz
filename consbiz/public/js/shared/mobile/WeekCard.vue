<!-- การ์ด 7 วันข้างหน้าของ Dashboard จัดซื้อ/ขาย: แตะวันดูเอกสารที่ครบกำหนดวันนั้น (rows = { name, party, amount, due, project, project_name }) -->
<template>
	<section class="m-card">
		<h2>{{ title }} <small v-if="rows.length">{{ rows.length }} ใบ · {{ money(total, { short: true }) }} บาท</small></h2>
		<div class="m-days">
			<button v-for="d in days" :key="d.date" type="button" :disabled="!d.rows.length" :class="{ 'is-active': d.date === picked?.date }" :aria-pressed="d.date === picked?.date" :aria-label="`${thai_date(d.date)} ${d.rows.length} ใบ`" @click="day = d.date">
				{{ d.label }}<b>{{ d.day }}</b><i></i>
			</button>
		</div>
		<div v-if="picked" class="m-steps">
			<button v-for="r in picked.rows.slice(0, 4)" :key="r.name" type="button" @click="go_doc(kind, 'doc', { name: r.name })">
				<span class="m-line"><b>{{ r.party }}</b><b>{{ money(r.amount) }}</b></span>
				<span class="m-line is-sub"><span>{{ [r.name, r.project_name || r.project].filter(Boolean).join(" · ") }}</span></span>
			</button>
			<button v-if="picked.rows.length > 4" type="button" class="is-more" @click="$emit('all')">ดูทั้งหมด {{ picked.rows.length }} ใบ</button>
		</div>
		<p v-else class="m-none">{{ empty }}</p>
	</section>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import { go_doc } from "../docs/kinds.js";
import { money, thai_date } from "../api.js";

const props = defineProps({ title: String, kind: String, today: String, rows: Array, empty: String });
defineEmits(["all"]);
const WEEK = ["อา", "จ", "อ", "พ", "พฤ", "ศ", "ส"];
const day = ref(null);
watch(() => props.rows, () => (day.value = null));

// วันที่แบบไม่ผ่านเขตเวลา (YYYY-MM-DD)
const add_day = (date, n) => {
	const [y, m, d] = date.split("-").map(Number);
	return new Date(Date.UTC(y, m - 1, d + n)).toISOString().slice(0, 10);
};
const days = computed(() =>
	Array.from({ length: 7 }, (_, n) => {
		const date = add_day(props.today, n);
		return {
			date,
			day: Number(date.slice(8)),
			label: n ? WEEK[new Date(`${date}T00:00Z`).getUTCDay()] : "วันนี้",
			rows: props.rows.filter((r) => String(r.due).slice(0, 10) === date),
		};
	})
);
const picked = computed(() => {
	const busy = days.value.filter((d) => d.rows.length);
	return busy.find((d) => d.date === day.value) || busy[0];
});
const total = computed(() => props.rows.reduce((sum, r) => sum + Number(r.amount || 0), 0));
</script>
