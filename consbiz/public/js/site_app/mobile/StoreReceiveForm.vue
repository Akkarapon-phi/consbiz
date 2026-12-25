<!-- สโตร์ รับของตามใบ (หน้าเดียวจบ): นับทีละอย่าง + ตีกลับ → ใบส่งของ → ตรวจและรับ -->
<template>
	<div class="ss-has-bar">
		<SiteTop :title="source?.party || 'รับของ'" :sub="params.name" back_to="receive" />
		<div class="m-page m-body sf-page">
			<Skeleton v-if="!source" :rows="4" />
			<div v-else-if="!rows.length" class="m-empty"><i><Icon name="check" :size="26" /></i><b>ใบนี้รับครบแล้ว</b><button type="button" class="ss-btn ss-btn--primary" @click="back('receive')">กลับ</button></div>
			<template v-else>
				<p class="sf-hint">{{ source.employer ? "ของที่ผู้ว่าจ้างจัดหา · " : "" }}สั่ง {{ thai_date(source.date) }}<template v-if="source.schedule_date"> · กำหนดส่ง {{ thai_date(source.schedule_date) }}<b v-if="late > 0" class="is-late"> (เลย {{ late }} วัน)</b></template></p>
				<section>
					<div class="m-home-h st-between"><h2>นับได้เท่าไร</h2><button type="button" class="st-pill" @click="fill_all">{{ all_done ? "ล้างที่นับ" : "รับครบทุกอย่าง" }}</button></div>
					<article v-for="r in rows" :key="r.row" class="m-card st-item">
						<h3>{{ r.item_name }}</h3>
						<small class="st-mute">ค้างรับ {{ num(r.pending) }} {{ r.uom }}{{ r.received ? ` · รับแล้ว ${num(r.received)}` : "" }}</small>
						<div class="st-ctl">
							<QtyBox v-model="r.qty" :max="round3(r.pending - r.rejected_qty)" :label="`จำนวนรับ ${r.item_name}`" />
							<button type="button" class="st-all" :class="{ 'is-on': r.qty > 0 && r.qty === round3(r.pending - r.rejected_qty) }" @click="fill(r)"><Icon name="check" :size="17" />ครบ</button>
						</div>
						<div class="st-between st-foot"><span role="status" :class="note(r).tone">{{ note(r).text }}</span><button type="button" class="st-link is-danger" :aria-expanded="r.open" @click="toggle_reject(r)">{{ r.open ? "ไม่ตีกลับ" : "ตีกลับ" }}</button></div>
						<div v-if="r.open" class="st-reject">
							<b>ตีกลับกี่ {{ r.uom }}</b>
							<QtyBox v-model="r.rejected_qty" :max="round3(r.pending - r.qty)" :label="`จำนวนตีกลับ ${r.item_name}`" />
							<div class="st-chips"><button v-for="w in REASONS" :key="w" type="button" :aria-pressed="r.reason === w" @click="r.reason = r.reason === w ? '' : w">{{ w }}</button></div>
							<input v-model="r.reason_text" class="ss-input" placeholder="เหตุผลอื่น / รายละเอียด" :aria-label="`เหตุผลที่ตีกลับ ${r.item_name}`" />
						</div>
					</article>
				</section>
				<section>
					<h2 class="m-home-h">ใบส่งของ</h2>
					<PhotoInput v-model="photos" :max="6" label="ถ่ายรูปใบส่งของ" gallery />
					<div class="st-lines">
						<label><span>เลขที่</span><input v-model="form.delivery_note" placeholder="เช่น DN-6912-0045" autocomplete="off" /></label>
						<label><span>ผู้ส่ง</span><input v-model="form.delivered_by" placeholder="ชื่อคนขับ / ขนส่ง" autocomplete="off" /></label>
						<label><span>ทะเบียนรถ</span><input v-model="form.vehicle_no" placeholder="1กข 1234" autocomplete="off" /></label>
						<label><span>หมายเหตุ</span><input v-model="form.remarks" placeholder="ถ้ามี" autocomplete="off" /></label>
					</div>
				</section>
			</template>
		</div>
		<SendBar v-if="rows.length" :title="`รับ ${accepted.length} จาก ${rows.length} อย่าง`" :note="bar_note" label="ตรวจและรับ" :disabled="!touched.length || over || uploading" @send="checking = true" />
		<Sheet :open="checking" title="ยืนยันรับของ" :subtitle="source?.party" @close="checking = false">
			<div class="st-check">
				<div class="m-rows">
					<div v-for="r in touched" :key="r.row" class="m-row m-todo"><span><b>{{ r.item_name }}</b><small v-if="r.rejected_qty" class="is-late">ตีกลับ {{ num(r.rejected_qty) }}{{ reason(r) ? ` · ${reason(r)}` : "" }}</small><small v-if="left(r) > 0">ค้างส่งอีก {{ num(left(r)) }}</small></span><span class="st-end st-big"><b>{{ num(r.qty) }}</b><small>{{ r.uom }}</small></span></div>
				</div>
				<div v-if="!photos.length" class="m-alert sf-flat"><Icon name="camera" :size="20" /><span><b>ยังไม่มีรูปใบส่งของ</b><small>บันทึกได้ แต่บัญชีจะไม่มีหลักฐานตอนตรวจใบแจ้งหนี้</small></span></div>
				<p class="sf-hint">{{ accepted.length ? `${photos.length ? `มีรูป ${photos.length} รูป · ` : ""}ของเข้าคลังทันที` : "ไม่มีของเข้าคลัง บันทึกแค่การตีกลับไว้ที่ใบสั่งซื้อ" }}</p>
			</div>
			<template #footer><button type="button" class="ss-btn ss-btn--primary ss-btn--lg ss-btn--block" :disabled="saving" @click="submit"><span v-if="saving" class="ss-spinner"></span>{{ accepted.length ? "บันทึกการรับ" : "บันทึกการตีกลับ" }}</button></template>
		</Sheet>
	</div>
</template>

<script setup>
import { computed, inject, reactive, ref } from "vue";
import Icon from "../../shared/components/Icon.vue";
import PhotoInput from "../../shared/components/PhotoInput.vue";
import Sheet from "../../shared/components/Sheet.vue";
import Skeleton from "../../shared/components/Skeleton.vue";
import SendBar from "../../shared/mobile/SendBar.vue";
import QtyBox from "./QtyBox.vue";
import SiteTop from "./SiteTop.vue";
import { back, call, celebrate, go, num, post, show_error, state, thai_date, use_leave_guard, vibrate } from "../../shared/api.js";
import { days_from_today, round3 } from "./store.js";

const REASONS = ["ชำรุด / เสียหาย", "ไม่ตรงสเปก", "ส่งเกิน", "คุณภาพไม่ผ่าน"];
const reload_summary = inject("reload_summary");
const params = state.route.params;
const source = ref(null);
// เปิดจากใบสั่งซื้อ (หมวดจัดซื้อ) = โครงการของใบ ไม่ใช่โครงการที่เลือกค้างไว้ในแอป
const project = computed(() => params.project || state.project?.name || source.value?.project);
const rows = ref([]);
const photos = ref([]);
const checking = ref(false);
const saving = ref(false);
const sent = ref(false);
const form = reactive({ delivery_note: "", delivered_by: "", vehicle_no: "", remarks: "" });

const left = (r) => round3(r.pending - r.qty - r.rejected_qty);
const reason = (r) => [r.reason, r.reason_text.trim()].filter(Boolean).join(" - ");
const late = computed(() => (source.value?.schedule_date ? -days_from_today(source.value.schedule_date) : 0));
const accepted = computed(() => rows.value.filter((r) => r.qty > 0));
const rejected = computed(() => rows.value.filter((r) => r.rejected_qty > 0));
const touched = computed(() => rows.value.filter((r) => r.qty > 0 || r.rejected_qty > 0));
const short = computed(() => rows.value.filter((r) => left(r) > 0).length);
const over = computed(() => rows.value.some((r) => left(r) < 0));
const all_done = computed(() => rows.value.every((r) => r.qty > 0 && left(r) === 0));
const uploading = computed(() => photos.value.some((p) => p.uploading));
const bar_note = computed(() => {
	if (over.value) return "มีจำนวนเกินยอดค้างรับ";
	if (uploading.value) return "กำลังอัปโหลดรูป…";
	if (rejected.value.length) return `ตีกลับ ${rejected.value.length} อย่าง${short.value ? ` · ขาด ${short.value}` : ""}`;
	return short.value ? `ยังไม่ครบ ${short.value} อย่าง` : "ครบทุกอย่าง";
});
use_leave_guard(() => !sent.value && (touched.value.length > 0 || photos.value.length > 0 || Object.values(form).some(Boolean)));

function note(r) {
	const rest = left(r);
	if (rest < 0) return { tone: "is-late", text: `เกินยอดค้างรับ ${num(-rest)} ${r.uom}` };
	if (!r.qty && !r.rejected_qty) return { tone: "", text: "ยังไม่ได้นับ" };
	if (rest > 0) return { tone: "is-wait", text: `ขาดอีก ${num(rest)} ${r.uom} รอส่งต่อ` };
	return r.rejected_qty ? { tone: "is-wait", text: `นับครบ ตีกลับ ${num(r.rejected_qty)}` } : { tone: "is-ok", text: "ครบ" };
}
function fill(r) {
	vibrate(10);
	const full = round3(r.pending - r.rejected_qty);
	r.qty = r.qty === full ? 0 : full;
}
function fill_all() {
	vibrate(15);
	const clear = all_done.value;
	rows.value.forEach((r) => (r.qty = clear ? 0 : round3(r.pending - r.rejected_qty)));
}
function toggle_reject(r) {
	r.open = !r.open;
	if (!r.open) return Object.assign(r, { rejected_qty: 0, reason: "", reason_text: "" });
	// นับไปบางส่วนแล้ว = ที่ขาดคือที่ตีกลับ ถ้านับครบหรือยังไม่นับ เริ่มที่ 1
	const rest = left(r);
	r.rejected_qty = r.qty && rest > 0 ? rest : Math.min(1, r.pending);
	if (left(r) < 0) r.qty = round3(r.pending - r.rejected_qty);
}

async function load() {
	try {
		const data = await call("get_receipt_source", { doctype: params.doctype, name: params.name });
		rows.value = data.items.map((r) => ({ ...r, pending: round3(r.pending), qty: 0, rejected_qty: 0, reason: "", reason_text: "", open: false }));
		source.value = data;
	} catch (error) {
		show_error(error);
		back("receive");
	}
}
async function submit() {
	saving.value = true;
	try {
		const result = await post("submit_receipt", {
			doctype: params.doctype,
			name: params.name,
			project: project.value,
			items: touched.value.map((r) => ({ row: r.row, qty: r.qty, rejected_qty: r.rejected_qty, reason: reason(r) })),
			...form,
			files: photos.value.map((p) => p.name).filter(Boolean),
		});
		sent.value = true;
		checking.value = false;
		reload_summary();
		await celebrate(result.rejected_only ? "บันทึกการตีกลับแล้ว" : "รับของเรียบร้อย", result.name);
		// มาจากใบสั่งซื้อ: กลับไปใบนั้น (เห็นยอดรับล่าสุด)
		if (result.rejected_only || params.project) back("receive");
		else go("receipt", { doctype: result.doctype, name: result.name }, { replace: true });
	} catch (error) {
		show_error(error);
	} finally {
		saving.value = false;
	}
}
load();
</script>
