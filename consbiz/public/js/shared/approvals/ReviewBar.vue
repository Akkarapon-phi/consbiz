<!-- ปุ่มของเอกสารที่รออนุมัติ: [ข้าม] ไม่อนุมัติ/ส่งกลับแก้ไข + อนุมัติ/ลงนาม (review = use_review)
     ไม่อนุมัติ และอนุมัติเกินวงเงิน ต้องใส่เหตุผลก่อน ใบขอซื้อเลือกได้ว่าส่งกลับแก้ไขหรือปิดเลย -->
<template>
	<button v-if="skip" type="button" class="ss-btn ss-btn--soft ss-btn--lg" :disabled="review.busy" @click="$emit('skip')">ข้าม</button>
	<button v-if="!review.config.no_reject" type="button" class="ss-btn ss-btn--soft ss-btn--lg" :disabled="review.busy" @click="open('reject')"><Icon :name="review.config.flow ? 'undo' : 'x'" :size="18" /><span>{{ review.words.reject }}</span></button>
	<button type="button" class="ss-btn ss-btn--primary ss-btn--lg ss-grow" :disabled="review.busy" @click="approve">
		<span v-if="review.busy" class="ss-spinner"></span><Icon v-else name="check" :size="18" /><span>{{ review.words.approve }}</span>
	</button>
	<Sheet :open="!!mode" top :title="mode === 'approve' ? 'อนุมัติเกินวงเงิน' : TITLES[mode] || review.words.reject" :subtitle="review.item?.head" form @close="mode = null">
		<Segmented v-if="review.config.decline" v-model="mode" :options="MODES" />
		<p v-if="mode === 'decline'" class="ss-note">ใบนี้จะปิด แก้หรือส่งใหม่ไม่ได้ ผู้ขอต้องทำใบใหม่</p>
		<label class="ss-field"><span class="ss-field-label">{{ mode === "approve" ? "เหตุผลที่อนุมัติ" : "เพราะอะไร" }}<em>*</em></span><textarea ref="input" v-model="reason" class="ss-input" rows="3" placeholder="ผู้ส่งจะเห็นข้อความนี้"></textarea></label>
		<template #footer>
			<button type="button" class="ss-btn ss-btn--lg ss-btn--block" :class="mode === 'approve' ? 'ss-btn--primary' : 'ss-btn--danger'" :disabled="!reason.trim() || review.busy" @click="send">{{ mode === "approve" ? "อนุมัติ" : TITLES[mode] || review.words.reject }}</button>
		</template>
	</Sheet>
</template>

<script setup>
import { nextTick, ref, watch } from "vue";
import Icon from "../components/Icon.vue";
import Segmented from "../components/Segmented.vue";
import Sheet from "../components/Sheet.vue";

const props = defineProps({ review: { type: Object, required: true }, skip: Boolean });
defineEmits(["skip"]);
const MODES = [
	{ value: "reject", label: "ส่งกลับแก้ไข" },
	{ value: "decline", label: "ไม่อนุมัติ" },
];
const TITLES = { decline: "ไม่อนุมัติ" };
const mode = ref(null);
const reason = ref("");
const input = ref(null);
function open(value) {
	if (props.review.guarded) return;
	reason.value = "";
	mode.value = value;
	nextTick(() => input.value?.focus());
}
const approve = () => (props.review.over_limit ? open("approve") : props.review.run("approve"));
async function send() {
	if (await props.review.run(mode.value, reason.value.trim())) mode.value = null;
}
watch(
	() => props.review.item?.key,
	() => (mode.value = null)
);
</script>
