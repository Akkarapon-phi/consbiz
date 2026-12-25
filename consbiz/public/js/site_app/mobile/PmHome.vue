<!-- โครงการ หน้าแรก (มือถือแบบใหม่): ผลงานเทียบแผน + กำหนดสัญญา → เรื่องที่รอ → S-Curve → สถานะงาน → งานที่ช้า -->
<template>
	<div>
		<TopBar title="โครงการ" />
		<div v-if="state.project" class="m-page m-body sf-page">
			<ListState :loading="d === undefined" :ready="d !== undefined" :failed="state.summary_failed.pm" @retry="reload">
				<div v-if="!d" class="m-empty"><i><Icon name="layers" :size="26" /></i><b>โครงการนี้ยังไม่มีแผนงาน</b><span class="st-mute">ให้ออฟฟิศสร้างแผนงานก่อสร้างก่อน</span></div>
				<template v-else>
					<section class="m-hero">
						<span class="m-hero-label">ผลงาน ณ {{ thai_date(d.date, { year: true }) }}</span>
						<strong class="m-hero-value">{{ pct(d.progress.actual) }}%</strong>
						<div class="st-track st-hero-track" role="img" :aria-label="`จริง ${pct(d.progress.actual)}% แผน ${pct(d.progress.plan)}%`"><BarFill :value="d.progress.plan" /><BarFill tag="i" :value="d.progress.actual" /></div>
						<p class="sf-hero-note">แผน {{ pct(d.progress.plan) }}% · {{ variance_text }}</p>
						<dl class="st-split"><div v-for="f in contract" :key="f[0]"><dt>{{ f[0] }}</dt><dd>{{ f[1] }}</dd></div></dl>
						<div class="m-hero-acts"><button type="button" class="m-btn is-light" @click="go('lookahead')"><Icon name="calendar" :size="19" />รายสัปดาห์</button><button type="button" class="m-btn is-act" @click="go('plan')"><Icon name="gantt" :size="19" />ดูแผนงาน</button></div>
					</section>
					<div v-if="overrun > 0" class="m-alert is-rose sf-flat"><Icon name="alert" :size="20" /><span><b>คาดว่าเสร็จช้ากว่าสัญญา {{ num(overrun) }} วัน</b><small>ถ้าทำด้วยความเร็วเท่านี้ จะเสร็จ {{ thai_date(d.schedule.forecast_finish, { year: true }) }}</small></span></div>
					<section v-if="d.show_values" class="m-card"><h2>มูลค่า (บาท)</h2><dl class="m-pairs"><div v-for="f in values" :key="f[0]"><dt>{{ f[0] }}</dt><dd>{{ money(f[1]) }}</dd></div></dl></section>
					<section>
						<h2 class="m-home-h">เรื่องที่ต้องดู</h2>
						<div class="m-rows"><button v-for="r in todo" :key="r.label" type="button" class="m-row m-todo" :disabled="!r.run" @click="r.run?.()"><Icon :name="r.icon" :size="21" /><span><b>{{ r.label }}</b><small>{{ r.note }}</small></span><em class="m-status" :class="r.value ? r.tone : ''">{{ num(r.value) }}</em></button></div>
					</section>
					<section v-if="d.curve?.length > 1" class="m-card"><h2>S-Curve</h2><SCurve :points="d.curve" :basis="d.progress.basis" /></section>
					<section class="m-card">
						<h2>สถานะงาน<small>{{ num(d.tasks.total) }} งาน</small></h2>
						<dl class="m-pairs"><div v-for="p in parts" :key="p.key"><dt><i class="st-dot" :class="p.tone"></i>{{ p.label }}</dt><dd>{{ num(p.count) }}</dd></div></dl>
					</section>
					<section v-if="d.late_tasks.length">
						<h2 class="m-home-h st-between"><span>งานที่ช้า</span><small>{{ num(d.late_tasks.length) }} งาน</small></h2>
						<div class="m-rows"><div v-for="t in d.late_tasks.slice(0, late_limit)" :key="t.wbs" class="m-row m-todo"><Icon :name="t.critical ? 'flag' : 'alert'" :size="21" /><span><b>{{ t.item_name }}</b><small>{{ t.wbs }} · จริง {{ pct(t.actual_pct) }}% · แผน {{ pct(t.plan_pct) }}%</small></span><em class="m-status" :class="t.critical ? 'is-rose' : 'is-amber'">{{ t.delay_days > 0 ? `ช้า ${num(t.delay_days)} วัน` : t.status_label }}</em></div></div>
						<button v-if="d.late_tasks.length > late_limit" type="button" class="m-more" @click="late_limit += 20">ดูเพิ่มอีก {{ num(d.late_tasks.length - late_limit) }} งาน</button>
					</section>
					<section v-if="d.categories?.length" class="m-card"><h2>หมวดงาน</h2><div v-for="c in d.categories.slice(0, all_cats ? undefined : 6)" :key="c.wbs" class="st-cat"><div class="st-between"><span>{{ c.wbs }} {{ c.item_name }}</span><b>{{ pct(c.percent) }}%</b></div><div class="st-track"><BarFill tag="i" :value="c.percent" /></div></div><button v-if="d.categories.length > 6" type="button" class="m-more" @click="all_cats = !all_cats">{{ all_cats ? "ย่อ" : `ดูทั้งหมด ${d.categories.length} หมวด` }}</button></section>
				</template>
			</ListState>
		</div>
	</div>
</template>

<script setup>
import { computed, inject, ref } from "vue";
import BarFill from "../../shared/components/BarFill.vue";
import Icon from "../../shared/components/Icon.vue";
import SCurve from "../../shared/components/SCurve.vue";
import TopBar from "../../shared/components/TopBar.vue";
import ListState from "./ListState.vue";
import { boot, go, money, num, state, thai_date } from "../../shared/api.js";
import { TASK_TONE, pct } from "./work.js";

const reload_summary = inject("reload_summary");
const d = computed(() => state.summaries.pm);
const late_limit = ref(5);
const all_cats = ref(false);
function reload() {
	delete state.summary_failed.pm;
	reload_summary();
}
const variance_text = computed(() => {
	const v = d.value.progress.actual - d.value.progress.plan;
	return Math.abs(v) < 0.05 ? "ตรงตามแผน" : `${v > 0 ? "เร็วกว่า" : "ช้ากว่า"}แผน ${pct(Math.abs(v))}%`;
});
const overrun = computed(() => (d.value.schedule.handover_date ? 0 : d.value.schedule.overrun_days || 0));
const contract = computed(() => {
	const s = d.value.schedule;
	const left = s.remaining_days;
	return [["สิ้นสุดสัญญา", s.contract_finish ? thai_date(s.contract_finish, { year: true }) : "–"], s.handover_date ? ["ส่งมอบแล้ว", thai_date(s.handover_date, { year: true })] : ["เวลาที่เหลือ", left === null || left === undefined ? "–" : left < 0 ? `เลยมา ${num(-left)} วัน` : `${num(left)} วัน`]];
});
const values = computed(() => {
	const c = d.value.contract;
	return [["มูลค่าสัญญา", c.total_amount], ["ผลงานที่ทำได้", d.value.evm?.ev ?? (c.total_amount * d.value.progress.actual) / 100]];
});
const todo = computed(() => {
	const { vo, extensions, quality, materials, daily_reports, can_view_vo, can_view_eot } = d.value;
	return [
		{ label: `วัสดุต้องสั่งใน ${materials.days} วัน`, note: materials.late ? `เกินกำหนดแล้ว ${num(materials.late)} รายการ` : "ตามแผนวัสดุ", icon: "cart", value: materials.due + materials.late, tone: materials.late ? "is-rose" : "is-amber", run: () => go("resources") },
		{ label: "งานเพิ่ม-ลดรออนุมัติ", note: `อนุมัติแล้ว ${num(vo.approved)} · ร่าง ${num(vo.draft)}`, icon: "swap", value: vo.pending, tone: "is-amber", run: can_view_vo && (() => go("pm-docs", { tab: "vo" })) },
		{ label: "ขยายเวลารออนุมัติ", note: "EOT ที่ยื่นไปแล้ว", icon: "clock", value: extensions.pending_count, tone: "is-amber", run: can_view_eot && (() => go("pm-docs", { tab: "eot" })) },
		{ label: "รอตรวจงาน", note: "ใบขอตรวจงานที่ส่งแล้ว", icon: "search-check", value: quality.pending, tone: "is-blue", run: boot.can.inspection && (() => go("inspections")) },
		{ label: "รายงาน 7 วันล่าสุด", note: `เดือนนี้ ${num(daily_reports.this_month)} ฉบับ`, icon: "clipboard", value: daily_reports.last_7_days, tone: "is-green", run: boot.can.view_daily_report && (() => go("reports")) },
	];
});
const PARTS = [["done", "เสร็จแล้ว"], ["on_track", "ตามแผนหรือเร็วกว่า"], ["behind", "ช้ากว่าแผน"], ["not_started", "ควรเริ่มแล้ว"], ["overdue", "ควรเสร็จแล้ว"], ["not_due", "ยังไม่ถึงกำหนด"]];
const parts = computed(() => PARTS.map(([key, label]) => ({ key, label, tone: TASK_TONE[key], count: d.value.tasks.counts[key] || 0 })).filter((p) => p.count));
if (state.project && d.value) reload_summary();
</script>
