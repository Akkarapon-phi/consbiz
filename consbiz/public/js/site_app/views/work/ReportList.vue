<!-- ตารางรายงานประจำวัน / ขออนุมัติปฏิบัติงาน (จอ ≥768) เลือกหลายแถวแล้วพิมพ์เป็น PDF ไฟล์เดียว
     ข้อมูลจาก site_app.get_report_list โหลดครบแล้ว DataTable แบ่งหน้าในเครื่อง ดู DESIGN.md "ตารางเลือกหลายแถว" -->
<template>
	<ListHead
		:model-value="tab"
		:tabs="tabs"
		:search="search"
		search_placeholder="ค้นหาเลขที่ ผู้จัดทำ หรือปัญหา"
		:loading="loading"
		:filter_count="filter_count"
		@filters="filter_sheet = true"
		@clear-filters="clear_filters"
		:create="can_create ? (kind === 'dr' ? 'เขียนรายงาน' : 'ขออนุมัติปฏิบัติงาน') : ''"
		@update:model-value="$emit('update:tab', $event)"
		@update:search="$emit('update:search', $event)"
		@refresh="load"
		@create="go('report-form', { kind, name: 'new', date: today() })"
	>
		<template #filters>
			<SelectBox
				v-for="f in filter_fields"
				:key="f.key"
				v-model="picked[f.key]"
				variant="tool"
				:label="f.label"
				:options="f.options"
			/>
			<span class="ss-report-range">
				<DateInput v-model="from_date" variant="tool" label="ตั้งแต่วันที่" />
				<span>ถึง</span>
				<DateInput v-model="to_date" variant="tool" label="ถึงวันที่" />
			</span>
		</template>
	</ListHead>

	<Sheet :open="filter_sheet" title="ตัวกรอง" @close="filter_sheet = false">
		<div class="ss-form">
			<div v-for="f in filter_fields" :key="f.key" class="ss-field">
				<span class="ss-field-label">{{ f.label }}</span>
				<div class="ss-choices">
					<button
						v-for="o in f.options"
						:key="o.value"
						type="button"
						class="ss-choice"
						:class="{ 'is-active': picked[f.key] === o.value }"
						:aria-pressed="picked[f.key] === o.value"
						@click="picked[f.key] = o.value"
					>
						{{ o.label }}
					</button>
				</div>
			</div>
			<div class="ss-field">
				<span class="ss-field-label">ช่วงวันที่</span>
				<div class="ss-form-row">
					<DateInput v-model="from_date" label="ตั้งแต่" placeholder="ตั้งแต่" clearable />
					<DateInput v-model="to_date" label="ถึง" placeholder="ถึง" clearable />
				</div>
			</div>
		</div>
		<template #footer>
			<button type="button" class="ss-btn ss-btn--ghost" @click="clear_filters">ล้าง</button>
			<button type="button" class="ss-btn ss-btn--primary ss-grow" @click="filter_sheet = false">
				ดู {{ shown.length }} รายการ
			</button>
		</template>
	</Sheet>

	<Skeleton v-if="data === null" />
	<Empty
		v-else-if="data === false"
		icon="layers"
		title="โครงการนี้ยังไม่มีแผนงาน"
		text="รายงานประจำวันต้องอ้างแผนงานก่อสร้างของโครงการ"
	/>
	<Empty
		v-else-if="!shown.length"
		:icon="kind === 'dr' ? 'clipboard' : 'send'"
		:title="data.rows.length ? 'ไม่พบรายการ' : 'ยังไม่มีเอกสาร'"
	/>
	<DataTable
		v-else
		v-model:selected="selected"
		selectable
		:rows="shown"
		:columns="kind === 'dr' ? REPORT_COLUMNS : REQUEST_COLUMNS"
		@open="(r) => go('report-view', { kind, name: r.name })"
	>
		<template #name="{ row }">
			<span class="ss-doc-no">{{ row.name }}</span>
			<span class="ss-doc-meta">
				<span class="ss-tag" :class="`tone-${row.status_tone}`">{{ row.status_label }}</span>
			</span>
		</template>
		<template #date="{ row }">{{ thai_date(row.date, { year: true }) }}</template>
		<template #today_progress="{ row }">{{ pct(row.today_progress) }}%</template>
		<template #cumulative_progress="{ row }">{{ pct(row.cumulative_progress) }}%</template>
		<template #expected_progress="{ row }">{{ pct(row.expected_progress) }}%</template>
		<template #problems="{ row }">
			<span class="ss-cell-main" :title="row.problems">{{ row.problems }}</span>
		</template>
		<template #requested_by="{ row }">
			<span class="ss-cell-main" :title="row.requested_by">{{ row.requested_by }}</span>
		</template>
	</DataTable>

	<Teleport to="#ss-layer">
		<Transition name="ss-bar">
			<div v-if="selected.size" class="ss-bottom-bar ss-bulk-bar">
				<span class="ss-bar-summary">
					เลือก <b>{{ selected.size }}</b> รายการ
					<small v-if="over_limit"> · พิมพ์ได้ครั้งละไม่เกิน {{ data.print_limit }} รายการ</small>
					<small v-else-if="printable.length < selected.size">
						· ร่างพิมพ์ไม่ได้ {{ selected.size - printable.length }} รายการ</small
					>
				</span>
				<button type="button" class="ss-btn ss-btn--ghost" @click="selected = new Set()">
					ยกเลิกเลือก
				</button>
				<button
					type="button"
					class="ss-btn ss-btn--primary"
					:disabled="!printable.length || over_limit"
					@click="pdf_open = true"
				>
					<Icon name="printer" :size="16" /> พิมพ์ ({{ printable.length }})
				</button>
			</div>
		</Transition>
	</Teleport>

	<PdfViewer
		:open="pdf_open"
		:url="pdf_url"
		:name="`${title} ${printable.length} รายการ`"
		:title="title"
		@close="pdf_open = false"
	/>
</template>

<script setup>
import { computed, onBeforeUnmount, reactive, ref, watch } from "vue";
import Sheet from "../../../shared/components/Sheet.vue";
import SelectBox from "../../../shared/components/SelectBox.vue";
import Icon from "../../../shared/components/Icon.vue";
import Skeleton from "../../../shared/components/Skeleton.vue";
import Empty from "../../../shared/components/Empty.vue";
import DataTable from "../../../shared/components/DataTable.vue";
import DateInput from "../../../shared/components/DateInput.vue";
import PdfViewer from "../../../shared/components/PdfViewer.vue";
import ListHead from "../../../shared/components/ListHead.vue";
import { matches } from "../../../shared/table.js";
import { boot, call, go, show_error, state, thai_date, today } from "../../../shared/api.js";

const props = defineProps({
	kind: { type: String, required: true }, // dr / drq
	tab: String,
	tabs: Array,
	search: String,
});
defineEmits(["update:tab", "update:search"]);

const REPORT_COLUMNS = [
	{ key: "name", label: "เลขที่", sort: true, class: "col-no" },
	{ key: "date", label: "วันที่", sort: true, class: "col-date is-date" },
	{ key: "owner_name", label: "ผู้จัดทำ", sort: true, class: "col-date" },
	{ key: "weather", label: "สภาพอากาศ", sort: true, class: "col-date col-wide" },
	{ key: "problems", label: "ปัญหา/อุปสรรค", class: "col-subject" },
	{ key: "today_progress", label: "วันนี้", sort: true, class: "is-num" },
	{ key: "cumulative_progress", label: "สะสม", sort: true, class: "is-num" },
];
const REQUEST_COLUMNS = [
	{ key: "name", label: "เลขที่", sort: true, class: "col-no" },
	{ key: "date", label: "วันที่", sort: true, class: "col-date is-date" },
	{ key: "requested_by", label: "ผู้ขออนุมัติ", sort: true, class: "col-subject" },
	{ key: "owner_name", label: "ผู้จัดทำ", sort: true, class: "col-date col-wide" },
	{ key: "expected_progress", label: "คาดว่าสะสม", sort: true, class: "is-num" },
];

const doctype = computed(() => (props.kind === "dr" ? "Daily Report" : "Daily Request"));
const title = computed(() => (props.kind === "dr" ? "รายงานประจำวัน" : "ขออนุมัติปฏิบัติงาน"));
const can_create = computed(() =>
	props.kind === "dr" ? boot.can.daily_report : boot.can.daily_request
);

const data = ref(null); // null = กำลังโหลด, false = ไม่มีแผนงาน
const loading = ref(false);
const from_date = ref("");
const to_date = ref("");
const selected = ref(new Set());
const pdf_open = ref(false);

const pct = (value) => (Number(value) || 0).toLocaleString("th-TH", { maximumFractionDigits: 2 });

// ตัวกรองแบบเลือก: ตัวเลือกมาจากค่าที่มีจริงในรายการ "" = ทั้งหมด
const FILTERS =
	props.kind === "dr"
		? [
				{ key: "status_label", label: "สถานะ", all: "ทุกสถานะ" },
				{ key: "owner_name", label: "ผู้จัดทำ", all: "ผู้จัดทำทุกคน" },
				{ key: "weather", label: "สภาพอากาศ", all: "ทุกสภาพอากาศ" },
		  ]
		: [
				{ key: "status_label", label: "สถานะ", all: "ทุกสถานะ" },
				{ key: "requested_by", label: "ผู้ขออนุมัติ", all: "ผู้ขออนุมัติทุกคน" },
		  ];
const picked = reactive(Object.fromEntries(FILTERS.map((f) => [f.key, ""])));
const filter_sheet = ref(false);
const filter_fields = computed(() =>
	FILTERS.map((f) => ({
		...f,
		options: [
			{ value: "", label: f.all },
			...[...new Set((data.value?.rows || []).map((r) => r[f.key]).filter(Boolean))]
				.sort((a, b) => a.localeCompare(b, "th"))
				.map((v) => ({ value: v, label: v })),
		],
	}))
);
const filter_count = computed(
	() =>
		FILTERS.filter((f) => picked[f.key]).length + (from_date.value || to_date.value ? 1 : 0)
);
function clear_filters() {
	for (const f of FILTERS) picked[f.key] = "";
	from_date.value = "";
	to_date.value = "";
}

const shown = computed(() =>
	(data.value?.rows || []).filter(
		(r) =>
			FILTERS.every((f) => !picked[f.key] || r[f.key] === picked[f.key]) &&
			(!from_date.value || String(r.date) >= from_date.value) &&
			(!to_date.value || String(r.date) <= to_date.value) &&
			matches(props.search, r.name, r.owner_name, r.requested_by, r.problems, r.weather)
	)
);

// เอกสารเรียงตามวันที่ในไฟล์ ไม่ว่าเลือกตอนเรียงคอลัมน์ไหน
const printable = computed(() =>
	shown.value
		.filter((r) => selected.value.has(r.name) && (r.docstatus === 1 || data.value.can_print_draft))
		.sort((a, b) => String(a.date).localeCompare(String(b.date)) || a.name.localeCompare(b.name))
);
const over_limit = computed(() => printable.value.length > (data.value?.print_limit || 0));
const pdf_url = computed(
	() =>
		`/api/method/consbiz.site_app.reports_pdf?doctype=${encodeURIComponent(
			doctype.value
		)}&names=${encodeURIComponent(JSON.stringify(printable.value.map((r) => r.name)))}`
);

// เปลี่ยนตัวกรองแล้วล้างที่เลือก: ไม่ให้พิมพ์เอกสารที่มองไม่เห็นในตาราง
watch([from_date, to_date, () => ({ ...picked }), () => props.search], () => (selected.value = new Set()));

let request_id = 0;
let alive = true;
onBeforeUnmount(() => (alive = false));
async function load() {
	const id = ++request_id;
	loading.value = true;
	try {
		const result = await call("consbiz.site_app.get_report_list", {
			project: state.project.name,
			kind: props.kind,
		});
		if (alive && id === request_id) {
			data.value = result || false;
			selected.value = new Set();
		}
	} catch (error) {
		show_error(error);
		if (id === request_id) data.value ??= { rows: [], can_print_draft: false, print_limit: 0 };
	} finally {
		if (id === request_id) loading.value = false;
	}
}
load();
</script>
