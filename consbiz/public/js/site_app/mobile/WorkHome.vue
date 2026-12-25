<!-- ควบคุมงาน หน้าแรก (มือถือแบบใหม่): รายงานของวันนี้ → ทางลัด → เรื่องรอ → ต้องตาม → ความก้าวหน้า -->
<template>
	<div>
		<SiteTop title="ควบคุมงาน" />
		<div v-if="state.project" class="m-page m-body sf-page">
			<ListState :loading="!s" :ready="!!s" :failed="state.summary_failed.work" @retry="reload">
				<div v-if="!s.construction_management" class="m-empty"><i><Icon name="layers" :size="26" /></i><b>โครงการนี้ยังไม่มีแผนงาน</b><span class="st-mute">ให้ออฟฟิศสร้างแผนงานก่อสร้างก่อน</span></div>
				<template v-else>
					<section v-if="can.view_daily_report" class="m-hero">
						<span class="m-hero-label">{{ day_name(today()) }} {{ thai_date(today()) }}</span>
						<strong class="m-hero-value st-hero-text">{{ s.reports_sent_today ? "ส่งรายงานวันนี้แล้ว" : s.reports_today ? "รายงานวันนี้ยังเป็นร่าง" : "ยังไม่มีรายงานวันนี้" }}</strong>
						<p class="sf-hero-note">{{ s.report_drafts ? `มีร่างที่ยังไม่ได้ส่ง ${s.report_drafts} ใบ` : s.reports_sent_today ? "เรียบร้อย ไม่มีร่างค้าง" : "ส่งก่อนเลิกงาน" }}</p>
						<div class="m-hero-acts">
							<button v-if="s.last_draft && !today_draft" type="button" class="m-btn is-light" @click="go('report-view', { kind: 'dr', name: s.last_draft.name })">ร่าง {{ thai_date(s.last_draft.date) }}</button>
							<button v-if="today_draft && !s.reports_sent_today" type="button" class="m-btn is-act" @click="go('report-view', { kind: 'dr', name: s.last_draft.name })">เปิดร่างวันนี้</button>
							<button v-else-if="s.reports_sent_today || !can.daily_report" type="button" class="m-btn is-act" @click="go('reports')">ดูรายงาน</button>
							<button v-else type="button" class="m-btn is-act" @click="new_report()"><Icon name="pen" :size="19" />เขียนรายงาน</button>
						</div>
					</section>
					<div v-if="quick.length" class="m-card m-four is-modules"><button v-for="q in quick" :key="q.label" type="button" @click="q.run"><i><Icon :name="q.icon" :size="22" /></i>{{ q.label }}</button></div>
					<div v-if="tiles.length" class="m-card sf-nums st-two"><button v-for="t in tiles" :key="t.label" type="button" @click="t.run"><b :class="{ 'is-late': t.bad }">{{ t.value }}</b>{{ t.label }}<small v-if="t.note" class="is-late">{{ t.note }}</small></button></div>
					<section v-if="follow.length">
						<h2 class="m-home-h">ต้องตาม</h2>
						<div class="m-rows"><component :is="f.run ? 'button' : 'div'" v-for="f in follow" :key="f.key" :type="f.run ? 'button' : undefined" class="m-row m-todo" @click="f.run?.()"><Icon :name="f.icon" :size="21" /><span><b>{{ f.title }}</b><small>{{ f.note }}</small></span><em class="m-status" :class="f.tone">{{ f.tag }}</em></component></div>
					</section>
					<template v-if="s.progress">
						<section class="m-card">
							<h2>{{ variance_text }}<button v-if="can.view_plan !== false" type="button" class="st-link" @click="go('plan')">ดูแผนงาน</button></h2>
							<div class="st-track is-plan" role="img" :aria-label="`จริง ${pct(s.progress.actual)}% แผน ${pct(s.progress.plan)}%`"><BarFill :value="clamp(s.progress.plan)" /><BarFill tag="i" :value="clamp(s.progress.actual)" /></div>
							<dl class="m-pairs"><div v-for="f in facts" :key="f[0]"><dt>{{ f[0] }}</dt><dd>{{ f[1] }}</dd></div></dl>
						</section>
						<section v-if="s.curve?.length > 1" class="m-card"><h2>ความก้าวหน้ารายเดือน</h2><SCurve :points="s.curve" :basis="s.progress.basis" /></section>
						<section v-if="s.categories?.length" class="m-card"><h2>หมวดงาน</h2><div v-for="c in s.categories.slice(0, all_cats ? undefined : 6)" :key="c.wbs" class="st-cat"><div class="st-between"><span>{{ c.wbs }} {{ c.item_name }}</span><b>{{ pct(c.percent, 1) }}%</b></div><div class="st-track"><BarFill tag="i" :value="clamp(c.percent)" /></div></div><button v-if="s.categories.length > 6" type="button" class="m-more" @click="all_cats = !all_cats">{{ all_cats ? "ย่อ" : `ดูทั้งหมด ${s.categories.length} หมวด` }}</button></section>
					</template>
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
import ListState from "./ListState.vue";
import SiteTop from "./SiteTop.vue";
import { boot, go, state, thai_date, today } from "../../shared/api.js";
import { has_module } from "../../shared/mobile/home.js";
import { day_name, new_report, new_request, pct } from "./work.js";
import { days_from_today } from "./store.js";

const can = boot.can;
const reload = inject("reload_summary");
const s = computed(() => state.summaries.work);
const all_cats = ref(false);
const today_draft = computed(() => s.value?.last_draft && String(s.value.last_draft.date) === today());
const clamp = (v) => Math.max(0, Math.min(100, Number(v) || 0));
const quick = [
	can.daily_request && { label: "ขออนุมัติ", icon: "send", run: () => new_request() },
	can.create_inspection && { label: "ขอตรวจงาน", icon: "search-check", run: () => go("site-form", { kind: "inspection", name: "new" }) },
	can.concrete && { label: "เทคอนกรีต", icon: "truck", run: () => go("concrete-form") },
	has_module("rebar") && { label: "ตัดเหล็ก", icon: "list-ordered", run: () => go("rebar") },
].filter(Boolean);
const tiles = computed(() =>
	[
		can.view_daily_request && { label: "รออนุมัติ", value: s.value.requests_pending, run: () => go("reports", { tab: "request" }) },
		can.inspection && { label: "รอตรวจงาน", value: s.value.inspections_pending, note: s.value.inspections_failed ? `ไม่ผ่าน ${s.value.inspections_failed}` : "", run: () => go("inspections") },
		can.punch_list && { label: "Punch List ค้าง", value: s.value.punch_open, bad: s.value.punch_open > 0, run: () => go("inspections", { tab: "punch" }) },
	].filter(Boolean)
);
const follow = computed(() =>
	[
		...(s.value.requests_ready || []).map((r) => ({ key: r.name, icon: "clipboard-check", title: "คำขออนุมัติแล้ว รอทำรายงาน", note: `${r.name} · ${thai_date(r.date)}`, tag: `+${pct(r.planned_progress)}%`, tone: "is-blue", run: () => go("report-view", { kind: "drq", name: r.name }) })),
		...(s.value.late_tasks || []).map((t) => ({ key: t.wbs, icon: t.critical ? "flag" : "alert", title: t.item_name, note: `${t.wbs} · จริง ${pct(t.actual_pct, 1)}% · แผน ${pct(t.plan_pct, 1)}%`, tag: t.delay_days > 0 ? `ช้า ${t.delay_days} วัน` : "ต้องตาม", tone: t.critical ? "is-rose" : "is-amber" })),
	].slice(0, 6)
);
const variance_text = computed(() => {
	const v = s.value.progress.actual - s.value.progress.plan;
	return Math.abs(v) < 0.05 ? "ตรงตามแผน" : `${v > 0 ? "เร็วกว่า" : "ช้ากว่า"}แผน ${pct(Math.abs(v))}%`;
});
const facts = computed(() => {
	const p = s.value.progress;
	const days = p.finish_date ? days_from_today(p.finish_date) : null;
	return [["ผลงานจริง", `${pct(p.actual)}%`], ["ตามแผน", `${pct(p.plan)}%`], ["สิ้นสุดสัญญา", p.finish_date ? thai_date(p.finish_date, { year: true }) : "–"], ["เวลาที่เหลือ", days === null ? "–" : days < 0 ? `เลยมา ${-days} วัน` : `อีก ${days} วัน`]];
});
if (state.project && s.value) reload();
</script>
