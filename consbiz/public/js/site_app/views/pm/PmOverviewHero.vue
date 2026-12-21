<template>
	<section class="ss-pmh-hero" aria-label="ความคืบหน้าและกำหนดการสัญญา">
		<div class="ss-pmh-progress">
			<div class="ss-pmh-heading">
				<h2>ความคืบหน้ารวม</h2>
				<span
					class="ss-pmh-chip"
					:class="{ 'is-late': variance < 0, 'is-ahead': variance > 0 }"
				>
					{{ variance < 0 ? "ช้ากว่าแผน" : variance > 0 ? "เร็วกว่าแผน" : "ตามแผน" }}
					{{ variance ? `${number(Math.abs(variance))} จุด` : "" }}
				</span>
			</div>
			<div class="ss-pmh-progress-inner">
				<div class="ss-pmh-ring">
					<svg viewBox="0 0 120 120" aria-hidden="true">
						<circle cx="60" cy="60" r="53" />
						<circle
							v-if="summary.progress.actual > 0"
							cx="60"
							cy="60"
							r="53"
							pathLength="100"
							:stroke-dasharray="`${clamp(summary.progress.actual)} 100`"
							transform="rotate(-90 60 60)"
						/>
					</svg>
					<div>
						<b>{{ number(summary.progress.actual) }}<small>%</small></b>
						<p>งานเสร็จ</p>
					</div>
				</div>
				<div class="ss-pmh-bars">
					<div v-for="bar in bars" :key="bar.label">
						<div class="ss-pmh-bar-label">
							<span>{{ bar.label }}</span>
							<b>{{ bar.value === null ? "–" : `${number(bar.value)}%` }}</b>
						</div>
						<div class="ss-pmh-track" aria-hidden="true">
							<span :style="{ width: `${clamp(bar.value)}%` }"></span>
						</div>
					</div>
				</div>
			</div>
			<dl v-if="summary.show_values" class="ss-pmh-money">
				<dt>มูลค่าสัญญาและผลงาน (บาท)</dt>
				<dd>
					ทำได้ <strong>{{ baht(earned) }}</strong> จาก
					<b>{{ baht(summary.contract.total_amount) }}</b>
				</dd>
			</dl>
		</div>

		<div class="ss-pmh-schedule">
			<div class="ss-pmh-heading">
				<h2>กำหนดการสัญญา</h2>
				<span v-if="has_forecast" class="ss-pmh-chip" :class="{ 'is-late': overrun > 0 }">
					<Icon :name="overrun ? 'alert' : 'check'" :size="13" />
					{{ overrun ? `คาดว่าเกิน ${number(overrun)} วัน` : "คาดว่าอยู่ในกำหนด" }}
				</span>
			</div>
			<div class="ss-pmh-contract-figure">
				<div v-if="timeline" class="ss-pmh-contract-line" aria-hidden="true">
					<span
						v-if="overrun && timeline.forecast > timeline.end"
						class="ss-pmh-overrun"
						:style="{ left: `${timeline.end}%`, right: `${100 - timeline.forecast}%` }"
					></span>
					<i
						v-for="point in milestones.filter((point) => point.date)"
						:key="point.key"
						class="ss-pmh-marker"
						:class="`is-${point.key}`"
						:style="{ left: `${timeline[point.key]}%` }"
					></i>
					<span
						class="ss-pmh-today"
						:style="{ '--ss-pmh-today-at': `${timeline.today}%` }"
						>วันนี้</span
					>
				</div>
				<dl class="ss-pmh-milestones">
					<div v-for="point in milestones" :key="point.key">
						<dt>
							<i
								class="ss-pmh-marker"
								:class="`is-${point.key}`"
								aria-hidden="true"
							></i
							>{{ point.label }}
						</dt>
						<dd :class="{ 'is-late': point.key === 'forecast' && overrun }">
							<time v-if="point.date" :datetime="point.date">{{
								full_date(point.date)
							}}</time>
							<span v-else>–</span>
						</dd>
					</div>
				</dl>
			</div>
			<dl class="ss-pmh-contract-stats">
				<div class="ss-pmh-contract-window">
					<dt>ระยะเวลาสัญญา</dt>
					<dd>
						{{ days(duration) }}
						<small v-if="duration !== null"
							>{{ full_date(schedule.start_date) }} –
							{{ full_date(schedule.contract_finish) }}</small
						>
						<small v-if="schedule.extension_days"
							>ขยาย {{ days(schedule.extension_days) }}</small
						>
					</dd>
				</div>
				<div>
					<dt>ผ่านไป</dt>
					<dd>{{ days(elapsed) }}</dd>
				</div>
				<div :class="{ 'is-late': schedule.days_past_finish > 0 }">
					<dt>เหลือ</dt>
					<dd>
						{{ days(remaining) }}
						<small v-if="schedule.days_past_finish" class="ss-pmh-past-finish">
							เกินกำหนด {{ days(schedule.days_past_finish) }}
						</small>
					</dd>
				</div>
			</dl>
			<div
				v-if="summary.show_values && (schedule.penalty > 0 || schedule.warning)"
				class="ss-pmh-penalty"
			>
				<Icon name="alert" :size="15" />
				<span
					>ค่าปรับคาดการณ์ {{ baht(schedule.penalty) }} ·
					{{
						schedule.warning || `${number(schedule.penalty_percent)}% ของมูลค่าสัญญา`
					}}</span
				>
			</div>
		</div>
	</section>
</template>

<script setup>
import { computed } from "vue";
import Icon from "../../../shared/components/Icon.vue";
import { thai_date } from "../../../shared/api.js";

const props = defineProps({ summary: { type: Object, required: true } });
const schedule = computed(() => props.summary.schedule);
const number = (value) => Number(value).toLocaleString("th-TH", { maximumFractionDigits: 1 });
const baht = (value) =>
	`${(Number(value) || 0).toLocaleString("th-TH", { maximumFractionDigits: 2 })} บาท`;
const clamp = (value) => Math.max(0, Math.min(100, value));
const full_date = (value) => thai_date(value, { year: "full" });
const days = (value) => (value === null ? "–" : `${number(Math.abs(value))} วัน`);
const day = (value) => (value ? Date.parse(value) / 86400000 : null);

const as_of = computed(() => day(props.summary.date));
const start = computed(() => day(schedule.value.start_date));
const end = computed(() => day(schedule.value.contract_finish));
const forecast_date = computed(
	() => schedule.value.handover_date || schedule.value.forecast_finish
);
const forecast = computed(() => day(forecast_date.value));
const duration = computed(() => schedule.value.duration_days);
const elapsed = computed(() => schedule.value.elapsed_days);
const remaining = computed(() => schedule.value.remaining_days);
const has_forecast = computed(() => end.value !== null && forecast.value !== null);
const overrun = computed(() => schedule.value.overrun_days || 0);
const variance = computed(
	() => +(props.summary.progress.actual - props.summary.progress.plan).toFixed(1)
);
const earned = computed(
	() =>
		props.summary.evm?.ev ??
		(props.summary.contract.total_amount * props.summary.progress.actual) / 100
);
const bars = computed(() => [
	{ label: "ตามแผน", value: props.summary.progress.plan },
	{
		label: "เวลาผ่านไป",
		value: schedule.value.elapsed_percent,
	},
]);
const milestones = computed(() => [
	{ key: "start", label: "เริ่มสัญญา", date: schedule.value.start_date },
	{ key: "end", label: "สิ้นสุดสัญญา", date: schedule.value.contract_finish },
	{
		key: "forecast",
		label: schedule.value.handover_date ? "ส่งมอบแล้ว" : "คาดว่าเสร็จ",
		date: forecast_date.value,
	},
]);
const timeline = computed(() => {
	if (duration.value === null) return null;
	const dates = [start.value, end.value, as_of.value];
	if (forecast.value !== null) dates.push(forecast.value);
	const min = Math.min(...dates);
	const span = Math.max(1, Math.max(...dates) - min);
	const position = (date) => ((date - min) * 100) / span;
	return {
		start: position(start.value),
		end: position(end.value),
		forecast: forecast.value === null ? null : position(forecast.value),
		today: position(as_of.value),
	};
});
</script>

<style scoped>
.ss-pmh-past-finish {
	display: block;
	font-size: var(--ss-fs-sm);
	font-weight: 500;
}
</style>
