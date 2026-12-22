<!-- Dashboard จัดซื้อบนมือถือแบบใหม่ (site_docs.get_purchase_dashboard + ตัวเลขของหมวดใน state.summaries)
     รถบนถนน = ของที่มีกำหนดส่งจริงใน 7 วัน วันละคัน (หลายใบ = ตัวเลขบนรถ) -->
<template>
	<div>
		<TopBar title="Dashboard" />
		<div class="m-page" :class="{ 'is-first': first }">
			<section v-if="can_po" class="m-hero">
				<div class="m-say">
					<span>ของที่จะเข้าไซต์ 7 วันนี้</span>
					<strong v-if="!data">กำลังโหลด…</strong>
					<strong v-else-if="data.deliveries.length">{{ data.deliveries.length }} ใบ · {{ money(delivery_total, { short: true }) }} บาท</strong>
					<strong v-else>ไม่มีของเข้า</strong>
				</div>
				<template v-if="data?.deliveries.length">
					<div class="m-lane">
						<div class="m-days">
							<span v-for="d in days" :key="d.date">{{ d.label }}<b>{{ d.day }}</b></span>
						</div>
						<div class="m-road">
							<button
								v-for="(t, i) in trucks"
								:key="t.date"
								type="button"
								class="m-truck"
								:class="{ 'is-active': t.date === picked?.date }"
								:style="{ left: `${((t.at + 0.5) / 7) * 100}%`, '--i': i }"
								:aria-label="`${thai_date(t.date)} ${t.rows.length} ใบ`"
								:aria-pressed="t.date === picked?.date"
								@click="day = t.date"
							>
								<svg viewBox="0 0 46 30" width="46" height="30" aria-hidden="true">
									<rect class="m-box" x="1" y="4" width="27" height="18" rx="3" />
									<path class="m-cab" d="M30 9h7l7 7v6H30z" /><path class="m-glass" d="M33 12h3l4 4h-7z" />
									<circle cx="10" cy="24" r="4" /><circle cx="36" cy="24" r="4" />
									<text v-if="t.rows.length > 1" x="14.5" y="17.5">{{ t.rows.length }}</text>
								</svg>
							</button>
						</div>
					</div>
					<div class="m-drops">
						<button v-for="r in picked.rows.slice(0, 3)" :key="r.name" type="button" @click="go_doc('po', 'doc', { name: r.name })">
							<span><b>{{ r.party }}</b><small>{{ [r.name, r.project_name || r.project].filter(Boolean).join(" · ") }}</small></span>
							<b>{{ money(r.amount) }}</b>
						</button>
						<button v-if="picked.rows.length > 3" type="button" class="is-more" @click="go('po', { filter: 'recv' })">ดูทั้งหมด {{ picked.rows.length }} ใบ</button>
					</div>
				</template>
				<img v-else-if="data" class="m-art" :src="ART" alt="" width="900" height="520" />
			</section>

			<div class="m-body">
				<LoadError v-if="failed" title="โหลด Dashboard ไม่สำเร็จ" @retry="load" />
				<div class="m-tiles">
					<button v-for="t in tiles" :key="t.key" type="button" class="m-tile" :class="{ 'is-hot': t.hot && t.count, 'is-zero': !t.count }" @click="go(t.view, { filter: t.filter })">
						<span>{{ t.label }}</span>
						<b><CountUp :value="t.count" :format="(n) => `${Math.round(n)} ใบ`" /></b>
						<small>{{ t.count ? t.note : "ไม่มีค้าง" }}</small>
					</button>
				</div>

				<section v-if="data" class="m-card">
					<span class="m-card-label">ยอดสั่งซื้อ {{ thai_month(month.month) }} (บาท)</span>
					<b class="m-huge"><CountUp :value="month.amount" /></b>
					<div class="m-bars" role="group" aria-label="ยอดสั่งซื้อรายเดือน">
						<button v-for="(b, i) in data.months" :key="b.month" type="button" :class="{ 'is-active': i === bar }" :aria-pressed="i === bar" :aria-label="`${thai_month(b.month)} ${money(b.amount)} บาท`" :style="{ '--i': i }" @click="bar = i">
							<i :style="{ height: `${peak ? Math.max(b.amount ? 3 : 0, (b.amount / peak) * 100) : 0}%` }"></i>{{ thai_month(b.month) }}
						</button>
					</div>
				</section>

				<section v-for="block in blocks" :key="block.title" class="m-block">
					<h2>{{ block.title }}</h2>
					<div class="m-rows">
						<button v-for="r in block.rows" :key="r.name" type="button" class="m-row" @click="go_doc(r.kind, 'doc', { name: r.name })">
							<span class="m-line"><b>{{ r.party || r.title || r.name }}</b><b>{{ money(r.amount) }}</b></span>
							<span class="m-line is-sub"><span>{{ r.name }}</span><em>{{ r.due ? thai_date(r.due, { year: true }) : r.status_label }}</em></span>
						</button>
					</div>
				</section>
			</div>
		</div>
	</div>
</template>

<script setup>
import { computed, inject, onMounted, ref, watch } from "vue";
import TopBar from "../components/TopBar.vue";
import LoadError from "../components/LoadError.vue";
import CountUp from "./CountUp.vue";
import { can_doc, go_doc } from "../docs/kinds.js";
import { call, go, money, scope_args, scope_key, show_error, state, thai_date } from "../api.js";
import { first_play } from "./lab.js";

const ART = "/assets/consbiz/images/mobile/empty-site.webp";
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
		return { date, day: Number(date.slice(8)), label: n ? WEEK[new Date(`${date}T00:00Z`).getUTCDay()] : "วันนี้" };
	})
);
const trucks = computed(() =>
	days.value
		.map((d, at) => ({ date: d.date, at, rows: data.value.deliveries.filter((r) => String(r.due).slice(0, 10) === d.date) }))
		.filter((t) => t.rows.length)
);
const picked = computed(() => trucks.value.find((t) => t.date === day.value) || trucks.value[0]);
const delivery_total = computed(() => data.value.deliveries.reduce((sum, r) => sum + Number(r.amount || 0), 0));
const month = computed(() => data.value.months[bar.value]);
const peak = computed(() => Math.max(0, ...data.value.months.map((m) => m.amount)));
const thai_month = (value) => thai_date(`${value}-01`).replace(/^1 /, "");

const tiles = computed(() => {
	const s = state.summaries.purchase || {};
	const baht = (set) => `${money(set?.amount, { short: true })} บาท`;
	return [
		can_po && { key: "late", label: "เลยกำหนดส่ง", count: data.value?.late.count || 0, note: baht(data.value?.late), hot: true, view: "po", filter: "late" },
		can_po && { key: "bill", label: "รับครบ รอวางบิล", count: data.value?.bill.count || 0, note: baht(data.value?.bill), view: "po", filter: "bill" },
		can_doc("mr") && { key: "mr", label: "ขอซื้อ รอสั่งซื้อ", count: s.mr_todo?.count || 0, note: "ยังไม่ได้เปิดใบสั่งซื้อ", view: "mr", filter: "todo" },
		can_doc("pi") && { key: "pi", label: "เลยกำหนดจ่าย", count: s.pi_overdue?.count || 0, note: baht(s.pi_overdue), hot: true, view: "pi", filter: "late" },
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
