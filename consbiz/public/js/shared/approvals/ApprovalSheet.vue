<!-- แผงรายละเอียด + อนุมัติ/ไม่อนุมัติ 1 ใบ ใช้ในหน้าของแต่ละหมวด (เช่น หมวดบุคคล) และหน้าอนุมัติบนมือถือแบบเดิม
     item = to_item(kind, row ของ get_inbox) history = ดูอย่างเดียว emit done หลังอนุมัติ/ไม่อนุมัติ -->
<template>
	<Sheet :open="!!item" :title="item?.who" :subtitle="item && [item.title, item.ref || item.head].join(' · ')" @close="review.busy || $emit('close')">
		<ReviewBody v-if="item" :item="item" :review="review" :history="history" :can_review="review_allowed">
			<button v-if="KINDS[item.kind].open" type="button" class="ss-btn ss-btn--soft ss-btn--block" @click="KINDS[item.kind].open(item.row.name)">เปิดเอกสารเต็ม</button>
		</ReviewBody>
		<template v-if="item && !history && review_allowed" #footer><div class="ap-acts"><ReviewBar :review="review" /></div></template>
	</Sheet>
</template>

<script setup>
import { toRef } from "vue";
import Sheet from "../components/Sheet.vue";
import ReviewBar from "./ReviewBar.vue";
import ReviewBody from "./ReviewBody.vue";
import { KINDS } from "./kinds.js";
import { use_review } from "./review.js";

const props = defineProps({
	item: { type: Object, default: null },
	history: Boolean,
	// false = ดูอย่างเดียว (ผู้ใช้ไม่มีสิทธิ์อนุมัติเอกสารนี้)
	review_allowed: { type: Boolean, default: true },
});
const emit = defineEmits(["close", "done"]);
const review = use_review(toRef(props, "item"), (result) => emit("done", result));
</script>
