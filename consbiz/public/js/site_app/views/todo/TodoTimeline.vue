<!-- Timeline (จอ ≥768): แท่งจากวันเริ่ม (ไม่ระบุ = วันที่สั่ง) ถึงกำหนดเสร็จ 6 สัปดาห์ต่อหน้า จัดกลุ่มตามโครงการ หรือตามคนเมื่อดูโครงการเดียว -->
<template>
	<div class="td-tl">
		<div class="td-cal-top">
			<button type="button" class="ss-icon-btn" aria-label="ก่อนหน้า" title="ก่อนหน้า" @click="start = add_day(start, -14)"><Icon name="chevron-left" :size="17" /></button>
			<b>{{ thai_date(start) }} – {{ thai_date(end, { year: true }) }}</b>
			<button type="button" class="ss-icon-btn" aria-label="ถัดไป" title="ถัดไป" @click="start = add_day(start, 14)"><Icon name="chevron-right" :size="17" /></button>
			<button type="button" class="ss-btn ss-btn--ghost" @click="start = home">วันนี้</button>
		</div>
		<div class="td-tl-box">
			<div class="td-tl-row is-head"><span>งาน</span><div class="td-tl-weeks"><small v-for="w in weeks" :key="w">{{ thai_date(w) }}</small></div></div>
			<template v-for="g in groups" :key="g.label">
				<div class="td-tl-row is-group"><b>{{ g.label }} <small>{{ g.rows.length }}</small></b><div class="td-tl-weeks"><i v-for="w in weeks" :key="w"></i></div></div>
				<div v-for="r in g.rows" :key="r.name" class="td-tl-row">
					<button type="button" class="td-tl-name" :title="r.title" @click="go('todo-item', { name: r.name })">{{ r.title }}</button>
					<div class="td-tl-lane">
						<div class="td-tl-weeks"><i v-for="w in weeks" :key="w"></i></div>
						<div v-if="now_at !== null" class="td-tl-now"><BarFill tag="i" :value="now_at" /></div>
						<BarFill v-if="r.width" tag="i" :value="r.from" />
						<BarFill v-if="r.width" tag="button" type="button" class="td-tl-bar" :class="[`is-${r.tone}`, { 'is-open': !r.due_date }]" :value="r.width" :title="r.tip" :aria-label="r.tip" @click="go('todo-item', { name: r.name })"><BarFill v-if="r.items_total" tag="u" :value="r.progress" /></BarFill>
					</div>
				</div>
			</template>
			<p v-if="!groups.length" class="td-note">ไม่มีงานในช่วงนี้</p>
		</div>
	</div>
</template>

<script setup>
import { computed, ref } from "vue";
import BarFill from "../../../shared/components/BarFill.vue";
import Icon from "../../../shared/components/Icon.vue";
import { go, thai_date } from "../../../shared/api.js";
import { add_day, dow, gap_days, pill, STEPS } from "./todo.js";

const DAYS = 42;
const props = defineProps({ rows: Array, users: Object, today: String, hide_project: Boolean });
// เริ่มวันจันทร์ของสัปดาห์ก่อน ให้เห็นงานที่เพิ่งเลยกำหนด
const home = add_day(props.today, -((dow(props.today) + 6) % 7) - 7);
const start = ref(home);
const end = computed(() => add_day(start.value, DAYS - 1));
const weeks = computed(() => Array.from({ length: DAYS / 7 }, (_, n) => add_day(start.value, n * 7)));
const percent = (days) => (days / DAYS) * 100;
const now_at = computed(() => {
	const n = gap_days(start.value, props.today);
	return n >= 0 && n < DAYS ? percent(n + 0.5) : null;
});
const label_of = (key) => STEPS.find((s) => s.key === key)?.label;
const bars = computed(() =>
	props.rows
		.map((r) => {
			let from = r.start_date || String(r.assigned_on).slice(0, 10);
			// ไม่มีกำหนด: ลากถึงวันนี้ (หรือวันที่เสร็จ) สั่งย้อนหลังกว่ากำหนด: เริ่มที่กำหนด
			const to = r.due_date || (r.done_on ? String(r.done_on).slice(0, 10) : props.today);
			if (from > to) from = r.due_date ? to : from;
			const a = Math.max(gap_days(start.value, from), 0);
			const b = Math.min(gap_days(start.value, to < from ? from : to) + 1, DAYS);
			const tone = r.status === "Done" ? "green" : pill(r, props.today)?.tone === "rose" ? "rose" : r.status === "Open" ? "gray" : "blue";
			const tip = `${r.title} · ${label_of(r.status)} · ${thai_date(from)} – ${r.due_date ? thai_date(to) : "ไม่มีกำหนด"}`;
			return { ...r, order: from, from: percent(a), width: b > a ? percent(b - a) : 0, tone, tip };
		})
		.filter((r) => r.width)
		.sort((a, b) => (a.order < b.order ? -1 : 1))
);
const groups = computed(() => {
	const out = new Map();
	for (const r of bars.value) {
		const label = props.hide_project ? props.users[r.assignees[0]] || "?" : r.project_name;
		if (!out.has(label)) out.set(label, []);
		out.get(label).push(r);
	}
	return [...out].map(([label, rows]) => ({ label, rows }));
});
</script>
