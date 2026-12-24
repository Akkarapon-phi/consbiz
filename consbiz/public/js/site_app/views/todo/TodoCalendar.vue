<!-- ปฏิทินเดือน: งานตามกำหนดเสร็จ + วันหยุด วันลา ของเข้า (project_todo.get_calendar) แสดงทั้งหมดเสมอ ไม่มีปุ่มเปิดปิด (ตกลง 2026-12-24)
     จุด/แถบ: งาน = น้ำเงิน เลยกำหนด = แดง เสร็จ = เขียว ของเข้า = น้ำตาล  เลขวัน: วันหยุด = แดง มีคนลา = เหลือง (จอกว้างมีพื้นช่องสีอ่อนด้วย)
     แสดง 6 สัปดาห์เสมอ เปลี่ยนเดือนแล้วของด้านล่างไม่ขยับ
     จอแคบ: จุดเดียวต่อชนิด งานหลายเรื่องใช้สีของเรื่องที่ต้องสนใจก่อน แตะวัน = เห็นครบด้านล่าง -->
<template>
	<div class="td-cal-page">
		<div class="td-cal-top is-month">
			<MonthNav v-model="month" />
			<button type="button" class="ss-btn ss-btn--ghost" @click="go_today">วันนี้</button>
		</div>
		<div class="td-cal">
			<span v-for="d in DOW" :key="d" class="td-cal-dow">{{ d }}</span>
			<button v-for="c in cells" :key="c.date" type="button" :class="{ 'is-out': !c.date.startsWith(month), 'is-today': c.date === today, 'is-active': c.date === day, 'is-holiday': c.holiday, 'is-leave': !c.holiday && c.leave }" :aria-pressed="c.date === day" :aria-label="[thai_date(c.date), c.holiday, `งาน ${c.tasks.length}`, ...c.others.map((o) => o.text)].filter(Boolean).join(' ')" @click="day = c.date">
				<b>{{ Number(c.date.slice(8)) }}</b>
				<small v-if="c.holiday" class="td-holiday">{{ c.holiday }}</small>
				<span v-for="i in c.tasks.slice(0, 3)" :key="i.name" class="td-chip" :class="[`is-${i.tone}`, { 'is-off': i.off }]">{{ i.title }}</span>
				<small v-if="c.tasks.length > 3">+{{ c.tasks.length - 3 }} งาน</small>
				<span v-for="o in c.others" :key="o.kind" class="td-chip" :class="`is-${o.kind}`">{{ o.text }}</span>
				<span class="td-marks"><i v-if="c.dot" class="td-mark" :class="`is-${c.dot}`"></i><i v-if="c.delivery" class="td-mark is-delivery"></i></span>
			</button>
		</div>
		<p class="td-legend" aria-hidden="true"><span><i class="td-mark"></i>งาน</span><span><i class="td-mark is-rose"></i>เลยกำหนด</span><span><i class="td-mark is-green"></i>เสร็จ</span><span><i class="td-mark is-delivery"></i>ของเข้า</span><span><b class="is-holiday">31</b>วันหยุด</span><span><b class="is-leave">31</b>มีคนลา</span></p>
		<section>
			<h2 class="td-h">{{ thai_date(day, { year: true }) }} <small>{{ day_rows.length + day_others.length }}</small></h2>
			<TodoRows v-if="day_rows.length" :rows="day_rows" :users="users" :today="today" :hide_project="hide_project" people @done="$emit('done', $event)" />
			<div v-if="day_others.length" class="td-rows td-others">
				<component :is="o.doctype ? 'button' : 'div'" v-for="o in day_others" :key="o.key" :type="o.doctype ? 'button' : undefined" class="td-row" @click="o.doctype && open_document(o.doctype, o.name)">
					<Icon :name="KINDS[o.kind].icon" :size="20" /><span class="td-main"><b>{{ o.title }}</b><small>{{ [KINDS[o.kind].label, o.name].filter(Boolean).join(" · ") }}</small></span>
				</component>
			</div>
			<p v-if="!day_rows.length && !day_others.length" class="td-note">ไม่มีเรื่องในวันนี้</p>
		</section>
	</div>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import Icon from "../../../shared/components/Icon.vue";
import MonthNav from "../../../shared/components/MonthNav.vue";
import { call, show_error, thai_date } from "../../../shared/api.js";
import { open_document } from "../../../shared/notifications.js";
import { add_day, API, DOW, dow, pill } from "./todo.js";
import TodoRows from "./TodoRows.vue";

const KINDS = {
	holiday: { label: "วันหยุด", icon: "sun" },
	leave: { label: "ลา", icon: "user", unit: "คน" },
	delivery: { label: "ของเข้า", icon: "truck", unit: "ราย" },
};
const props = defineProps({ rows: Array, users: Object, today: String, project: String, hide_project: Boolean });
defineEmits(["done"]);
const month = ref(props.today.slice(0, 7));
const day = ref(props.today);
const others = ref([]);

function go_today() {
	month.value = props.today.slice(0, 7);
	day.value = props.today;
}
watch(month, (value) => {
	if (!value) month.value = props.today.slice(0, 7);
	else if (!day.value.startsWith(value)) day.value = props.today.startsWith(value) ? props.today : `${value}-01`;
});

const range = computed(() => {
	const first = `${month.value}-01`;
	const start = add_day(first, -dow(first));
	return { start, end: add_day(start, 41) };
});
let request = 0;
watch(
	() => [range.value.start, range.value.end, props.project],
	async ([start, end, project]) => {
		const id = ++request;
		try {
			const rows = await call(`${API}get_calendar`, { start, end, project: project || undefined });
			if (id === request) others.value = rows.map((r, i) => ({ ...r, key: `${r.kind}:${i}` }));
		} catch (error) {
			if (id === request) others.value = [];
			show_error(error);
		}
	},
	{ immediate: true }
);
const cells = computed(() => {
	const out = [];
	for (let date = range.value.start; date <= range.value.end; date = add_day(date, 1)) {
		const here = others.value.filter((o) => o.date === date);
		const tasks = props.rows
			.filter((r) => r.due_date === date)
			.map((r) => ({ name: r.name, title: r.title, off: r.status === "Done", tone: r.status === "Done" ? "green" : pill(r, props.today)?.tone === "rose" ? "rose" : "blue" }));
		out.push({
			date,
			tasks,
			leave: here.some((o) => o.kind === "leave"),
			delivery: here.some((o) => o.kind === "delivery"),
			dot: ["rose", "blue", "green"].find((tone) => tasks.some((x) => x.tone === tone)),
			holiday: here.filter((o) => o.kind === "holiday").map((o) => o.title).join(", "),
			others: ["leave", "delivery"].flatMap((kind) => {
				const rows = here.filter((o) => o.kind === kind);
				const k = KINDS[kind];
				if (!rows.length) return [];
				return [{ kind, text: rows.length === 1 ? `${k.label}: ${rows[0].title}` : `${k.label} ${rows.length} ${k.unit}` }];
			}),
		});
	}
	return out;
});
const day_rows = computed(() => props.rows.filter((r) => r.due_date === day.value));
const day_others = computed(() => others.value.filter((o) => o.date === day.value));
</script>
