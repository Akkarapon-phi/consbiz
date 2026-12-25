<!-- Dashboard ขายบนมือถือแบบใหม่ (site_docs.get_sales_dashboard + ตัวเลขของหมวดใน state.summaries)
     การ์ดหลักใบเดียว = เงินค้างรับ → งานค้าง 4 ช่อง → เงินครบกำหนดรับ 7 วัน → ยอดแจ้งหนี้รายเดือน -->
<template>
	<div>
		<TopBar title="Dashboard" />
		<div class="m-page m-body" :class="{ 'is-first': first }">
			<LoadError v-if="failed" title="โหลด Dashboard ไม่สำเร็จ" @retry="load" />
			<section v-if="can_si" class="m-hero">
				<span class="m-hero-label">ค้างรับจากลูกค้า (บาท)</span>
				<b class="m-hero-value"><CountUp :value="s.si_unpaid?.amount || 0" /></b>
				<div class="m-meter" role="img" :aria-label="`รับแล้ว ${received}%`"><BarFill tag="i" :value="received" /></div>
				<span class="m-hero-note"><span>{{ s.si_unpaid?.count || 0 }} ใบ</span><span>รับแล้ว {{ received }}%</span></span>
				<div class="m-hero-acts">
					<button type="button" class="m-btn is-light" @click="go('si', { filter: 'todo' })">ดูรายการ</button>
					<button v-if="can_doc('si', 'create')" type="button" class="m-btn is-act" @click="go_doc('si', 'form', { name: 'new' })"><Icon name="plus" :size="18" :stroke="2.6" /> แจ้งหนี้</button>
				</div>
			</section>

			<div class="m-tiles">
				<button v-for="t in tiles" :key="t.key" type="button" class="m-tile" :class="[`is-${t.tone}`, { 'is-zero': !t.count }]" @click="go(t.view, { filter: t.filter })">
					<span class="m-tile-top"><i><Icon :name="t.icon" :size="18" /></i><b><CountUp :value="t.count" :format="(n) => String(Math.round(n))" /><small>ใบ</small></b></span>
					<span>{{ t.label }}</span>
					<small>{{ t.count ? t.note : "ไม่มีค้าง" }}</small>
				</button>
			</div>

			<template v-if="data">
				<WeekCard title="เงินครบกำหนดรับ 7 วันนี้" kind="si" :today="data.today" :rows="data.collections" empty="ยังไม่มีใบที่ครบกำหนดรับในช่วงนี้" @all="go('si', { filter: 'todo' })" />
				<section class="m-card">
					<h2>ยอดแจ้งหนี้ <small>{{ thai_month(month.month) }} (บาท)</small></h2>
					<b class="m-huge"><CountUp :value="month.amount" /></b>
					<AreaChart v-model="bar" label="ยอดแจ้งหนี้รายเดือน" :points="data.months.map((m) => ({ key: m.month, label: thai_month(m.month), value: m.amount }))" />
				</section>
			</template>

			<section v-if="can_doc('qtn') && s.expiring?.length" class="m-card">
				<h2>ใบเสนอราคาที่ต้องตาม</h2>
				<div class="m-steps is-plain">
					<button v-for="r in s.expiring" :key="r.name" type="button" @click="go_doc('qtn', 'doc', { name: r.name })">
						<span class="m-line"><b>{{ r.party || r.name }}</b><b>{{ money(r.amount) }}</b></span>
						<span class="m-line is-sub"><span>{{ r.name }}</span><em>{{ note("qtn", r).late ? note("qtn", r).text : `ถึง ${thai_date(r.due, { year: true })}` }}</em></span>
					</button>
				</div>
			</section>
		</div>
	</div>
</template>

<script setup>
import { computed, inject, onMounted, ref, watch } from "vue";
import TopBar from "../components/TopBar.vue";
import LoadError from "../components/LoadError.vue";
import BarFill from "../components/BarFill.vue";
import Icon from "../components/Icon.vue";
import CountUp from "./CountUp.vue";
import AreaChart from "./AreaChart.vue";
import WeekCard from "./WeekCard.vue";
import { can_doc, go_doc } from "../docs/kinds.js";
import { boot, call, go, money, scope_args, scope_key, show_error, state, thai_date } from "../api.js";
import { note } from "./doc_note.js";
import { first_play } from "./lab.js";

const reload_summary = inject("reload_summary");
const first = first_play("dash:sales");
const can_si = can_doc("si");
const data = ref(null);
const failed = ref(false);
const bar = ref(0);
const s = computed(() => state.summaries.sales || {});

let request = 0;
async function load() {
	reload_summary("sales");
	if (!can_si) return;
	const id = ++request;
	failed.value = false;
	try {
		const result = await call("consbiz.site_docs.get_sales_dashboard", scope_args());
		if (id !== request) return;
		data.value = result;
		bar.value = result.months.length - 1;
	} catch (error) {
		if (id !== request) return;
		failed.value = true;
		show_error(error);
	}
}
onMounted(load);
watch(scope_key, load);

const received = computed(() => Math.round(data.value?.received || 0));
const month = computed(() => data.value.months[bar.value]);
const thai_month = (value) => thai_date(`${value}-01`).replace(/^1 /, "");
const tiles = computed(() => {
	const baht = (set) => `${money(set?.amount, { short: true })} บาท`;
	const v = s.value;
	return [
		can_si && { key: "late", label: "เลยกำหนดรับ", count: v.si_overdue?.count || 0, note: baht(v.si_overdue), tone: "rose", icon: "alert", view: "si", filter: "late" },
		can_doc("so") && { key: "so", label: "รอส่งมอบ/วางบิล", count: v.so_todo?.count || 0, note: baht(v.so_todo), tone: "gold", icon: "clipboard-check", view: "so", filter: "todo" },
		can_doc("qtn") && { key: "qtn", label: "เสนอราคา รอตอบรับ", count: v.qtn_open?.count || 0, note: baht(v.qtn_open), tone: "indigo", icon: "file", view: "qtn", filter: "todo" },
		boot.retention?.sides?.in && { key: "ret", label: "เงินประกันถึงกำหนด", count: v.retention_in?.due || 0, note: "ขอคืนจากผู้ว่าจ้างได้", tone: "mint", icon: "shield", view: "sell-retention" },
	].filter(Boolean);
});
</script>
