<!-- ขั้นส่งอนุมัติของใบเบิกงวด / ใบงานเพิ่ม (consbiz/doc_approval.py ชุดเดียวกับใบสั่งซื้อ ตกลง 2026-12-25)
     แถบสถานะ (รออนุมัติ / ส่งกลับแก้ไข + เหตุผล) + หน้าต่างเลือกผู้อนุมัติและเหตุผล ปุ่มอยู่ในหัวฟอร์มของหน้า เรียก send / withdraw / reject ผ่าน ref
     emit done = ข้อมูลหน้าล่าสุด (get_claim / get_variation) -->
<template>
	<div v-if="banner" class="ss-notice" :class="`tone-${banner.tone}`">
		<Icon :name="banner.icon" :size="22" />
		<div><div class="ss-notice-title">{{ banner.title }}</div><div class="ss-notice-text">{{ banner.text }}</div></div>
	</div>
	<Sheet :open="picking" title="ส่งให้ใครอนุมัติ" :subtitle="name" form @close="picking = false">
		<div class="ss-options" role="radiogroup" aria-label="ผู้อนุมัติ">
			<button v-for="p in people" :key="p.value" type="button" class="ss-option" :class="{ 'is-active': p.value === approver }" role="radio" :aria-checked="p.value === approver" @click="approver = p.value">
				<span class="ss-option-main"><span class="ss-option-label">{{ p.label }}</span></span><Icon v-if="p.value === approver" name="check" :size="18" />
			</button>
			<div v-if="!people.length" class="ss-options-note">ยังไม่มีผู้มีสิทธิ์อนุมัติ ตั้งได้ที่ ตั้งค่าระบบ › จัดซื้อ › การอนุมัติ/ลงนาม</div>
		</div>
		<p class="ss-note">ระหว่างรออนุมัติจะแก้ใบนี้ไม่ได้ ดึงกลับมาแก้ได้ทุกเมื่อ</p>
		<template #footer><button type="button" class="ss-btn ss-btn--primary ss-btn--block ss-btn--lg" :disabled="!approver || busy" @click="run('send', { approver }, `ส่งให้ ${approver_name} อนุมัติแล้ว`)">ส่งอนุมัติ</button></template>
	</Sheet>
	<Sheet :open="rejecting" title="ส่งกลับแก้ไข" :subtitle="name" form @close="rejecting = false">
		<label class="ss-field"><span class="ss-field-label">ต้องแก้อะไร<em>*</em></span><textarea v-model="reason" class="ss-input" rows="3"></textarea></label>
		<template #footer><button type="button" class="ss-btn ss-btn--danger ss-btn--block ss-btn--lg" :disabled="!reason.trim() || busy" @click="run('reject', { reason }, 'ส่งกลับแล้ว')">ส่งกลับแก้ไข</button></template>
	</Sheet>
</template>

<script setup>
import { computed, ref } from "vue";
import Icon from "../../../shared/components/Icon.vue";
import Sheet from "../../../shared/components/Sheet.vue";
import { call, post, show_error, thai_date, toast } from "../../../shared/api.js";

const props = defineProps({ kind: { type: String, required: true }, name: String, approval: Object });
const emit = defineEmits(["done"]);
const picking = ref(false);
const rejecting = ref(false);
const busy = ref(false);
const people = ref([]);
const approver = ref(null);
const approver_name = computed(() => people.value.find((p) => p.value === approver.value)?.label || "");
const reason = ref("");

const banner = computed(() => {
	const a = props.approval;
	if (a?.pending)
		return { tone: "amber", icon: "clock", title: `รอ ${a.approver_name || "ผู้อนุมัติ"} อนุมัติ`, text: `${a.sent_by_name || ""} ส่งเมื่อ ${thai_date(String(a.sent_on).slice(0, 10), { year: true })} · ระหว่างรอแก้ไม่ได้ (ผู้ส่งดึงกลับได้)` };
	if (a?.status === "Rejected") return { tone: "rose", icon: "undo", title: "ส่งกลับแก้ไข", text: a.review_note || "" };
	return null;
});

async function run(step, args, message) {
	if (busy.value) return;
	busy.value = true;
	try {
		const view = await post(`consbiz.doc_approval.${step}`, { kind: props.kind, name: props.name, ...args });
		picking.value = rejecting.value = false;
		toast(message, "success");
		emit("done", view);
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
	}
}
async function send() {
	try {
		people.value = await call("consbiz.doc_approval.search_approvers", { kind: props.kind });
	} catch (error) {
		return show_error(error);
	}
	// ส่งซ้ำหลังถูกส่งกลับ: คนเดิมเป็นค่าเริ่มต้น
	const last = people.value.find((p) => p.value === props.approval?.approver) || (people.value.length === 1 ? people.value[0] : null);
	approver.value = last?.value || null;
	picking.value = true;
}
function reject() {
	reason.value = "";
	rejecting.value = true;
}
defineExpose({ send, reject, withdraw: () => run("withdraw", {}, "ดึงกลับแล้ว") });
</script>
