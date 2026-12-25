<!-- ดูรายงาน / คำขอ บนมือถือ m = ข้อมูลจาก ReportView.vue (ปุ่มและแผ่นต่างๆ อยู่ที่ไฟล์นั้น) -->
<template>
	<div class="m-page sf-page st-in">
		<div class="sf-dochead"><strong>{{ day }}</strong><span>{{ d.name }}</span><em class="m-status st-tag" :class="`is-${m.status.tone}`">{{ m.status.label }}</em></div>
		<div v-if="d.status === 'Rejected'" class="m-alert is-rose sf-flat"><Icon name="ban" :size="20" /><span><b>ไม่อนุมัติ</b><small>{{ d.rejection_reason }}</small></span></div>
		<div v-if="d.docstatus === 1 || !m.is_report" class="m-card sf-nums st-three">
			<span><b>+{{ m.pct(m.is_report ? d.today_progress : d.planned_progress) }}%</b>{{ m.is_report ? "วันนี้" : "จะเพิ่มขึ้น" }}</span>
			<span><b>{{ m.pct(m.is_report ? d.cumulative_progress : d.expected_progress) }}%</b>{{ m.is_report ? "สะสม" : "คาดว่าสะสม" }}</span>
			<span :class="{ 'is-late': m.variance < 0 }"><b :class="{ 'is-late': m.variance < 0 }">{{ m.pct(d.baseline_progress) }}%</b>แผน ({{ m.variance < 0 ? "ช้า" : "เร็ว" }} {{ m.pct(Math.abs(m.variance)) }})</span>
		</div>
		<div class="m-card sf-facts"><dl class="m-pairs"><div v-for="f in facts" :key="f[0]"><dt>{{ f[0] }}</dt><dd><button v-if="f[2]" type="button" class="st-link" @click="f[2]">{{ f[1] }}</button><template v-else>{{ f[1] }}</template></dd></div></dl></div>
		<section>
			<div class="m-home-h st-between"><h2>{{ m.is_report ? "งานที่ทำ" : "งานที่จะทำ" }}</h2><button v-if="m.setup.editable" type="button" class="st-link" @click="m.edit_step('items')">แก้ไข</button><small v-else>{{ d.items.length }} งาน</small></div>
			<article v-for="r in d.items" :key="r.wbs" class="m-card st-item">
				<div class="st-between"><span><h3>{{ r.item_name }}</h3><small class="st-mute">{{ [r.wbs, r.group_path].filter(Boolean).join(" · ") }}</small></span><span class="st-end st-big"><b>{{ r.boq_qty ? num(r.qty) : `${m.pct(r.percent)}%` }}</b><small class="st-mute">{{ r.boq_qty ? r.uom : "งานเหมา" }}</small></span></div>
				<div class="st-track" role="img" :aria-label="`ก่อนหน้า ${m.pct(r.previous_percent)}% วันนี้ ${m.pct(r.percent)}%`"><BarFill tag="i" :value="m.clamp(r.previous_percent)" /><BarFill :value="Math.min(m.clamp(r.percent), 100 - m.clamp(r.previous_percent))" /></div>
				<div class="st-between st-calc"><span>สะสม {{ m.pct(Number(r.previous_percent) + Number(r.percent)) }}%</span><b>วันนี้ +{{ m.pct(r.percent) }}%</b></div>
				<p v-if="r.location || r.remarks" class="st-text">{{ [r.location, r.remarks].filter(Boolean).join(" · ") }}</p>
				<div v-for="g in m.sub_works(r.wbs)" :key="g.key" class="st-subview">
					<b v-if="g.title">{{ g.title }}</b><small v-if="g.note" class="st-mute">{{ g.note }}</small>
					<div v-if="g.photos.length" class="ss-gallery"><button v-for="(p, i) in g.photos" :key="p.image" type="button" :aria-label="`ดูรูปที่ ${i + 1}`" @click="m.open_photo(g.photos, p, `${r.wbs} ${r.item_name}${g.title ? ` · ${g.title}` : ''}`)"><img :src="p.image" :alt="p.caption || 'รูปถ่ายงาน'" loading="lazy" /></button></div>
				</div>
			</article>
		</section>
		<section v-for="g in crews" :key="g.label">
			<div class="m-home-h st-between"><h2>{{ g.label }} {{ g.total }}</h2><button v-if="m.setup.editable" type="button" class="st-link" @click="m.edit_step('resources')">แก้ไข</button></div>
			<div class="m-card sf-facts"><dl v-if="g.rows.length" class="m-pairs"><div v-for="r in g.rows" :key="r[0]"><dt>{{ r[0] }}</dt><dd>{{ r[1] }}</dd></div></dl><p v-else class="st-mute">ไม่ได้ระบุ</p></div>
		</section>
		<section v-if="m.text_blocks.length">
			<div class="m-home-h st-between"><h2>{{ m.is_report ? "ปัญหาและหมายเหตุ" : "วัสดุและความปลอดภัย" }}</h2><button v-if="m.setup.editable" type="button" class="st-link" @click="m.edit_step('notes')">แก้ไข</button></div>
			<div class="m-card st-stack"><div v-for="b in m.text_blocks" :key="b.label"><small class="st-mute">{{ b.label }}</small><p class="st-text">{{ b.text }}</p></div></div>
		</section>
	</div>
</template>

<script setup>
import { computed } from "vue";
import BarFill from "../../shared/components/BarFill.vue";
import Icon from "../../shared/components/Icon.vue";
import { go, num } from "../../shared/api.js";
import { day_name } from "./work.js";

const props = defineProps({ m: { type: Object, required: true } });
const d = computed(() => props.m.doc);
const day = computed(() => `${day_name(d.value.date)} ${props.m.long_date(d.value.date)}`);
const facts = computed(() => {
	const m = props.m;
	const v = d.value;
	const request = v.daily_request && ["ตามคำขอ", v.daily_request, () => go("report-view", { kind: "drq", name: v.daily_request })];
	const list = m.is_report
		? [
				["ผู้ควบคุมงาน", v.supervisor_name || m.setup.owner_name],
				["สภาพอากาศ", v.weather || "ไม่ได้ระบุ"],
				v.weather_periods?.length && [`ช่วงที่${v.weather}`, v.weather_periods.map(m.weather_line).join(", ")],
				["ผลกระทบต่องาน", v.has_weather_impact ? `หยุดงาน ${num(v.weather_lost_hours)} ชม.${v.weather_impact ? ` ${v.weather_impact}` : ""}` : v.weather_impact || "ไม่มี"],
				request,
		  ]
		: [
				["ผู้ขออนุมัติ", v.requested_by || m.setup.owner_name],
				["เวลาทำงาน", `${v.start_time || "?"}–${v.end_time || "?"} น.`],
				["ผู้อนุมัติ", v.approver_name || v.approver || "ยังไม่ได้เลือก"],
				m.setup.report && ["รายงาน", m.setup.report, () => go("report-view", { kind: "dr", name: m.setup.report })],
		  ];
	return list.filter(Boolean);
});
const crews = computed(() => [
	{ label: "คน", total: `${props.m.labour_total} คน`, rows: d.value.labour.map((r) => [r.role, `${num(r.qty)} คน`]) },
	{ label: "เครื่องจักร", total: `${props.m.equipment_total} คัน`, rows: d.value.equipment.map((r) => [r.equipment, `${num(r.qty)} คัน${r.hours ? ` · ${num(r.hours)} ชม.` : ""}`]) },
]);
</script>
