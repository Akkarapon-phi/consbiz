<!-- คอนกรีตบนมือถือ: การ์ดเดือน (เลื่อนเดือนได้) → ค้นหา + Excel → รายการจุดที่เท -->
<template>
	<div>
		<SiteTop title="คอนกรีต"><a class="ss-icon-btn" :href="excel_url" download :aria-label="`ดาวน์โหลด Excel ${month ? month_label : 'ทั้งโครงการ'}`"><Icon name="download" :size="20" /></a></SiteTop>
		<div class="m-page m-body sf-page st-fabspace">
			<section class="m-hero">
				<div class="st-between st-month"><button type="button" class="ss-icon-btn" aria-label="เดือนก่อน" @click="move(-1)"><Icon name="chevron-left" :size="20" /></button><b aria-live="polite">{{ month_label }}</b><button type="button" class="ss-icon-btn" aria-label="เดือนถัดไป" @click="move(1)"><Icon name="chevron-right" :size="20" /></button></div>
				<strong class="m-hero-value">{{ num(sum(docs)) }} คิว</strong>
				<p class="sf-hero-note">{{ docs.length }} จุด · {{ num(docs.reduce((n, x) => n + (x.ticket_count || 0), 0)) }} คัน</p>
				<dl class="st-split"><div><dt>ทั้งโครงการ</dt><dd>{{ num(total.qty) }} คิว</dd></div><div><dt>ยืนยันแล้ว</dt><dd>{{ num(total.confirmed) }} คิว</dd></div></dl>
				<button type="button" class="st-alltime" @click="month = month ? '' : today().slice(0, 7)">{{ month ? "ดูทุกเดือน" : "ดูเฉพาะเดือนนี้" }}</button>
			</section>
			<FindBox v-model="txt" label="งาน หรือตำแหน่งที่เท" />
			<ListState :loading="loading" :ready="!!data" :failed="failed" :empty="!rows.length" :icon="txt ? 'search' : 'truck'" :title="txt ? 'ไม่พบรายการ' : month ? 'เดือนนี้ยังไม่มีการเท' : 'ยังไม่มีการเท'" @retry="load">
				<div class="m-rows"><button v-for="c in rows" :key="c.name" type="button" class="m-row m-todo" @click="go('concrete-form', { name: c.name })"><span><b>{{ c.task_name || c.wbs || c.name }}</b><small>{{ [c.wbs, c.location].filter(Boolean).join(" · ") }}</small><small>{{ [thai_date(c.date), `${c.ticket_count || 0} คัน`, c.planned_qty > 0 && `แผน ${num(c.planned_qty)}`, c.employer_qty > 0 && `ผู้ว่าจ้าง ${num(c.employer_qty)}`].filter(Boolean).join(" · ") }}</small><small class="st-one">{{ c.concrete_item_name }}</small></span><span class="st-end st-big"><b>{{ num(c.total_qty) }}</b><small>คิว</small><em class="m-status" :class="c.docstatus ? 'is-green' : ''">{{ c.docstatus ? "ยืนยันแล้ว" : "ร่าง" }}</em></span></button></div>
			</ListState>
		</div>
		<CreateFab v-if="boot.can.concrete && data?.construction_management" label="เทคอนกรีต" :options="[{ key: 'new', label: 'เทคอนกรีต', onclick: () => go('concrete-form') }]" />
	</div>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import Icon from "../../shared/components/Icon.vue";
import CreateFab from "../../shared/mobile/CreateFab.vue";
import FindBox from "./FindBox.vue";
import ListState from "./ListState.vue";
import SiteTop from "./SiteTop.vue";
import { boot, call, go, num, replace_params, show_error, state, thai_date, today } from "../../shared/api.js";
import { matches } from "../../shared/table.js";

const saved = state.route.params.month || "";
const month = ref(saved === "all" ? "" : /^\d{4}-(0[1-9]|1[0-2])$/.test(saved) ? saved : today().slice(0, 7)); // "" = ทุกเดือน
const data = ref(null);
const loading = ref(false);
const failed = ref(false);
const txt = ref("");
const docs = computed(() => data.value?.docs || []);
const total = computed(() => data.value?.project_total || { qty: 0, confirmed: 0 });
const sum = (rows) => rows.reduce((n, x) => n + (x.total_qty || 0), 0);
const rows = computed(() => docs.value.filter((x) => matches(txt.value, x.task_name, x.wbs, x.location, x.name)));
const month_label = computed(() => {
	if (!month.value) return "ทุกเดือน";
	const [y, m] = month.value.split("-").map(Number);
	return new Intl.DateTimeFormat("th-TH", { month: "long", year: "numeric" }).format(new Date(y, m - 1, 1));
});
const excel_url = computed(() => `/api/method/consbiz.store_app.export_concrete?${new URLSearchParams({ project: state.project.name, ...(month.value ? { month: month.value } : {}) })}`);
function move(n) {
	const [y, m] = (month.value || today()).split("-").map(Number);
	const d = new Date(y, m - 1 + n, 1);
	month.value = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
}
let seq = 0;
async function load() {
	const mine = ++seq;
	loading.value = true;
	failed.value = false;
	try {
		const result = await call("get_concrete", { project: state.project.name, month: month.value || null });
		if (mine === seq) data.value = result;
	} catch (error) {
		if (mine !== seq) return;
		failed.value = true;
		show_error(error);
	} finally {
		if (mine === seq) loading.value = false;
	}
}
watch(month, () => {
	replace_params("concrete", { month: month.value || "all" });
	load();
});
load();
</script>
