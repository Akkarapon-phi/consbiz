<!-- แผนงานบนมือถือ: เปิดมาเป็น Gantt พร้อมคอลัมน์งาน (PlanEdit แบบดูอย่างเดียว) รายการงานตามหมวดอยู่ที่ /pm/plan/list (ปุ่มขวาบน) -->
<template>
	<PlanEdit v-if="!list" readonly :params="{}"><template #actions><button type="button" class="ss-icon-btn" aria-label="ดูแบบรายการ" title="ดูแบบรายการ" @click="go('plan', { mode: 'list' })"><Icon name="list" :size="21" /></button></template></PlanEdit>
	<div v-else>
		<TopBar title="รายการงาน" back_to="plan"><template #actions><button type="button" class="ss-icon-btn" aria-label="ดูแบบ Gantt" title="ดูแบบ Gantt" @click="go('plan')"><Icon name="gantt" :size="21" /></button></template></TopBar>
		<div class="m-page">
			<div class="m-body st-tight"><FindBox v-model="txt" label="ชื่องาน หรือ WBS" /></div>
			<div v-if="data" class="m-tabrow"><div class="m-tabs" role="tablist" aria-label="กรองงาน"><button v-for="f in FILTERS" :key="f.value" type="button" role="tab" :aria-selected="filter === f.value" :class="{ 'is-active': filter === f.value }" @click="filter = f.value">{{ f.label }}<span>{{ num(tasks.filter(f.test).length) }}</span></button></div></div>
			<div class="m-list">
				<ListState :loading="loading" :ready="data !== null" :failed="failed" :empty="data === false || !groups.length" :icon="data === false ? 'layers' : 'search'" :title="data === false ? 'โครงการนี้ยังไม่มีแผนงาน' : txt ? 'ไม่พบงาน' : 'ไม่มีงานในตัวกรองนี้'" @retry="load">
					<details v-for="g in groups" :key="g.top.name" class="m-rows st-group" :open="groups.length < 4 || !!txt">
						<summary><span><b>{{ g.top.item_name }}</b><small>{{ g.top.wbs }} · {{ num(g.rows.length) }} งาน<template v-if="g.top.actual !== undefined"> · จริง {{ pct(g.top.actual, 1) }}% แผน {{ pct(g.top.plan, 1) }}%</template></small></span><Icon name="chevron-down" :size="18" /></summary>
						<button v-for="t in g.rows" :key="t.name" type="button" class="m-row" @click="open = t">
							<span class="st-between"><b>{{ t.item_name }}</b><em v-if="t.status" class="m-status" :class="TASK_TONE[t.status]">{{ t.status_label }}</em></span>
							<span class="st-track is-plan"><BarFill :value="t.plan" /><BarFill tag="i" :value="t.actual" /></span>
							<small class="st-mute"><Icon v-if="t.critical" name="flag" :size="12" class="is-late" /> {{ t.wbs }} · {{ range(t) }} · จริง {{ pct(t.actual, 1) }}% แผน {{ pct(t.plan, 1) }}%</small>
						</button>
					</details>
				</ListState>
			</div>
		</div>
		<Sheet :open="!!open" :title="open?.item_name" :subtitle="open && [open.wbs, open.path].filter(Boolean).join(' · ')" @close="open = null">
			<dl v-if="open" class="m-pairs"><div v-for="f in facts" :key="f[0]"><dt>{{ f[0] }}</dt><dd>{{ f[1] }}</dd></div></dl>
		</Sheet>
	</div>
</template>

<script setup>
import { computed, ref } from "vue";
import BarFill from "../../shared/components/BarFill.vue";
import Icon from "../../shared/components/Icon.vue";
import Sheet from "../../shared/components/Sheet.vue";
import TopBar from "../../shared/components/TopBar.vue";
import PlanEdit from "../views/pm/PlanEdit.vue";
import FindBox from "./FindBox.vue";
import ListState from "./ListState.vue";
import { call, go, num, show_error, state, thai_date, today } from "../../shared/api.js";
import { matches } from "../../shared/table.js";
import { TASK_TONE, pct } from "./work.js";

const list = state.route.params.mode === "list";
const LATE = ["behind", "not_started", "overdue"];
const now = today();
const FILTERS = [
	{ value: "now", label: "ช่วงนี้", test: (t) => t.start && String(t.start) <= now && String(t.end) >= now && t.status !== "done" },
	{ value: "late", label: "ช้า", test: (t) => LATE.includes(t.status) },
	{ value: "critical", label: "วิกฤต", test: (t) => t.critical },
	{ value: "done", label: "เสร็จแล้ว", test: (t) => t.status === "done" },
	{ value: "all", label: "ทั้งหมด", test: () => true },
];
const data = ref(null); // false = ไม่มีแผนงาน
const loading = ref(false);
const failed = ref(false);
const txt = ref("");
const filter = ref("now");
const open = ref(null);
// งานย่อยทุกแถว พร้อมหมวดบนสุดและชื่อหัวข้อที่ครอบอยู่
const tasks = computed(() => {
	const heads = [];
	return (data.value?.rows || []).flatMap((r) => {
		heads.length = r.indent;
		if (r.is_group) {
			heads[r.indent] = r;
			return [];
		}
		const path = heads.filter(Boolean);
		return [{ ...r, top: path[0] || { name: "-", wbs: "", item_name: "งานอื่น" }, path: path.map((h) => h.item_name).join(" › ") }];
	});
});
const groups = computed(() => {
	const test = txt.value.trim() ? (t) => matches(txt.value, t.wbs, t.item_name, t.path) : FILTERS.find((f) => f.value === filter.value).test;
	const out = new Map();
	for (const t of tasks.value.filter(test)) {
		if (!out.has(t.top.name)) out.set(t.top.name, { top: t.top, rows: [] });
		out.get(t.top.name).rows.push(t);
	}
	return [...out.values()];
});
const range = (t) => (t.start ? `${thai_date(t.start)} – ${thai_date(t.end, { year: true })}` : "ยังไม่กำหนดวัน");
const facts = computed(() => {
	const t = open.value;
	return [
		["สถานะ", t.status_label || "ยังไม่กำหนดวัน"],
		["กำหนดตามแผน", range(t)],
		t.baseline_start && ["แผนสัญญา", `${thai_date(t.baseline_start)} – ${thai_date(t.baseline_end, { year: true })}`],
		["จริง / แผน", `${pct(t.actual)}% / ${pct(t.plan)}%`],
		t.quantity > 0 && ["ปริมาณ", `${num(t.quantity)} ${t.uom || ""}`],
		["น้ำหนักในโครงการ", `${pct(t.weight, 3)}%`],
		t.critical && ["งานวิกฤต", "ช้าแล้วโครงการช้าตาม"],
		t.is_variation && ["ที่มา", "งานเพิ่ม (VO)"],
	].filter(Boolean);
});
async function load() {
	loading.value = true;
	failed.value = false;
	try {
		data.value = (await call("consbiz.site_app.get_plan", { project: state.project.name })) || false;
		// ไม่มีงานในช่วงนี้: เปิดที่ทั้งหมด
		if (!tasks.value.some(FILTERS[0].test)) filter.value = "all";
	} catch (error) {
		failed.value = true;
		show_error(error);
	} finally {
		loading.value = false;
	}
}
if (list) load();
</script>
