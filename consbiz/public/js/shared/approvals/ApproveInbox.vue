<!-- โมดูลอนุมัติ = ที่รวมเอกสารรออนุมัติของทุกโมดูล เมนูย่อย = โมดูล (approve = ทุกโมดูล, approve-<โมดูล> เช่น approve-hr)
     tab = ชนิดเอกสาร, ปุ่มสลับ รออนุมัติ / พิจารณาแล้ว (31 วัน) อยู่ขวาของแถบ tab (มือถือ = เหนือ tab)
     แต่ละโมดูลอนุมัติในหน้าของตัวเองได้ด้วย ApprovalSheet ชุดเดียวกัน
     ชนิด (KINDS ตรงกับ consbiz/approvals.py): ใบลา / ลงเวลา / ใบเบิก / ใบเคลียร์-สำรองจ่าย แต่ละชนิดเห็นตามสิทธิ์ (boot.can.approve_<ชนิด>)
     แตะรายการ = แผงรายละเอียด + อนุมัติ/ไม่อนุมัติ (ไม่อนุมัติต้องมีเหตุผล) params.name = เปิดเอกสารนั้นทันที (จากการแจ้งเตือน) -->
<template>
	<div>
		<TopBar :title="page_title" no_project>
			<template #actions>
				<button
					v-if="!wide"
					type="button"
					class="ss-icon-btn"
					:class="{ 'is-spinning': loading }"
					aria-label="โหลดใหม่"
					@click="load"
				>
					<Icon name="refresh" :size="20" />
				</button>
			</template>
		</TopBar>

		<div class="ss-content">
			<ListHead
				v-if="wide"
				v-model="tab"
				:tabs="tabs"
				:loading="loading"
				@refresh="load"
			>
				<template #tools>
					<Segmented v-model="mode" :options="MODES" />
				</template>
			</ListHead>
			<Segmented v-if="!wide" v-model="mode" :options="MODES" />
			<div v-if="!wide" class="ss-tabs">
				<button
					v-for="t in tabs"
					:key="t.value"
					type="button"
					class="ss-tab"
					:class="{ 'is-active': tab === t.value }"
					@click="tab = t.value"
				>
					{{ t.label }} <span class="ss-tab-count">{{ t.count }}</span>
				</button>
			</div>

			<Skeleton v-if="data === null" :rows="4" />
			<Empty
				v-else-if="!shown.length"
				icon="clipboard-check"
				:title="history ? 'ยังไม่มีเอกสารที่พิจารณาแล้ว' : 'ไม่มีเอกสารรออนุมัติ'"
				:text="history ? 'แสดงย้อนหลัง 31 วัน' : ''"
			/>
			<div v-else class="ss-list">
				<button
					v-for="(item, i) in shown"
					:key="item.key"
					type="button"
					class="ss-card ss-card--row"
					:style="{ '--i': Math.min(i, 20) }"
					@click="open(item)"
				>
					<span class="ss-avatar" :class="`tone-${tone(item.row.employee)}`">{{ initials(item.row.employee_name) }}</span>
					<span class="ss-card-main">
						<span class="ss-card-title">{{ item.row.employee_name }}</span>
						<span class="ss-card-meta">
							<span class="ss-tag" :class="`tone-${KINDS[item.kind].tone}`">{{ item.title }}</span>
							{{ item.sub }}
						</span>
					</span>
					<span class="ss-leave-side">
						<b v-if="item.amount != null" class="ss-money">{{ money(item.amount) }}</b>
						<span v-if="item.status" class="ss-tag" :class="`tone-${item.status.tone}`">{{ item.status.label }}</span>
					</span>
				</button>
			</div>
		</div>

		<ApprovalSheet :item="viewing" :history="history" @close="viewing = null" @done="on_done" />
	</div>
</template>

<script>
// รายการล่าสุดของแต่ละเมนู: กลับเข้ามาเห็นทันที แล้วโหลดของใหม่ทับ
const cache = {};
</script>

<script setup>
import { computed, inject, ref, watch } from "vue";
import Icon from "../components/Icon.vue";
import TopBar from "../components/TopBar.vue";
import Skeleton from "../components/Skeleton.vue";
import Empty from "../components/Empty.vue";
import Segmented from "../components/Segmented.vue";
import ApprovalSheet from "./ApprovalSheet.vue";
import ListHead from "../components/ListHead.vue";
import { inbox_items, KINDS, kinds_of, MODULES } from "./kinds.js";
import { open_doc } from "../docs/kinds.js";
import { use_wide } from "../table.js";
import { boot, call, initials, money, replace_params, show_error, state, tone } from "../api.js";

const reload_summary = inject("reload_summary");
const params = state.route.params;
const MODES = [
	{ value: "pending", label: "รออนุมัติ" },
	{ value: "done", label: "พิจารณาแล้ว" },
];
const mode = ref("pending");
const history = computed(() => mode.value === "done");
// approve-hr = เฉพาะโมดูลบุคคล
const module = state.route.view.startsWith("approve-") ? state.route.view.slice(8) : null;
const page_title = module ? `อนุมัติ: ${MODULES[module]?.label || module}` : "อนุมัติทั้งหมด";

const data = ref(cache[module || "all"] || null);
const loading = ref(false);
const wide = use_wide();
const tab = ref("all");
const viewing = ref(null);

const items = computed(() => inbox_items(data.value, { history: history.value, module }));
const tabs = computed(() => [
	{ value: "all", label: "ทั้งหมด", count: items.value.length },
	...kinds_of(module)
		.filter((kind) => boot.can?.[`approve_${kind}`])
		.map((kind) => ({ value: kind, label: KINDS[kind].label, count: items.value.filter((i) => i.kind === kind).length })),
]);
const shown = computed(() => items.value.filter((i) => tab.value === "all" || i.kind === tab.value));

let linked = false; // เปิดใบจากการแจ้งเตือนแล้ว
async function load() {
	loading.value = true;
	const asked = mode.value;
	try {
		const result = await call(history.value ? "consbiz.approvals.get_history" : "consbiz.approvals.get_inbox", { module });
		if (asked === "pending") cache[module || "all"] = result;
		// สลับ รออนุมัติ/พิจารณาแล้ว ระหว่างโหลด: ทิ้งผลของโหมดเดิม
		if (asked !== mode.value) return;
		data.value = result;
		if (params.name && !linked) {
			linked = true;
			const item = items.value.find((i) => i.row.name === params.name);
			// กลับเข้าเมนูนี้อีกครั้งไม่ต้องเปิดใบเดิมซ้ำ
			replace_params(state.route.view, {});
			if (item) open(item);
		}
	} catch (error) {
		if (asked !== mode.value) return;
		show_error(error);
		data.value ??= {};
	} finally {
		if (asked === mode.value) loading.value = false;
	}
}
load();
// กลับมาจากหน้าเอกสารที่เพิ่งอนุมัติ: ตัวเลขบนเมนูต้องตรงกับรายการ
if (state.summaries.approve) reload_summary?.("approve");
watch(mode, () => {
	data.value = (!history.value && cache[module || "all"]) || null;
	tab.value = "all";
	load();
});

// เอกสารจัดซื้อ: เปิดหน้าเอกสารในหมวดของมัน ชนิดอื่น: แผงรายละเอียด + อนุมัติในหน้านี้
const open = (item) => {
	if (KINDS[item.kind].page) open_doc(item.kind, item.row.name);
	else viewing.value = item;
};

async function on_done() {
	viewing.value = null;
	reload_summary?.("approve");
	await load();
}
</script>
