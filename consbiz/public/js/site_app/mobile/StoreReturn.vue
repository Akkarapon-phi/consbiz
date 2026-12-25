<!-- สโตร์ ใบยืม + รับคืน: จำนวนและสภาพของแต่ละอย่าง → คนที่เอามาคืน -->
<template>
	<div :class="{ 'ss-has-bar': rows.length }">
		<SiteTop :title="d?.borrower_name || 'ใบยืม'" :sub="params.name" back_to="borrow"><a v-if="boot.desk" class="ss-icon-btn" :href="desk_url('Equipment Borrowing', params.name)" aria-label="เปิดในระบบ"><Icon name="external" :size="20" /></a></SiteTop>
		<div class="m-page m-body sf-page">
			<Skeleton v-if="!d" :rows="4" />
			<template v-else>
				<div class="m-alert sf-flat" :class="head.tone"><Icon :name="head.icon" :size="22" /><span><b>{{ head.text }}</b><small>ยืม {{ thai_date(d.date, { year: true }) }}{{ d.due_date ? ` · กำหนดคืน ${thai_date(d.due_date, { year: true })}` : "" }}</small></span></div>
				<template v-if="rows.length">
					<section>
						<div class="m-home-h st-between"><h2>คืนอะไรบ้าง</h2><button type="button" class="st-pill" @click="all">คืนครบทุกอย่าง</button></div>
						<article v-for="r in rows" :key="r.item_code" class="m-card st-item">
							<h3>{{ r.item_name }}</h3><small class="st-mute">ค้างคืน {{ num(r.outstanding_qty) }} {{ r.uom }} จาก {{ num(r.borrowed) }}</small>
							<div class="st-ctl"><QtyBox v-model="r.qty" :max="r.outstanding_qty" :label="`จำนวนคืน ${r.item_name}`" /><button type="button" class="st-all" :class="{ 'is-on': r.qty === r.outstanding_qty }" @click="r.qty = r.qty === r.outstanding_qty ? 0 : r.outstanding_qty"><Icon name="check" :size="17" />ครบ</button></div>
							<p v-if="r.qty > r.outstanding_qty" class="is-late st-warn" role="status">ค้างคืนแค่ {{ num(r.outstanding_qty) }} {{ r.uom }}</p>
							<div class="st-chips"><button v-for="c in CONDITIONS" :key="c.value" type="button" :class="c.tone" :aria-pressed="r.condition === c.value" @click="r.condition = c.value">{{ c.label }}</button></div>
						</article>
					</section>
					<section>
						<h2 class="m-home-h">คนที่เอามาคืน</h2>
						<div class="st-lines"><label><span>ชื่อ</span><input v-model="by" :placeholder="d.borrower_name" autocomplete="off" /></label><label><span>หมายเหตุ</span><input v-model="remarks" placeholder="เช่น ใบมีดบิ่น" autocomplete="off" /></label></div>
						<SignaturePad v-model="signature" class="st-gap" hint="ลายเซ็นผู้คืน" />
						<PhotoInput v-model="photos" class="st-gap" :max="1" label="ถ่ายรูปสภาพของ" />
					</section>
				</template>
				<section>
					<h2 class="m-home-h">รายการที่ยืม</h2>
					<div class="m-rows"><div v-for="i in d.items" :key="i.item_code" class="m-row m-todo"><span><b>{{ i.item_name }}</b><small>คืนแล้ว {{ num(i.returned_qty) }}<b v-if="i.lost_qty" class="is-late"> · หาย {{ num(i.lost_qty) }}</b></small></span><span class="st-end st-big"><b>{{ num(i.qty) }}</b><small>{{ i.uom }}</small></span></div></div>
				</section>
				<section v-if="d.returns.length">
					<h2 class="m-home-h">ประวัติการคืน</h2>
					<div class="m-card"><ul class="m-events"><li v-for="(r, i) in d.returns" :key="i" :class="r.condition === 'Good' ? 'is-done' : r.condition === 'Lost' ? 'is-error' : ''"><i><Icon :name="r.condition === 'Good' ? 'check' : 'alert'" :size="16" /></i><div><b>{{ name_of(r.item_code) }} × {{ num(r.qty) }}</b><small>{{ [thai_date(r.date), CONDITIONS.find((c) => c.value === r.condition)?.label, r.returned_by].filter(Boolean).join(" · ") }}</small></div></li></ul></div>
				</section>
			</template>
		</div>
		<SendBar v-if="rows.length" :title="`คืน ${picked.length} รายการ`" :note="bar_note" label="บันทึกรับคืน" :disabled="!picked.length || over || uploading" :busy="saving" @send="submit" />
	</div>
</template>

<script setup>
import { computed, inject, ref } from "vue";
import Icon from "../../shared/components/Icon.vue";
import PhotoInput from "../../shared/components/PhotoInput.vue";
import SignaturePad from "../../shared/components/SignaturePad.vue";
import Skeleton from "../../shared/components/Skeleton.vue";
import SendBar from "../../shared/mobile/SendBar.vue";
import QtyBox from "./QtyBox.vue";
import SiteTop from "./SiteTop.vue";
import { back, boot, call, celebrate, desk_url, num, post, show_error, state, thai_date, use_leave_guard } from "../../shared/api.js";
import { days_from_today, round3 } from "./store.js";

const CONDITIONS = [
	{ value: "Good", label: "ปกติ", tone: "is-green" },
	{ value: "Damaged", label: "ชำรุด", tone: "is-amber" },
	{ value: "Lost", label: "สูญหาย", tone: "is-rose" },
];
const reload_summary = inject("reload_summary");
const params = state.route.params;
const d = ref(null);
const rows = ref([]);
const by = ref("");
const remarks = ref("");
const signature = ref(null);
const photos = ref([]);
const saving = ref(false);
const sent = ref(false);
const picked = computed(() => rows.value.filter((r) => r.qty > 0));
const over = computed(() => rows.value.some((r) => r.qty > r.outstanding_qty));
const uploading = computed(() => photos.value.some((p) => p.uploading));
const rest = computed(() => round3(rows.value.reduce((s, r) => s + r.outstanding_qty - r.qty, 0)));
const bar_note = computed(() => (over.value ? "มีจำนวนเกินที่ค้างคืน" : uploading.value ? "กำลังอัปโหลดรูป…" : rest.value ? `ยังค้าง ${num(rest.value)} ชิ้น` : "ครบแล้ว ไม่มีของค้าง"));
const head = computed(() => {
	if (d.value.status === "Cancelled") return { text: "ยกเลิกแล้ว", icon: "ban", tone: "is-gray" };
	if (d.value.status === "Returned") return { text: "คืนครบแล้ว", icon: "check", tone: "is-green" };
	if (d.value.overdue) return { text: `เลยกำหนด ${-days_from_today(d.value.due_date)} วัน`, icon: "alert", tone: "is-rose" };
	return { text: d.value.status === "Partially Returned" ? "คืนบางส่วน" : "ยืมอยู่", icon: "clock", tone: "" };
});
const name_of = (code) => d.value.items.find((i) => i.item_code === code)?.item_name || code;
use_leave_guard(() => !sent.value && (picked.value.length > 0 || photos.value.length > 0 || !!signature.value));

function all() {
	rows.value.forEach((r) => (r.qty = r.outstanding_qty));
}
async function submit() {
	saving.value = true;
	try {
		await post("consbiz.consbiz.doctype.equipment_borrowing.equipment_borrowing.record_return", {
			name: params.name,
			items: picked.value.map((r) => ({ item_code: r.item_code, qty: r.qty, condition: r.condition })),
			returned_by: by.value.trim() || d.value.borrower_name,
			signature: signature.value,
			photo: photos.value[0]?.file_url,
			remarks: remarks.value,
		});
		sent.value = true;
		reload_summary();
		await celebrate("รับคืนเรียบร้อย", rest.value ? `ยังค้าง ${num(rest.value)} ชิ้น` : "คืนครบแล้ว");
		back("borrow");
	} catch (error) {
		show_error(error);
	} finally {
		saving.value = false;
	}
}
call("get_borrowing", { name: params.name })
	.then((data) => {
		d.value = data;
		rows.value = (data.can_return && data.status !== "Cancelled" ? data.items : []).filter((i) => i.outstanding_qty > 0).map((i) => ({ ...i, borrowed: i.qty, qty: 0, condition: "Good" }));
	})
	.catch((error) => {
		show_error(error);
		back("borrow");
	});
</script>
