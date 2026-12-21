<!-- แถวตัวกรองละเอียด: ฟิลด์ → เงื่อนไข → ค่า (ช่องค่าเปลี่ยนตามชนิดฟิลด์) v-model = [{field, op, value}] -->
<template>
	<div class="ss-frows">
		<div v-for="(row, i) in modelValue" :key="i" class="ss-frow">
			<ComboBox
				class="ss-frow-field"
				input_label="ฟิลด์"
				:model-value="row.field"
				:options="field_options"
				@update:model-value="(key) => key && set_field(i, key)"
			/>
			<!-- SelectBox มีหลาย root: ครอบด้วย div เพื่อให้ได้ class -->
			<div class="ss-frow-op">
				<SelectBox label="เงื่อนไข" :model-value="row.op" :options="op_options(row)" @change="(op) => set_op(i, op)" />
			</div>
			<div class="ss-frow-value">
				<template v-if="!no_value(row.op)">
					<template v-if="type_of(row) === 'date'">
						<template v-if="row.op === 'between'">
							<DateInput label="ตั้งแต่" placeholder="ตั้งแต่" :model-value="row.value?.[0] || null" @update:model-value="(v) => set_range(i, 0, v)" />
							<DateInput label="ถึง" placeholder="ถึง" :model-value="row.value?.[1] || null" @update:model-value="(v) => set_range(i, 1, v)" />
						</template>
						<DateInput v-else label="ค่า" :model-value="row.value || null" @update:model-value="(v) => set(i, { value: v })" />
					</template>
					<ComboBox
						v-else-if="type_of(row) === 'link' && !is_like(row.op)"
						:key="row.field"
						input_label="ค่า"
						:model-value="row.value || null"
						:remote_fn="(txt) => search_link(row, txt)"
						@update:model-value="(v) => set(i, { value: v })"
					/>
					<SelectBox
						v-else-if="type_of(row) === 'select' || type_of(row) === 'check'"
						label="ค่า"
						:model-value="row.value"
						:options="type_of(row) === 'check' ? CHECK : field_of(row)?.options || []"
						@change="(v) => set(i, { value: v })"
					/>
					<input
						v-else
						class="ss-input"
						aria-label="ค่า"
						:type="type_of(row) === 'number' ? 'number' : 'text'"
						:value="row.value"
						@input="set(i, { value: $event.target.value })"
						@keydown.enter.prevent="$emit('submit')"
					/>
				</template>
			</div>
			<button type="button" class="ss-icon-btn ss-frow-remove" aria-label="ลบตัวกรองแถวนี้" @click="remove(i)">
				<Icon name="x" :size="15" />
			</button>
		</div>
		<button type="button" class="ss-link ss-frow-add" @click="$emit('update:modelValue', [...modelValue, blank_row()])">
			<Icon name="plus" :size="15" /> เพิ่มตัวกรอง
		</button>
	</div>
</template>

<script setup>
import { computed } from "vue";
import Icon from "./Icon.vue";
import ComboBox from "./ComboBox.vue";
import SelectBox from "./SelectBox.vue";
import DateInput from "./DateInput.vue";
import { OP_LABELS, blank_row, no_value } from "../filter_rows.js";
import { call } from "../api.js";

const props = defineProps({
	modelValue: { type: Array, required: true },
	// จาก server: [{key, label, type, options, ops}]
	fields: { type: Array, default: () => [] },
});
const emit = defineEmits(["update:modelValue", "submit"]);

const CHECK = [
	{ value: 1, label: "ใช่" },
	{ value: 0, label: "ไม่ใช่" },
];
const field_options = computed(() => props.fields.map((f) => ({ value: f.key, label: f.label })));
const field_of = (row) => props.fields.find((f) => f.key === row.field);
const type_of = (row) => field_of(row)?.type || "text";
const op_options = (row) => (field_of(row)?.ops || ["like"]).map((op) => ({ value: op, label: OP_LABELS[op] }));
const is_like = (op) => op === "like" || op === "not like";

const set = (i, values) =>
	emit(
		"update:modelValue",
		props.modelValue.map((r, n) => (n === i ? { ...r, ...values } : r))
	);
function set_field(i, key) {
	const field = props.fields.find((f) => f.key === key);
	const op = field.ops.includes("like") && field.type === "text" ? "like" : field.ops[0];
	set(i, { field: key, op, value: "" });
}
// ชนิดช่องค่าเปลี่ยน (ช่วงวันที่ / ค้นลิงก์ / พิมพ์คำ) = ล้างค่า
function set_op(i, op) {
	const row = props.modelValue[i];
	const reset = op === "between" || row.op === "between" || (type_of(row) === "link" && is_like(op) !== is_like(row.op));
	set(i, reset ? { op, value: "" } : { op });
}
function set_range(i, n, v) {
	const value = Array.isArray(props.modelValue[i].value) ? [...props.modelValue[i].value] : ["", ""];
	value[n] = v;
	set(i, { value });
}
function remove(i) {
	const rows = props.modelValue.filter((_, n) => n !== i);
	emit("update:modelValue", rows.length ? rows : [blank_row()]);
}
async function search_link(row, txt) {
	const rows = await call("frappe.desk.search.search_link", { doctype: field_of(row).options, txt, page_length: 20 });
	return (rows || []).map((o) => ({ value: o.value, label: o.label || o.value, description: o.description }));
}
</script>
