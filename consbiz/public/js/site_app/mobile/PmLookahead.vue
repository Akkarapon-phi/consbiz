<!-- Look-ahead บนมือถือ: เลือกสัปดาห์ → แถวละงาน พร้อมช่องของแต่ละวัน m = ข้อมูลจาก views/pm/Lookahead.vue -->
<template>
	<div class="m-page">
		<ListState :loading="m.data === null && !m.failed" :ready="m.data !== null" :failed="m.failed" :empty="m.data === false" icon="layers" title="โครงการนี้ยังไม่มีแผนงาน" @retry="m.load">
			<div class="m-tabrow"><div class="m-tabs" role="tablist" aria-label="สัปดาห์"><button v-for="w in m.weeks" :key="w.start" type="button" role="tab" :aria-selected="m.shown_week === w.start" :class="{ 'is-active': m.shown_week === w.start }" @click="m.choose_week(w.start)">{{ w.label }}</button></div></div>
			<div class="m-list st-stack">
				<div class="st-lines"><div class="st-line"><span>ณ วันที่</span><DateInput :model-value="m.ref_date" label="ณ วันที่" @update:model-value="m.set_date" /></div></div>
				<div class="m-card sf-nums st-two"><span v-for="n in nums" :key="n[0]"><b :class="{ 'is-late': n[2] && n[1] }">{{ n[1] }}</b>{{ n[0] }}</span></div>
				<div class="st-week"><span v-for="d in m.week_days" :key="d.date" :class="{ 'is-now': d.date === String(m.data.today), 'is-holiday': d.holiday }"><small>{{ d.dow }}</small><b>{{ d.num }}</b></span></div>
				<div v-if="!m.groups.length" class="m-empty"><i><Icon name="check" :size="26" /></i><b>ไม่มีงานตามแผนในสัปดาห์นี้</b></div>
				<section v-for="g in m.groups" :key="g.wbs + g.label">
					<h2 class="m-home-h st-between"><span>{{ g.wbs }} {{ g.label }}</span><small>{{ g.tasks.length }} งาน</small></h2>
					<div class="m-rows"><div v-for="t in g.tasks" :key="t.name" class="m-row">
						<div class="st-between"><b>{{ t.item_name }}</b><em class="m-status" :class="TASK_TONE[t.status]">{{ t.status_label }}</em></div>
						<small class="st-mute"><Icon v-if="t.critical" name="flag" :size="12" class="is-late" /> {{ t.wbs }} · {{ thai_date(t.start_date) }} – {{ thai_date(t.end_date) }} · ทำแล้ว {{ m.pct(t.actual_pct) }}%</small>
						<div class="st-boxes" role="img" :aria-label="m.cells(t).map((c) => c.title).filter(Boolean).join(', ') || 'ไม่มีแผนในสัปดาห์นี้'"><span v-for="c in m.cells(t)" :key="c.date" class="ss-la-box" :class="c.state && `is-${c.state}`"></span></div>
						<small v-if="t.resources?.length" class="st-mute st-one">{{ t.resources.join(" · ") }}</small>
						<small v-for="ir in t.inspections" :key="ir.name" class="st-mute">{{ ir.name }} {{ ir.result === "Failed" ? "ไม่ผ่าน" : "รอตรวจ" }}</small>
					</div></div>
				</section>
				<p class="sf-key"><span v-for="(label, key) in m.DAY_STATES" :key="key"><i class="ss-la-box" :class="`is-${key}`"></i>{{ label }}</span></p>
			</div>
		</ListState>
	</div>
</template>

<script setup>
import { computed } from "vue";
import DateInput from "../../shared/components/DateInput.vue";
import Icon from "../../shared/components/Icon.vue";
import ListState from "./ListState.vue";
import { thai_date } from "../../shared/api.js";
import { TASK_TONE } from "./work.js";

const props = defineProps({ m: { type: Object, required: true } });
const nums = computed(() => [["งาน", props.m.summary.total], ["ช้ากว่าแผน", props.m.summary.late], ["เลยกำหนด", props.m.summary.overdue, 1], ["วิกฤต", props.m.summary.critical, 1]]);
</script>
