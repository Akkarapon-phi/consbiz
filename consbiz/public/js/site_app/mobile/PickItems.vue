<!-- เลือกของจากคลังพร้อมจำนวนในแถว (เบิก / ให้ยืม) items = [{ item_code, item_name, uom, stock, employer? }]
     v-model = { รหัส: จำนวน } cap = แสดงกี่แถวก่อน (ที่เลือกแล้วขึ้นก่อน) -->
<template>
	<div>
		<FindBox v-model="txt" label="ของในคลัง" />
		<div v-if="!shown.length" class="m-empty"><i><Icon name="search" :size="26" /></i><b>{{ txt ? "ไม่พบของ" : "ไม่มีของในคลัง" }}</b><slot name="empty" /></div>
		<div v-else class="m-rows">
			<div v-for="i in shown" :key="i.item_code" class="m-row st-pickrow">
				<div class="st-between">
					<span><b>{{ i.item_name }}</b><small :class="{ 'is-late': over(i) }">{{ over(i) ? `มีแค่ ${num(i.stock)} ${i.uom || ""}` : picked(i) ? `${left_label} ${num(round3(i.stock - modelValue[i.item_code]))} ${i.uom || ""}` : `เหลือ ${num(i.stock)} ${i.uom || ""}` }}{{ i.employer ? " · ตัดของผู้ว่าจ้างก่อน" : "" }}</small></span>
					<button v-if="!picked(i)" type="button" class="st-round" :aria-label="`เลือก ${i.item_name}`" @click="add(i)"><Icon name="plus" :size="20" /></button>
					<button v-else type="button" class="st-round" :aria-label="`เอา ${i.item_name} ออก`" @click="drop(i)"><Icon name="x" :size="18" /></button>
				</div>
				<div v-if="picked(i)" class="st-ctl">
					<QtyBox :model-value="modelValue[i.item_code]" :max="i.stock" :label="`จำนวน ${i.item_name}`" :autofocus="fresh === i.item_code" @update:model-value="set(i, $event)" />
					<button type="button" class="st-all" @click="set(i, i.stock)">ทั้งหมด</button>
				</div>
			</div>
		</div>
		<button v-if="shown.length < found.length" type="button" class="m-more" @click="more += 60">ดูเพิ่มอีก {{ num(found.length - shown.length) }} อย่าง</button>
		<slot name="foot" />
	</div>
</template>

<script setup>
import { computed, ref } from "vue";
import Icon from "../../shared/components/Icon.vue";
import FindBox from "./FindBox.vue";
import QtyBox from "./QtyBox.vue";
import { num } from "../../shared/api.js";
import { matches } from "../../shared/table.js";
import { round3 } from "./store.js";

const props = defineProps({ modelValue: { type: Object, required: true }, items: { type: Array, required: true }, left_label: { type: String, default: "เหลือ" }, cap: { type: Number, default: 60 } });
const emit = defineEmits(["update:modelValue"]);
const txt = ref("");
const more = ref(props.cap);
const fresh = ref("");
const picked = (i) => props.modelValue[i.item_code] !== undefined;
const over = (i) => picked(i) && props.modelValue[i.item_code] > i.stock;
const found = computed(() => props.items.filter((i) => matches(txt.value, i.item_name, i.item_code)));
// ที่เลือกไว้ต้องเห็นเสมอ แม้อยู่นอกจำนวนแถวที่แสดง
const shown = computed(() => found.value.filter((i, n) => n < more.value || picked(i)));
const set = (i, qty) => emit("update:modelValue", { ...props.modelValue, [i.item_code]: qty });
function add(i) {
	fresh.value = i.item_code;
	set(i, Math.min(1, i.stock));
}
function drop(i) {
	const next = { ...props.modelValue };
	delete next[i.item_code];
	emit("update:modelValue", next);
}
</script>
