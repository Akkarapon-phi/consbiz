<!-- เขียนรายงาน / ขออนุมัติ บนมือถือ: หน้าเดียวจบ หัวข้อเป็นคำถาม แถบล่าง = สรุปที่คิดได้ + บันทึกร่าง / ส่ง (เปิดแผ่นตรวจก่อนส่งทุกครั้ง)
     m = ข้อมูลและคำสั่งจาก ReportForm.vue -->
<template>
	<div class="m-page m-body sf-page">
		<Skeleton v-if="!d" :rows="5" />
		<template v-else>
			<div v-if="d.status === 'Rejected'" class="m-alert is-rose sf-flat"><Icon name="ban" :size="20" /><span><b>ไม่อนุมัติ: แก้แล้วส่งใหม่</b><small>{{ d.rejection_reason }}</small></span></div>
			<div v-if="m.same_day.length" class="m-alert is-gray sf-flat"><Icon name="info" :size="20" /><span><b>วันนี้มีเอกสารแล้ว {{ m.same_day.length }} ฉบับ</b><small>{{ m.same_day.map((x) => `${x.name} (${x.owner_name})`).join(", ") }} แบ่งกันลงได้</small></span></div>
			<div v-if="d.daily_request" class="m-alert is-gray sf-flat"><Icon name="clipboard-check" :size="20" /><span><b>ทำตามคำขอ {{ d.daily_request }}</b></span></div>

			<section id="wr-general" class="st-jump">
				<h2 class="m-home-h">วันไหน</h2>
				<div class="st-lines">
					<div class="st-line"><span>วันที่</span><DateInput v-model="d.date" label="วันที่" @change="m.date_changed" /></div>
					<label v-if="m.is_report"><span>ผู้ควบคุมงาน</span><input v-model="d.supervisor_name" placeholder="ชื่อผู้ลงนาม" autocomplete="off" /></label>
					<label v-else><span>ผู้ขออนุมัติ</span><input v-model="d.requested_by" placeholder="ชื่อผู้ลงนาม" autocomplete="off" /></label>
				</div>
			</section>

			<section v-if="m.is_report">
				<h2 class="m-home-h">อากาศเป็นอย่างไร</h2>
				<div class="st-weather" role="group"><button v-for="w in m.setup.weather_options" :key="w" type="button" :aria-pressed="d.weather === w" @click="m.pick_weather(w)"><Icon :name="m.weather_icon(w)" :size="24" />{{ w }}</button></div>
				<div v-if="m.is_rainy" class="m-card st-gap">
					<h3 class="st-sub">{{ d.weather }}ช่วงไหน</h3>
					<div v-for="(w, i) in d.weather_periods" :key="i" class="st-period"><TimeInput v-model="w.start_time" label="เวลาเริ่ม" placeholder="เริ่ม" /><span>–</span><TimeInput v-model="w.end_time" label="เวลาจบ" placeholder="จบ" /><button type="button" class="ss-icon-btn" aria-label="ลบช่วงนี้" @click="d.weather_periods.splice(i, 1)"><Icon name="x" :size="18" /></button></div>
					<button type="button" class="st-link" @click="m.add_weather_period">+ เพิ่มช่วงเวลา</button>
				</div>
				<button type="button" class="sf-switch ss-toggle" :class="{ 'is-on': d.has_weather_impact }" role="switch" :aria-checked="!!d.has_weather_impact" @click="d.has_weather_impact = d.has_weather_impact ? 0 : 1"><span>อากาศทำให้งานหยุด</span><span class="ss-toggle-track"><span></span></span></button>
				<div v-if="d.has_weather_impact" class="st-lines st-gap">
					<label><span>หยุดกี่ ชม. *</span><input v-model.number="d.weather_lost_hours" type="number" inputmode="decimal" min="0" max="24" step="0.25" placeholder="เช่น 2.5" /></label>
					<label><span>รายละเอียด</span><input v-model="d.weather_impact" placeholder="เช่น หยุดเทคอนกรีต" autocomplete="off" /></label>
				</div>
				<p v-if="m.show_errors && d.has_weather_impact && !(d.weather_lost_hours > 0)" class="is-late st-warn">ใส่จำนวนชั่วโมงที่หยุดงาน</p>
			</section>
			<section v-else>
				<h2 class="m-home-h">ทำงานเวลาไหน</h2>
				<div class="st-lines">
					<div class="st-line"><span>เริ่มงาน</span><TimeInput v-model="d.start_time" label="เริ่มงาน" clearable /></div>
					<div class="st-line"><span>เลิกงาน</span><TimeInput v-model="d.end_time" label="เลิกงาน" clearable /></div>
					<Picker v-model="d.approver" label="ผู้อนุมัติ" placeholder="เลือก" :options="m.approver_options" />
				</div>
				<p v-if="m.show_errors && !d.approver" class="is-late st-warn">เลือกผู้อนุมัติก่อนส่ง</p>
			</section>

			<section id="wr-items" class="st-jump">
				<div class="m-home-h st-between"><h2>{{ m.is_report ? "วันนี้ทำอะไรไปบ้าง" : "จะทำอะไรบ้าง" }} *</h2><button v-if="m.planned_to_add.length" type="button" class="st-pill" @click="m.add_planned">ตามแผน {{ m.planned_to_add.length }} งาน</button></div>
				<p v-if="m.show_errors && !d.items.length" class="is-late st-warn">เลือกอย่างน้อย 1 งาน</p>
				<article v-for="(r, i) in d.items" :id="`wr-task-${i}`" :key="r.wbs" class="m-card st-item st-jump">
					<div class="st-between"><h3>{{ m.task_of(r).item_name || r.item_name }}</h3><button type="button" class="ss-icon-btn st-clear" :aria-label="`เอา ${r.wbs} ออก`" @click="drop(r)"><Icon name="trash" :size="18" /></button></div>
					<small class="st-mute">{{ [r.wbs, m.task_of(r).group_path || r.group_path].filter(Boolean).join(" · ") }}</small>
					<div class="st-ctl"><QtyBox v-if="m.is_qty(r)" v-model="r.qty" :step="m.qty_step(r)" :label="`ปริมาณ ${r.wbs}`" /><QtyBox v-else v-model="r.percent" :step="5" :label="`เปอร์เซ็นต์ ${r.wbs}`" /><span class="st-unit">{{ m.is_qty(r) ? m.task_of(r).uom || "หน่วย" : "%" }}</span><button type="button" class="st-all" @click="m.fill_rest(r)">ครบ</button></div>
					<div class="st-track" :class="{ 'is-over': over(r) }" role="img" :aria-label="`ทำแล้ว ${m.pct(m.prev_pct(r))}% วันนี้ ${m.pct(m.row_percent(r))}%`"><BarFill tag="i" :value="clamp(m.prev_pct(r))" /><BarFill :value="Math.max(0, Math.min(m.row_percent(r), 100 - m.prev_pct(r)))" /></div>
					<div class="st-between st-calc"><span>ทำแล้ว {{ m.pct(m.prev_pct(r)) }}% · เหลือ {{ m.is_qty(r) ? `${num(m.remaining(r))} ${m.task_of(r).uom || ""}` : `${m.pct(100 - m.prev_pct(r))}%` }}</span><b>+{{ m.pct3(m.row_percent(r)) }}%</b></div>
					<p v-if="over(r) || (m.show_errors && m.row_error(r))" class="is-late st-warn" role="status">{{ m.row_error(r) }}</p>
					<input v-model="r.remarks" class="ss-input st-gap" :aria-label="`หมายเหตุ ${r.wbs}`" placeholder="หมายเหตุของงานนี้" />
					<SubWorks class="st-gap" :details="d.details" :photos="m.is_report ? d.photos : null" :wbs="r.wbs" :suggestions="m.detail_names" />
					<button v-if="i < d.items.length - 1" type="button" class="st-next" @click="next(i)"><span class="st-one">งานถัดไป: {{ m.task_of(d.items[i + 1]).item_name || d.items[i + 1].wbs }}</span><Icon name="chevron-down" :size="16" /></button>
				</article>
				<button type="button" class="sf-add st-gap" @click="m.pick_tasks"><Icon name="plus" :size="20" /><span>เลือกงานจากแผน</span></button>
			</section>

			<section id="wr-resources" class="st-jump">
				<h2 class="m-home-h st-between"><span>{{ m.is_report ? "มากี่คน" : "ใช้กี่คน" }}</span><small>{{ m.labour_total }} คน</small></h2>
				<div v-if="m.is_report" class="st-two-btn st-pulls"><button type="button" class="ss-btn ss-btn--soft" :disabled="m.pulling" @click="m.copy_crew"><Icon name="history" :size="18" />จำนวนของวันก่อน</button><button v-if="boot.can?.view_labour" type="button" class="ss-btn ss-btn--soft" :disabled="m.pulling" @click="m.pull_labour"><Icon name="clock" :size="18" />จากลงเวลา</button></div>
				<div class="m-rows"><div v-for="r in d.labour" :key="r.role" class="m-row st-res"><b>{{ r.role }}</b><QtyBox v-model="r.qty" :label="`จำนวน ${r.role}`" /><button type="button" class="ss-icon-btn st-clear" :aria-label="`ลบ ${r.role}`" @click="d.labour = d.labour.filter((x) => x !== r)"><Icon name="x" :size="17" /></button></div></div>
				<div class="st-lines st-gap"><Picker :model-value="null" label="เพิ่มตำแหน่ง" placeholder="เลือก หรือพิมพ์ชื่อใหม่" :options="m.labour_options" allow_text @select="(o) => m.add_role(o.value)" /></div>
			</section>
			<section>
				<h2 class="m-home-h st-between"><span>เครื่องจักร</span><small>{{ m.equipment_total }} คัน</small></h2>
				<div class="m-rows"><div v-for="r in d.equipment" :key="r.equipment" class="m-row st-res"><b>{{ r.equipment }}</b><QtyBox v-model="r.qty" :label="`จำนวน ${r.equipment}`" /><button type="button" class="ss-icon-btn st-clear" :aria-label="`ลบ ${r.equipment}`" @click="d.equipment = d.equipment.filter((x) => x !== r)"><Icon name="x" :size="17" /></button><label v-if="r.qty" class="st-hours"><span>ใช้งานกี่ชั่วโมง</span><input v-model.number="r.hours" type="number" inputmode="decimal" min="0" placeholder="0" />ชม.</label></div></div>
				<div class="st-lines st-gap"><Picker :model-value="null" label="เพิ่มเครื่องจักร" placeholder="เลือก หรือพิมพ์ชื่อใหม่" :options="m.equipment_options" allow_text @select="(o) => m.add_equipment(o.value)" /></div>
			</section>

			<section id="wr-notes" class="st-jump st-stack">
				<h2 class="m-home-h">{{ m.is_report ? "มีปัญหาอะไรไหม" : "ต้องเตรียมอะไร" }}</h2>
				<label v-if="m.is_report" class="ss-field"><span class="ss-field-label">ปัญหา / อุปสรรค</span><textarea v-model="d.problems" class="ss-input" rows="2" placeholder="เช่น วัสดุมาส่งช้า เครื่องจักรเสีย"></textarea></label>
				<template v-else>
					<label class="ss-field"><span class="ss-field-label">วัสดุที่ต้องใช้ / ต้องเตรียม</span><textarea v-model="d.materials" class="ss-input" rows="2" placeholder="เช่น คอนกรีต 240 ksc 12 ม³ เข้า 9:00 น."></textarea></label>
					<label class="ss-field"><span class="ss-field-label">มาตรการความปลอดภัย</span><textarea v-model="d.safety_measures" class="ss-input" rows="2" placeholder="เช่น งานบนที่สูง ใช้ Full body harness"></textarea></label>
				</template>
				<label class="ss-field"><span class="ss-field-label">หมายเหตุ</span><textarea v-model="d.remarks" class="ss-input" rows="2"></textarea></label>
			</section>
		</template>

		<Teleport to="#ss-layer">
			<div v-if="d" class="ss-bottom-bar ss-form-bar st-bar">
				<div class="st-between"><span role="status">{{ d.items.length }} งาน · {{ m.labour_total }} คน{{ m.is_report ? ` · ${photos} รูป` : "" }}</span><b>+{{ m.pct3(m.project_percent) }}%</b></div>
				<div class="st-two-btn"><button type="button" class="ss-btn" :class="can_send ? 'ss-btn--soft' : 'ss-btn--primary'" :disabled="m.saving" @click="m.save(0)">บันทึกร่าง</button><button v-if="can_send" type="button" class="ss-btn ss-btn--primary" :disabled="m.saving" @click="m.check(1) && (checking = true)">{{ m.is_report ? "ส่งรายงาน" : "ส่งขออนุมัติ" }}</button></div>
			</div>
		</Teleport>
		<Sheet :open="checking" :title="m.is_report ? 'ตรวจก่อนส่งรายงาน' : 'ตรวจก่อนส่งขออนุมัติ'" :subtitle="m.is_report ? 'ส่งแล้วแก้ในแอปไม่ได้' : `ส่งถึง ${approver}`" @close="checking = false">
			<div v-if="d" class="st-check">
				<dl class="m-pairs"><div v-for="f in facts" :key="f[0]"><dt>{{ f[0] }}</dt><dd :class="{ 'is-late': f[2] }">{{ f[1] }}</dd></div></dl>
				<div class="m-rows"><div v-for="r in d.items" :key="r.wbs" class="m-row m-todo"><span><b>{{ m.task_of(r).item_name || r.item_name }}</b><small>+{{ m.pct3(m.row_percent(r)) }}% ของงาน</small></span><span class="st-end st-big"><b>{{ num(m.is_qty(r) ? r.qty : r.percent) }}</b><small>{{ m.is_qty(r) ? m.task_of(r).uom : "%" }}</small></span></div></div>
			</div>
			<template #footer><div class="st-two-btn"><button type="button" class="ss-btn ss-btn--soft" @click="checking = false">กลับไปแก้</button><button type="button" class="ss-btn ss-btn--primary" :disabled="m.saving" @click="send"><span v-if="m.saving" class="ss-spinner"></span>{{ m.is_report ? "ส่งรายงาน" : "ส่งขออนุมัติ" }}</button></div></template>
		</Sheet>
	</div>
</template>

<script setup>
import { computed, nextTick, ref, watch } from "vue";
import DateInput from "../../shared/components/DateInput.vue";
import BarFill from "../../shared/components/BarFill.vue";
import Icon from "../../shared/components/Icon.vue";
import Picker from "../../shared/components/Picker.vue";
import Sheet from "../../shared/components/Sheet.vue";
import Skeleton from "../../shared/components/Skeleton.vue";
import SubWorks from "../../shared/components/SubWorks.vue";
import TimeInput from "../../shared/components/TimeInput.vue";
import QtyBox from "./QtyBox.vue";
import { ask, boot, num, thai_date } from "../../shared/api.js";

const props = defineProps({ m: { type: Object, required: true } });
const checking = ref(false);
const d = computed(() => props.m.doc);
const clamp = (v) => Math.max(0, Math.min(100, Number(v) || 0));
// เกิน 100% บอกทันทีที่พิมพ์ ส่วน "ยังไม่ใส่จำนวน" รอจนกดบันทึก
const over = (r) => props.m.prev_pct(r) + props.m.row_percent(r) > 100.005;
const photos = computed(() => (d.value.photos || []).length);
// รายงาน = คนที่ยืนยันได้ คำขอ = ทุกคนที่กรอกได้ (ผู้อนุมัติตรวจอีกชั้น)
const can_send = computed(() => !props.m.is_report || props.m.setup?.can_submit);
const approver = computed(() => props.m.approver_options.find((a) => a.value === d.value?.approver)?.label || d.value?.approver);
const facts = computed(() => {
	const m = props.m;
	const v = d.value;
	const crew = `${m.labour_total} คน / ${m.equipment_total} คัน`;
	if (!m.is_report) return [["วันที่", thai_date(v.date, { year: true })], ["เวลา", `${v.start_time || "?"}–${v.end_time || "?"} น.`], ["คน / เครื่องจักร", crew], ["ผลงานที่คาด", `+${m.pct3(m.project_percent)}%`]];
	return [
		["วันที่", thai_date(v.date, { year: true })],
		["อากาศ", [v.weather || "ยังไม่ระบุ", v.has_weather_impact && `หยุด ${num(v.weather_lost_hours)} ชม.`].filter(Boolean).join(" · "), !v.weather],
		["คน / เครื่องจักร", m.labour_total ? crew : `ยังไม่ใส่จำนวนคน`, !m.labour_total],
		["รูป", photos.value ? `${photos.value} รูป` : "ยังไม่มีรูป", !photos.value],
		["ปัญหา", v.problems || "ไม่มี"],
		["ผลงานวันนี้", `+${m.pct3(m.project_percent)}%`],
	];
});

async function drop(r) {
	const filled = Number(r.qty) || Number(r.percent) || (d.value.photos || []).some((p) => p.wbs === r.wbs);
	if (filled && !(await ask("จำนวนและรูปของงานนี้จะหายไป", { title: "เอางานนี้ออก?", ok: "เอาออก", danger: true }))) return;
	props.m.remove_row(r);
}
function next(i) {
	const card = document.getElementById(`wr-task-${i + 1}`);
	card?.scrollIntoView({ behavior: "smooth" });
	card?.querySelector("input")?.focus({ preventScroll: true });
}
async function send() {
	await props.m.save(1);
	checking.value = false;
}
// ปุ่มแก้ไขของแต่ละหัวข้อในหน้าดู (?step=) เปิดแล้วเลื่อนไปที่หัวข้อนั้น
watch(d, (v, old) => v && !old && props.m.step && nextTick(() => setTimeout(() => document.getElementById(`wr-${props.m.step}`)?.scrollIntoView(), 350)), { immediate: true });
</script>
