<!-- ปฏิทินเดือน: งานตามกำหนดเสร็จ + เรื่องอื่นที่เปิดเอง (วันหยุด วันลา ของเข้า ครบกำหนดจ่าย, project_todo.get_calendar)
     จอกว้างแสดงชื่อในช่องวัน จอแคบแสดงจุด แตะวัน = รายการของวันนั้นด้านล่าง -->
<template>
	<div class="td-cal-page">
		<div class="td-cal-top">
			<MonthNav v-model="month" />
			<button type="button" class="ss-btn ss-btn--ghost" @click="go_today">วันนี้</button>
			<div class="td-people" role="group" aria-label="แสดงเรื่องอื่น">
				<button v-for="(k, key) in KINDS" :key="key" type="button" :class="{ 'is-active': on.includes(key) }" :aria-pressed="on.includes(key)" @click="toggle(key)"><i class="td-mark" :class="`is-${k.tone}`"></i>{{ k.label }}</button>
			</div>
		</div>
		<div class="td-cal">
			<span v-for="d in DOW" :key="d" class="td-cal-dow">{{ d }}</span>
			<button v-for="c in cells" :key="c.date" type="button" :class="{ 'is-out': !c.date.startsWith(month), 'is-today': c.date === today, 'is-active': c.date === day, 'is-holiday': c.holiday }" :aria-pressed="c.date === day" :aria-label="`${thai_date(c.date)} ${c.items.length} เรื่อง`" @click="day = c.date">
				<b>{{ Number(c.date.slice(8)) }}</b>
				<span v-for="i in c.items.slice(0, 3)" :key="i.key" class="td-chip" :class="[`is-${i.tone}`, { 'is-off': i.off }]">{{ i.title }}</span>
				<small v-if="c.items.length > 3">+{{ c.items.length - 3 }}</small>
				<span class="td-marks"><i v-for="i in c.items.slice(0, 4)" :key="i.key" class="td-mark" :class="`is-${i.tone}`"></i></span>
			</button>
		</div>
		<section>
			<h2 class="td-h">{{ thai_date(day, { year: true }) }} <small>{{ day_rows.length + day_others.length }}</small></h2>
			<TodoRows v-if="day_rows.length" :rows="day_rows" :users="users" :today="today" :hide_project="hide_project" people @done="$emit('done', $event)" />
			<div v-if="day_others.length" class="td-rows td-others">
				<component :is="o.doctype ? 'button' : 'div'" v-for="o in day_others" :key="o.key" :type="o.doctype ? 'button' : undefined" class="td-row" @click="o.doctype && open_document(o.doctype, o.name)">
					<i class="td-mark" :class="`is-${o.tone}`"></i><span class="td-main"><b>{{ o.title }}</b><small>{{ [KINDS[o.kind].label, o.name].filter(Boolean).join(" · ") }}</small></span>
				</component>
			</div>
			<p v-if="!day_rows.length && !day_others.length" class="td-note">ไม่มีเรื่องในวันนี้</p>
		</section>
	</div>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import MonthNav from "../../../shared/components/MonthNav.vue";
import { call, show_error, thai_date } from "../../../shared/api.js";
import { open_document } from "../../../shared/notifications.js";
import { add_day, API, DOW, dow, pill } from "./todo.js";
import TodoRows from "./TodoRows.vue";

const KINDS = {
	holiday: { label: "วันหยุด", tone: "rose" },
	leave: { label: "วันลา", tone: "amber" },
	delivery: { label: "ของเข้า", tone: "green" },
	bill: { label: "ครบกำหนดจ่าย", tone: "gray" },
};
const KEY = "consbiz.todo.calendar";
const props = defineProps({ rows: Array, users: Object, today: String, project: String, hide_project: Boolean });
defineEmits(["done"]);
const month = ref(props.today.slice(0, 7));
const day = ref(props.today);
const others = ref([]);
const on = ref(saved());

function saved() {
	try {
		return JSON.parse(localStorage.getItem(KEY)) || ["holiday"];
	} catch {
		return ["holiday"];
	}
}
function toggle(key) {
	on.value = on.value.includes(key) ? on.value.filter((k) => k !== key) : [...on.value, key];
	try {
		localStorage.setItem(KEY, JSON.stringify(on.value));
	} catch {
		// ใช้เฉพาะครั้งนี้
	}
}
function go_today() {
	month.value = props.today.slice(0, 7);
	day.value = props.today;
}
watch(month, (value) => {
	if (!value) month.value = props.today.slice(0, 7);
	else if (!day.value.startsWith(value)) day.value = props.today.startsWith(value) ? props.today : `${value}-01`;
});

// เต็มสัปดาห์ อาทิตย์–เสาร์
const range = computed(() => {
	const first = `${month.value}-01`;
	const start = add_day(first, -dow(first));
	const [y, m] = month.value.split("-").map(Number);
	const last = new Date(Date.UTC(y, m, 0)).toISOString().slice(0, 10);
	return { start, end: add_day(last, 6 - dow(last)) };
});
let request = 0;
watch(
	() => [range.value.start, range.value.end, props.project],
	async ([start, end, project]) => {
		const id = ++request;
		try {
			const rows = await call(`${API}get_calendar`, { start, end, project: project || undefined });
			if (id === request) others.value = rows.map((r, i) => ({ ...r, key: `${r.kind}:${i}`, tone: KINDS[r.kind].tone }));
		} catch (error) {
			if (id === request) others.value = [];
			show_error(error);
		}
	},
	{ immediate: true }
);
const shown = computed(() => others.value.filter((o) => on.value.includes(o.kind)));
const by_day = computed(() => {
	const out = {};
	const add = (date, item) => (out[date] ||= []).push(item);
	for (const o of shown.value.filter((o) => o.kind === "holiday")) add(o.date, o);
	for (const r of props.rows) if (r.due_date) add(r.due_date, { key: r.name, title: r.title, tone: r.status === "Done" ? "gray" : pill(r, props.today)?.tone === "rose" ? "rose" : "blue", off: r.status === "Done" });
	for (const o of shown.value.filter((o) => o.kind !== "holiday")) add(o.date, o);
	return out;
});
const cells = computed(() => {
	const out = [];
	for (let date = range.value.start; date <= range.value.end; date = add_day(date, 1)) {
		const items = by_day.value[date] || [];
		out.push({ date, items, holiday: items.some((i) => i.kind === "holiday") });
	}
	return out;
});
const day_rows = computed(() => props.rows.filter((r) => r.due_date === day.value));
const day_others = computed(() => shown.value.filter((o) => o.date === day.value));
</script>
