<!-- หน้าอนุมัติบนมือถือแบบเดิม (ไม่ได้เปิดหน้าตาแบบใหม่): รายการเดียว ใบที่รอนานอยู่บน แตะ = แผงรายละเอียด + อนุมัติ -->
<template>
	<div>
		<TopBar title="อนุมัติ" no_project>
			<template #actions>
				<button type="button" class="ss-icon-btn" :class="{ 'is-spinning': inbox.loading[mode] }" aria-label="โหลดใหม่" @click="load(mode)"><Icon name="refresh" :size="20" /></button>
			</template>
		</TopBar>
		<div class="ss-content">
			<Segmented v-model="mode" :options="MODES" />
			<Skeleton v-if="!inbox[mode] && !inbox.failed[mode]" :rows="4" />
			<LoadError v-else-if="inbox.failed[mode]" title="โหลดรายการไม่สำเร็จ" @retry="load(mode)" />
			<Empty v-else-if="!items.length" icon="clipboard-check" :title="history ? 'ยังไม่มีเอกสารที่พิจารณาแล้ว' : 'ไม่มีเอกสารรออนุมัติ'" :text="history ? 'แสดงย้อนหลัง 31 วัน' : ''" />
			<div v-else class="ap-list">
				<button v-for="i in items" :key="i.key" type="button" class="ap-row" @click="viewing = i">
					<b>{{ i.head }}</b><b v-if="i.amount" class="ap-num">{{ money(i.amount) }}</b>
					<small>{{ KINDS[i.kind].label }} · {{ i.who }}</small>
					<small v-if="history" class="ap-num">{{ i.status?.label }}</small>
					<small v-else class="ap-num" :class="{ 'is-late': i.age > LATE_DAYS }">{{ age_text(i.age) }}</small>
				</button>
			</div>
		</div>
		<ApprovalSheet :item="viewing" :history="history" @close="viewing = null" @done="on_done" />
	</div>
</template>

<script setup>
import { computed, inject, ref, watch } from "vue";
import Empty from "../components/Empty.vue";
import Icon from "../components/Icon.vue";
import LoadError from "../components/LoadError.vue";
import Segmented from "../components/Segmented.vue";
import Skeleton from "../components/Skeleton.vue";
import TopBar from "../components/TopBar.vue";
import ApprovalSheet from "./ApprovalSheet.vue";
import { money } from "../api.js";
import { age_text, KINDS, LATE_DAYS } from "./kinds.js";
import { by_age, inbox, items_of, load, remove } from "./inbox.js";
import { use_opened } from "./use_opened.js";

const props = defineProps({ kind: String, name: String, done: Boolean });
const reload_summary = inject("reload_summary");
const MODES = [
	{ value: "pending", label: "รออนุมัติ" },
	{ value: "done", label: "พิจารณาแล้ว" },
];
const mode = ref(props.done ? "done" : "pending");
const history = computed(() => mode.value === "done");
const items = computed(() => (history.value ? items_of("done") : by_age(items_of("pending"))));
const viewing = ref(null);
use_opened(props.name, (i) => (viewing.value = i));
watch(mode, load);
function on_done({ key }) {
	viewing.value = null;
	remove(key);
	load("pending");
	reload_summary("approve");
}
</script>
