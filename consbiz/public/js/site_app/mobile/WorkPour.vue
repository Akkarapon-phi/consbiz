<!-- ใบเทคอนกรีตบนมือถือ: เทอะไร ที่ไหน → ตั๋วรถทีละคัน ใบที่บันทึกแล้วย่อหัวเป็นการ์ดเดียว (แตะเพื่อแก้) m = ข้อมูลจาก ConcreteForm.vue -->
<template>
	<div class="m-page sf-page st-in">
		<button v-if="d.name && !m.head_open" type="button" class="m-card st-between st-headcard" :disabled="m.readonly" @click="m.head_open = true"><span><b>{{ [d.wbs, d.task_name].filter(Boolean).join(" ") || "ยังไม่เลือกงาน" }}</b><small>{{ [thai_date(d.date, { year: true }), d.location].filter(Boolean).join(" · ") }}</small><small>{{ [d.concrete_item_name, d.supplier_name, d.employer_supplied && "ผู้ว่าจ้างจัดหา"].filter(Boolean).join(" · ") }}</small></span><Icon v-if="!m.readonly" name="pen" :size="19" /></button>
		<section v-else>
			<h2 class="m-home-h">เทอะไร ที่ไหน</h2>
			<div class="st-lines">
				<Picker v-model="d.wbs" label="งาน *" placeholder="เลือกงานจากแผน" :options="m.setup.wbs" :display_value="d.wbs ? [d.wbs, d.task_name].filter(Boolean).join(' ').replace(`${d.wbs} ${d.wbs}`, d.wbs) : ''" @select="(o) => (d.task_name = o.label)" />
				<label><span>ตำแหน่ง</span><input v-model="d.location" placeholder="เช่น ฐานราก F3" autocomplete="off" /></label>
				<div class="st-line"><span>วันที่เท *</span><DateInput v-model="d.date" label="วันที่เท" /></div>
				<Picker v-model="d.concrete_item" label="คอนกรีต *" placeholder="เลือกชนิด" :options="m.setup.items" :remote_fn="m.search_concrete" :display_value="d.concrete_item_name" empty_text="ไม่พบคอนกรีตในกลุ่ม Item “คอนกรีตผสมเสร็จ”" @select="(o) => (d.concrete_item_name = o.label)" />
				<Picker v-model="d.supplier" label="ผู้ขาย" placeholder="แพลนท์" :options="m.setup.suppliers" remote="Supplier" :display_value="d.supplier_name" clearable create_label="ผู้ขาย" @select="(o) => (d.supplier_name = o.label)" @create="m.open_new_supplier" />
				<label><span>แผน (คิว)</span><input v-model.number="d.planned_qty" type="number" inputmode="decimal" min="0" placeholder="ไม่บังคับ" /></label>
			</div>
			<button type="button" class="sf-switch ss-toggle" :class="{ 'is-on': d.employer_supplied }" role="switch" :aria-checked="!!d.employer_supplied" @click="d.employer_supplied = d.employer_supplied ? 0 : 1"><span>ผู้ว่าจ้างจัดหา<small>ใช้กับตั๋วที่เพิ่มใหม่</small></span><span class="ss-toggle-track"><span></span></span></button>
		</section>
		<section>
			<h2 class="m-home-h st-between"><span>ตั๋วรถ</span><small>{{ d.tickets.length }} คัน · {{ num(m.total) }} คิว{{ m.employer_total ? ` · ผู้ว่าจ้าง ${num(m.employer_total)}` : "" }}</small></h2>
			<div v-if="Number(d.planned_qty) > 0" class="m-card st-gauge"><div class="st-track" :class="{ 'is-over': m.total > d.planned_qty }"><BarFill tag="i" :value="Math.min(100, m.plan_pct)" /></div><div class="st-between st-calc"><span>{{ m.plan_pct }}% ของแผน {{ num(d.planned_qty) }} คิว</span><b :class="{ 'is-late': m.total > d.planned_qty }">{{ m.total > d.planned_qty ? "เกิน" : "เหลือ" }} {{ num(Math.abs(d.planned_qty - m.total)) }} คิว</b></div></div>
			<div v-if="d.tickets.length" class="m-rows"><button v-for="(t, i) in d.tickets" :key="t._key" type="button" class="m-row m-todo" @click="m.edit_ticket(t)"><i class="st-no">{{ i + 1 }}</i><span><b>ตั๋ว {{ t.ticket_no }}</b><small>{{ [t.vehicle_no, t.arrive_time && `ถึง ${short_time(t.arrive_time)}`, t.finish_time && `เสร็จ ${short_time(t.finish_time)}`].filter(Boolean).join(" · ") }}</small><small v-if="t.slump || t.samples || t.employer_supplied">{{ [t.slump && `slump ${num(t.slump)}`, t.samples && `เก็บตัวอย่าง ${num(t.samples)} ก้อน`, t.employer_supplied && "ผู้ว่าจ้าง"].filter(Boolean).join(" · ") }}</small></span><span class="st-end st-big"><b>{{ num(t.qty) }}</b><small>คิว</small></span></button></div>
			<button v-if="!m.readonly" type="button" class="sf-add st-gap" @click="m.new_ticket"><Icon name="plus" :size="20" /><span>{{ d.tickets.length ? "เพิ่มรถคันต่อไป" : "เพิ่มรถคันแรก" }}</span></button>
		</section>
		<label v-if="!m.readonly" class="ss-field"><span class="ss-field-label">หมายเหตุ</span><textarea v-model="d.remarks" class="ss-input" rows="2"></textarea></label>
		<div v-else-if="d.remarks" class="m-card"><small class="st-mute">หมายเหตุ</small><p class="st-text">{{ d.remarks }}</p></div>
	</div>
</template>

<script setup>
import { computed } from "vue";
import DateInput from "../../shared/components/DateInput.vue";
import BarFill from "../../shared/components/BarFill.vue";
import Icon from "../../shared/components/Icon.vue";
import Picker from "../../shared/components/Picker.vue";
import { num, short_time, thai_date } from "../../shared/api.js";

const props = defineProps({ m: { type: Object, required: true } });
const d = computed(() => props.m.doc);
</script>
