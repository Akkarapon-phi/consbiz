<!-- นำเข้ารายการ BOQ จาก Excel (แยกจาก BoqForm.vue) -->
<template>
	<Sheet :open="!!imported" title="นำเข้าจาก Excel" full @close="emit('close')">
		<template v-if="imported">
			<Segmented v-model="import_mode" :options="IMPORT_MODES" />
			<p class="ss-muted">
				พบ {{ imported.items.length }} แถว ตรงกับ BOQ Item
				{{ imported.items.filter((x) => x.match === "exact").length }} แถว
				<template v-if="review.length"> ต้องตรวจ {{ review.length }} แถว</template>
			</p>
			<div v-for="item in review" :key="item.row_no" class="ss-boq-review">
				<div class="ss-boq-review-name">
					<b>{{ item.row_no }}. {{ item.row.item_name }}</b>
					<small
						>{{ item.row.quantity }} {{ item.row.uom
						}}<template v-if="item.note"> · {{ item.note }}</template></small
					>
				</div>
				<SelectBox
					v-model="item.item_code"
					variant="tool"
					label="BOQ Item"
					:options="
						item.suggestions.map((s) => ({
							value: s.item_code,
							label: `${s.item_name} (${Math.round(s.score * 100)}%)`,
						}))
					"
					placeholder="ไม่ผูก BOQ Item"
					:disabled="!!item.create"
				/>
				<label class="ss-checkline">
					<input
						v-model="item.create"
						type="checkbox"
						:true-value="1"
						:false-value="0"
						@change="item.create && (item.item_code = null)"
					/>
					<span>สร้างใหม่</span>
				</label>
			</div>
		</template>
		<template #footer>
			<button
				type="button"
				class="ss-btn ss-btn--primary ss-btn--block ss-btn--lg"
				:disabled="busy"
				@click="finish_import"
			>
				นำเข้า {{ imported?.items.length }} รายการ
			</button>
		</template>
	</Sheet>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import Segmented from "../../../shared/components/Segmented.vue";
import SelectBox from "../../../shared/components/SelectBox.vue";
import Sheet from "../../../shared/components/Sheet.vue";
import { post, show_error } from "../../../shared/api.js";

const props = defineProps({
	imported: { type: Object, default: null },
	has_rows: Boolean,
	excel_api: { type: String, required: true },
});
const emit = defineEmits(["close", "applied"]);

const IMPORT_MODES = [
	{ value: "append", label: "ต่อท้ายรายการเดิม" },
	{ value: "replace", label: "แทนที่ทั้งหมด" },
];

const import_mode = ref("append");
const busy = ref(false);
const review = computed(() =>
	(props.imported?.items || []).filter((x) => ["suggest", "none"].includes(x.match))
);

watch(
	() => props.imported,
	(value) => {
		if (value) import_mode.value = props.has_rows ? "append" : "replace";
	}
);

async function finish_import() {
	busy.value = true;
	try {
		const { items, info, warnings } = props.imported;
		const created = await post(`${props.excel_api}.apply_boq_matches`, {
			items: items.map(({ row, missing, item_code, create }) => ({
				row,
				missing,
				item_code,
				create,
			})),
		});
		emit("applied", {
			created,
			info,
			warnings,
			replace: import_mode.value === "replace",
		});
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
	}
}
</script>
