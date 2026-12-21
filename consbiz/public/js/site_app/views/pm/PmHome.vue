<template>
	<div class="ss-pmh">
		<TopBar title="โครงการ" />

		<div v-if="!state.project" class="ss-content">
			<Empty
				icon="building"
				title="ยังไม่ได้เลือกโครงการ"
				text="เลือกโครงการที่ดูแลเพื่อเริ่มใช้งาน"
			>
				<button
					type="button"
					class="ss-btn ss-btn--primary"
					@click="$emit('pick-project')"
				>
					เลือกโครงการ
				</button>
			</Empty>
		</div>

		<div v-else class="ss-content ss-pmh-content">
			<header class="ss-pmh-intro">
				<h1 :title="project_name"><span>{{ project_name }}</span></h1>
				<div class="ss-pmh-meta">
					<b>{{ state.project.name }}</b>
					<span v-if="d">
						<Icon name="calendar" :size="14" />
						ข้อมูล ณ
						<time :datetime="d.date">{{ thai_date(d.date, { year: "full" }) }}</time>
					</span>
				</div>
			</header>

			<LoadError v-if="failed" @retry="retry" />
			<div v-else-if="!loaded" class="ss-plan ss-plan--loading">
				<span class="ss-sk ss-sk-number"></span>
				<span class="ss-sk ss-sk-line"></span>
			</div>
			<Empty
				v-else-if="!d"
				icon="layers"
				title="โครงการนี้ยังไม่มีแผนงาน"
				text="สร้างแผนงานก่อสร้าง (Construction Management) ของโครงการในระบบเต็มก่อน"
			/>
			<div v-else class="ss-pmh-board">
				<PmOverviewHero :summary="d" />

				<div class="ss-pmh-kpis" aria-label="ตัวชี้วัดโครงการ">
					<component
						:is="metric.view ? 'button' : 'article'"
						v-for="metric in metrics"
						:key="metric.key"
						:type="metric.view ? 'button' : undefined"
						class="ss-pmh-card ss-pmh-kpi"
						@click="metric.view && go(metric.view, metric.params)"
					>
						<span class="ss-pmh-heading">
							<span class="ss-pmh-kpi-label">{{ metric.label }}</span>
							<span class="ss-pmh-kpi-icon" :class="`tone-${metric.tone}`">
								<Icon :name="metric.icon" :size="16" />
							</span>
						</span>
						<span class="ss-pmh-kpi-number"
							>{{ number(metric.value) }} <small>{{ metric.unit }}</small></span
						>
						<span
							v-if="metric.key === 'vo' && d.show_values && d.vo.net_amount != null"
							class="ss-pmh-vo-amount"
							:class="{ 'is-negative': d.vo.net_amount < 0 }"
						>
							สุทธิ{{ d.vo.draft ? "รวมร่าง" : "" }}
							{{ signed_amount(d.vo.net_amount) }} บาท
						</span>
						<span v-if="metric.details?.length" class="ss-pmh-kpi-details">
							<span v-for="[label, value, unit] in metric.details" :key="label">
								{{ label }} <b>{{ number(value) }}</b
								>{{ unit ? ` ${unit}` : "" }}
							</span>
						</span>
					</component>
				</div>

				<div class="ss-pmh-charts" :class="{ 'has-curve': d.curve?.length > 1 }">
					<section v-if="d.curve?.length > 1" class="ss-pmh-card ss-pmh-curve">
						<SCurve :points="d.curve" :basis="d.progress.basis" fill overview />
					</section>

					<section class="ss-pmh-card ss-pmh-status">
						<div class="ss-pmh-heading">
							<h2>สถานะงาน</h2>
							<b class="ss-pmh-status-total"
								>{{ number(d.tasks.total) }} <small>งาน</small></b
							>
						</div>
						<div
							class="ss-pmh-stack"
							role="img"
							:aria-label="
								status_parts.map((p) => `${p.label} ${p.count}`).join(', ') ||
								'ยังไม่มีงาน'
							"
						>
							<span
								v-for="p in status_parts"
								:key="p.key"
								:class="`is-${p.key}`"
								:style="{ flexGrow: p.count }"
							></span>
						</div>
						<button
							v-for="p in status_parts"
							:key="p.key"
							type="button"
							class="ss-pmh-status-row"
							:class="`is-${p.key}`"
							@click="go('plan')"
						>
							<span><i></i>{{ p.label }}</span
							><b>{{ number(p.count) }}</b>
						</button>
					</section>
				</div>

				<PlanPanels :tasks="d.late_tasks" :categories="d.categories" overview />

				<div class="ss-pmh-links">
					<button type="button" class="ss-btn ss-btn--ghost" @click="go('pm-docs')">
						<Icon name="file" :size="15" /> เอกสารโครงการ
					</button>
					<a
						v-if="d.can_edit_plan"
						class="ss-btn ss-btn--ghost"
						:href="`/app/construction-gantt/${encodeURIComponent(
							d.construction_management
						)}`"
					>
						<Icon name="external" :size="15" /> แก้แผนงาน (ระบบเต็ม)
					</a>
				</div>
			</div>
		</div>
	</div>
</template>

<script setup>
import { computed, inject, onMounted } from "vue";
import Icon from "../../../shared/components/Icon.vue";
import Empty from "../../../shared/components/Empty.vue";
import LoadError from "../../../shared/components/LoadError.vue";
import TopBar from "../../../shared/components/TopBar.vue";
import PlanPanels from "../../../shared/components/PlanPanels.vue";
import SCurve from "../../../shared/components/SCurve.vue";
import PmOverviewHero from "./PmOverviewHero.vue";
import { boot, go, state, thai_date } from "../../../shared/api.js";

defineEmits(["pick-project"]);
const reload_summary = inject("reload_summary");
const loaded = computed(() => state.summaries.pm !== undefined);
const d = computed(() => state.summaries.pm);
const failed = computed(() => !d.value && state.summary_failed.pm);
function retry() {
	delete state.summary_failed.pm;
	reload_summary();
}
const project_name = computed(() => d.value?.project_name || state.project?.project_name || state.project?.name);

const number = (value) => (Number(value) || 0).toLocaleString("th-TH");
const signed_amount = (value) =>
	Number(value).toLocaleString("th-TH", {
		maximumFractionDigits: 2,
		signDisplay: "exceptZero",
	});

const metrics = computed(() => {
	const { daily_reports, vo, extensions, quality, materials, can_view_vo, can_view_eot } =
		d.value;
	return [
		{
			key: "daily",
			icon: "file",
			tone: "teal",
			label: "รายงานประจำวัน",
			value: daily_reports.total,
			unit: "ฉบับ",
			details: [
				["เดือนนี้", daily_reports.this_month],
				["7 วันล่าสุด", daily_reports.last_7_days],
			],
			view: boot.can.view_daily_report && "reports",
			params: { tab: "report" },
		},
		{
			key: "vo",
			icon: "gantt",
			tone: "blue",
			label: "งานเพิ่ม-ลด (VO)",
			value: vo.count,
			unit: "รายการ",
			details: [
				["อนุมัติแล้ว", vo.approved],
				["รออนุมัติ", vo.pending],
				["ร่าง", vo.draft],
			],
			view: can_view_vo && "pm-docs",
			params: { tab: "vo" },
		},
		{
			key: "eot",
			icon: "clock",
			tone: "amber",
			label: "ขอขยายเวลารออนุมัติ",
			value: extensions.pending_count,
			unit: "ฉบับ",
			view: can_view_eot && "pm-docs",
			params: { tab: "eot" },
		},
		{
			key: "inspection",
			icon: "search-check",
			tone: "teal",
			label: "รอตรวจงาน",
			value: quality.pending,
			unit: "รายการ",
			view: boot.can.inspection && "inspections",
		},
		{
			key: "materials",
			icon: "cart",
			tone: "amber",
			label: `วัสดุต้องสั่งใน ${materials.days} วัน`,
			value: materials.due + materials.late,
			unit: "รายการ",
			view: "resources",
			details: materials.late ? [["เกินกำหนด", materials.late, "รายการ"]] : [],
		},
	];
});

const STATUS_PARTS = [
	["done", "เสร็จแล้ว"],
	["on_track", "ตามแผนหรือเร็วกว่าแผน"],
	["behind", "ช้ากว่าแผน"],
	["not_started", "ควรเริ่มแล้ว"],
	["overdue", "ควรเสร็จแล้ว"],
	["not_due", "ยังไม่ถึงกำหนด"],
];
const status_parts = computed(() =>
	STATUS_PARTS.map(([key, label]) => ({
		key,
		label,
		count: d.value.tasks.counts[key] || 0,
	})).filter((part) => part.count)
);

onMounted(() => {
	if (state.project) reload_summary();
});
</script>
