<!-- ขอลา (แอพพนักงาน แบบหน้าเดียวจบ ตกลง 2026-12-25): ประเภท → ปฏิทิน → เหตุผล/เอกสาร แถบล่างบอกจำนวนวันและที่เหลือ
     จำนวนวันกับวันลาที่เหลือมาจาก server ตามวันที่ที่เลือก (leave_preview กติกาเดียวกับตอนส่ง) ใบเก่าอยู่หน้า คำขอ -->
<template>
	<div class="ss-has-bar">
		<TopBar title="ขอลา" back_to="self-requests" no_project>
			<template #title><div class="m-home-title"><b>ขอลา</b><small>{{ approver_text() }}</small></div></template>
		</TopBar>
		<div class="m-page m-body sf-page">
			<Skeleton v-if="!store.leave && !failed" :rows="6" />
			<div v-else-if="!store.leave" class="m-alert is-rose sf-flat" role="alert"><Icon name="alert" :size="20" /><span>โหลดข้อมูลวันลาไม่สำเร็จ</span><button type="button" @click="load">ลองใหม่</button></div>
			<div v-else-if="!types.length" class="m-empty"><i><Icon name="calendar" :size="26" /></i><b>ยังไม่มีสิทธิ์ลา</b><span>ติดต่อฝ่ายบุคคลเพื่อตั้งวันลาให้</span></div>
			<template v-else>
				<section>
					<h2 class="m-home-h">ลาอะไร</h2>
					<div class="sf-kinds" role="radiogroup" aria-label="ประเภทการลา">
						<button v-for="t in types" :key="t.name" type="button" role="radio" :aria-checked="form.type === t.name" @click="form.type = t.name"><span>{{ t.name }}</span><template v-if="t.left != null"><b>{{ days_text(t.left) }}</b><small>วันที่เหลือ</small></template><small v-else>ไม่รับค่าจ้าง</small></button>
					</div>
				</section>
				<section>
					<h2 class="m-home-h">วันไหน</h2>
					<RangeCalendar v-model:from="form.from" v-model:to="form.to" />
					<label v-if="form.from && form.from === form.to" class="ss-toggle sf-switch" :class="{ 'is-on': form.half }"><span>ลาแค่ครึ่งวัน</span><input v-model="form.half" type="checkbox" /><span class="ss-toggle-track"><span></span></span></label>
				</section>
				<div v-if="problem" class="m-alert is-rose sf-flat" role="alert"><Icon name="alert" :size="22" /><span><b>{{ problem.title }}</b><small>{{ problem.note }}</small></span></div>
				<label class="ss-field"><span class="ss-field-label">เหตุผล</span><textarea v-model="form.why" class="ss-input" rows="2" placeholder="เช่น ไปทำธุระที่อำเภอ"></textarea></label>
				<div class="ss-field"><span class="ss-field-label">เอกสารประกอบ (ถ้ามี)</span><PhotoInput v-model="form.files" :max="3" gallery label="แนบรูป เช่น ใบรับรองแพทย์" /></div>
			</template>
		</div>
		<SendBar v-if="store.leave && types.length" :title="sum.title" :note="sum.note" label="ส่งใบลา" :disabled="!can_send" :busy="busy" @send="send" />
	</div>
</template>

<script setup>
import { computed, reactive, ref, watch } from "vue";
import Icon from "../../shared/components/Icon.vue";
import PhotoInput from "../../shared/components/PhotoInput.vue";
import Skeleton from "../../shared/components/Skeleton.vue";
import TopBar from "../../shared/components/TopBar.vue";
import RangeCalendar from "./RangeCalendar.vue";
import SendBar from "../../shared/mobile/SendBar.vue";
import { call, celebrate, go, post, show_error, use_leave_guard } from "../../shared/api.js";
import { days_text } from "../attendance.js";
import { approver_text, days_label, load_leave, store } from "./store.js";

const API = "consbiz.self_service.";
const form = reactive({ type: "", from: "", to: "", half: false, why: "", files: [] });
const failed = ref(false);
const busy = ref(false);
const sent = ref(false);
const preview = ref(null);
const counting = ref(false);

const types = computed(() =>
	(store.leave?.leave_types || []).map((name) => ({ name, left: store.leave.lwps.includes(name) ? null : store.leave.balances.find((b) => b.leave_type === name)?.remaining_leaves ?? 0 }))
);
async function load() {
	failed.value = false;
	try {
		await load_leave();
	} catch (error) {
		failed.value = !store.leave;
		show_error(error);
	}
	if (types.value.length === 1) form.type = types.value[0].name;
}
load();
use_leave_guard(() => !sent.value && !!(form.from || form.why.trim() || form.files.length));

const payload = () => ({
	leave_type: form.type,
	from_date: form.from,
	to_date: form.to,
	half_day: form.half && form.from === form.to ? 1 : 0,
	half_day_date: form.from,
	description: form.why,
});
let stamp = 0;
watch(
	() => [form.type, form.from, form.to, form.half],
	async () => {
		const mine = ++stamp;
		preview.value = null;
		if (!form.type || !form.from) return;
		counting.value = true;
		try {
			const result = await call(`${API}leave_preview`, { data: payload() });
			if (mine === stamp) preview.value = result;
		} catch (error) {
			if (mine === stamp) show_error(error);
		} finally {
			if (mine === stamp) counting.value = false;
		}
	}
);

const problem = computed(() => {
	const p = preview.value;
	if (!p) return null;
	if (p.days <= 0) return { title: "วันที่เลือกเป็นวันหยุดอยู่แล้ว", note: "ไม่ต้องส่งใบลา" };
	if (!p.enough && !p.usable) return { title: "ยังไม่มีวันลาในช่วงนั้น", note: `${form.type}ของช่วงวันที่เลือกยังไม่ได้ตั้งไว้ หรือใช้หมดแล้ว ติดต่อฝ่ายบุคคล` };
	if (!p.enough) return { title: "วันลาไม่พอ", note: `ช่วงนั้น${form.type}ใช้ได้ ${days_label(p.usable)} เลือกมา ${days_label(p.days)}` };
	return null;
});
const sum = computed(() => {
	const p = preview.value;
	if (!form.type) return { title: "เลือกประเภท", note: "แล้วเลือกวันบนปฏิทิน" };
	if (!form.from) return { title: "เลือกวัน", note: "แตะวันเริ่มและวันสุดท้าย" };
	if (!p) return { title: counting.value ? "กำลังนับ…" : "นับวันไม่ได้", note: counting.value ? "" : "ลองเลือกวันใหม่" };
	return { title: days_label(p.days), note: problem.value ? problem.value.title : p.balance == null ? "ไม่รับค่าจ้าง" : `ลาแล้วเหลือ ${days_label(p.balance - p.days)}` };
});
const can_send = computed(() => !!preview.value && !problem.value && !form.files.some((f) => f.uploading));

async function send() {
	busy.value = true;
	try {
		const doc = await post(`${API}apply_leave`, { data: payload(), files: form.files.map((f) => f.name).filter(Boolean) });
		sent.value = true;
		await celebrate("ส่งใบลาแล้ว", `${form.type} ${days_label(doc.total_leave_days)}`);
		go("leave", { action: doc.name }, { replace: true });
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
	}
}
</script>
