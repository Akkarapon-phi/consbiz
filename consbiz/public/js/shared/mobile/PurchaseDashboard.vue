<!-- Dashboard จัดซื้อบนมือถือแบบใหม่ (site_docs.get_purchase_dashboard + ตัวเลขของหมวดใน state.summaries)
     การ์ดหลักไล่เฉดใบเดียว = ยอดรอรับของ → งานค้าง 4 ช่อง → ของเข้าไซต์ 7 วัน → ยอดสั่งซื้อรายเดือน -->
<template>
	<div>
		<TopBar title="Dashboard" />
		<div class="m-page m-body" :class="{ 'is-first': first }">
			<LoadError v-if="failed" title="โหลด Dashboard ไม่สำเร็จ" @retry="load" />
			<section v-if="can_po" class="m-hero">
				<span class="m-hero-label">รอรับของ (บาท)</span>
				<b class="m-hero-value"><CountUp :value="waiting.amount || 0" /></b>
				<div class="m-meter" role="img" :aria-label="`รับของแล้ว ${received}%`"><BarFill tag="i" :value="received" /></div>
				<span class="m-hero-note"><span>{{ waiting.count || 0 }} ใบ</span><span>รับแล้ว {{ received }}%</span></span>
				<div class="m-hero-acts">
					<button type="button" class="m-btn is-light" @click="go('po', { filter: 'recv' })">ดูรายการ</button>
					<button v-if="can_doc('po', 'create')" type="button" class="m-btn is-act" @click="go_doc('po', 'form', { name: 'new' })"><Icon name="plus" :size="18" :stroke="2.6" /> สั่งซื้อ</button>
				</div>
			</section>

			<div class="m-tiles">
				<button v-for="t in tiles" :key="t.key" type="button" class="m-tile" :class="[`is-${t.tone}`, { 'is-zero': !t.count }]" @click="go(t.view, { filter: t.filter })">
					<span class="m-tile-top"><i><Icon :name="t.icon" :size="18" /></i><b><CountUp :value="t.count" :format="(n) => String(Math.round(n))" /><small>ใบ</small></b></span>
					<span>{{ t.label }}</span>
					<small>{{ t.count ? t.note : "ไม่มีค้าง" }}</small>
				</button>
			</div>

			<section v-if="data" class="m-card">
				<h2>ของเข้าไซต์ 7 วันนี้ <small v-if="data.deliveries.length">{{ data.deliveries.length }} ใบ · {{ money(delivery_total, { short: true }) }} บาท</small></h2>
				<div class="m-days">
					<button v-for="d in days" :key="d.date" type="button" :disabled="!d.rows.length" :class="{ 'is-active': d.date === picked?.date }" :aria-pressed="d.date === picked?.date" :aria-label="`${thai_date(d.date)} ${d.rows.length} ใบ`" @click="day = d.date">
						{{ d.label }}<b>{{ d.day }}</b><i></i>
					</button>
				</div>
				<div v-if="picked" class="m-steps">
					<button v-for="r in picked.rows.slice(0, 4)" :key="r.name" type="button" @click="go_doc('po', 'doc', { name: r.name })">
						<span class="m-line"><b>{{ r.party }}</b><b>{{ money(r.amount) }}</b></span>
						<span class="m-line is-sub"><span>{{ [r.name, r.project_name || r.project].filter(Boolean).join(" · ") }}</span></span>
					</button>
					<button v-if="picked.rows.length > 4" type="button" class="is-more" @click="go('po', { filter: 'recv' })">ดูทั้งหมด {{ picked.rows.length }} ใบ</button>
				</div>
				<p v-else class="m-none">ยังไม่มีใบที่กำหนดส่งในช่วงนี้</p>
			</section>

			<section v-if="data" class="m-card">
				<h2>ยอดสั่งซื้อ <small>{{ thai_month(month.month) }} (บาท)</small></h2>
				<b class="m-huge"><CountUp :value="month.amount" /></b>
				<AreaChart v-model="bar" label="ยอดสั่งซื้อรายเดือน" :points="data.months.map((m) => ({ key: m.month, label: thai_month(m.month), value: m.amount }))" />
			</section>

			<section v-for="block in blocks" :key="block.title" class="m-card">
				<h2>{{ block.title }}</h2>
				<div class="m-steps is-plain">
					<button v-for="r in block.rows" :key="r.name" type="button" @click="go_doc(r.kind, 'doc', { name: r.name })">
						<span class="m-line"><b>{{ r.party || r.title || r.name }}</b><b>{{ money(r.amount) }}</b></span>
						<span class="m-line is-sub"><span>{{ r.name }}</span><em>{{ r.due ? thai_date(r.due, { year: true }) : r.status_label }}</em></span>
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
import { can_doc, go_doc } from "../docs/kinds.js";
import { call, go, money, scope_args, scope_key, show_error, state, thai_date } from "../api.js";
import { first_play } from "./lab.js";

const WEEK = ["อา", "จ", "อ", "พ", "พฤ", "ศ", "ส"];
const reload_summary = inject("reload_summary");
const first = first_play("dash:purchase");
const can_po = can_doc("po");
const data = ref(null);
const failed = ref(false);
const day = ref(null);
const bar = ref(0);

let request = 0;
async function load() {
	reload_summary("purchase");
	if (!can_po) return;
	const id = ++request;
	failed.value = false;
	try {
		const result = await call("consbiz.site_docs.get_purchase_dashboard", scope_args());
		if (id !== request) return;
		data.value = result;
		bar.value = result.months.length - 1;
		day.value = null;
	} catch (error) {
		if (id !== request) return;
		failed.value = true;
		show_error(error);
	}
}
onMounted(load);
watch(scope_key, load);

// วันที่แบบไม่ผ่านเขตเวลา (YYYY-MM-DD)
const add_day = (date, n) => {
	const [y, m, d] = date.split("-").map(Number);
	return new Date(Date.UTC(y, m - 1, d + n)).toISOString().slice(0, 10);
};
const days = computed(() =>
	Array.from({ length: 7 }, (_, n) => {
		const date = add_day(data.value.today, n);
		return {
			date,
			day: Number(date.slice(8)),
			label: n ? WEEK[new Date(`${date}T00:00Z`).getUTCDay()] : "วันนี้",
			rows: data.value.deliveries.filter((r) => String(r.due).slice(0, 10) === date),
		};
	})
);
const picked = computed(() => {
	const busy = days.value.filter((d) => d.rows.length);
	return busy.find((d) => d.date === day.value) || busy[0];
});
const waiting = computed(() => state.summaries.purchase?.po_receive || {});
const received = computed(() => Math.round(waiting.value.progress || 0));
const delivery_total = computed(() => data.value.deliveries.reduce((sum, r) => sum + Number(r.amount || 0), 0));
const month = computed(() => data.value.months[bar.value]);
const thai_month = (value) => thai_date(`${value}-01`).replace(/^1 /, "");

const tiles = computed(() => {
	const s = state.summaries.purchase || {};
	const baht = (set) => `${money(set?.amount, { short: true })} บาท`;
	return [
		can_po && { key: "late", label: "เลยกำหนดส่ง", count: data.value?.late.count || 0, note: baht(data.value?.late), tone: "rose", icon: "alert", view: "po", filter: "late" },
		can_po && { key: "bill", label: "รับครบ รอวางบิล", count: data.value?.bill.count || 0, note: baht(data.value?.bill), tone: "gold", icon: "file", view: "po", filter: "bill" },
		can_doc("mr") && { key: "mr", label: "ขอซื้อ รอสั่งซื้อ", count: s.mr_todo?.count || 0, note: "ยังไม่เปิดใบสั่งซื้อ", tone: "indigo", icon: "clipboard", view: "mr", filter: "todo" },
		can_doc("pi") && { key: "pi", label: "เลยกำหนดจ่าย", count: s.pi_overdue?.count || 0, note: baht(s.pi_overdue), tone: "mint", icon: "wallet", view: "pi", filter: "late" },
	].filter(Boolean);
});
const blocks = computed(() => {
	const s = state.summaries.purchase || {};
	return [
		{ title: "PO แก้ไขแล้ว รอส่งผู้รับเหมา", rows: s.po_resend },
		{ title: "ต้องจ่ายภายใน 7 วัน", rows: can_doc("pi") ? s.to_pay : null },
	].filter((b) => b.rows?.length);
});
</script>
