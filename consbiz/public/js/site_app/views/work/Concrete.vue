<template>
	<div>
		<TopBar title="คอนกรีต" :subtitle="state.project?.project_name">
			<template #actions>
				<button
					v-if="!wide || (data && !data.construction_management)"
					type="button"
					class="ss-icon-btn"
					:class="{ 'is-spinning': loading }"
					aria-label="โหลดใหม่"
					@click="load"
				>
					<Icon name="refresh" :size="20" />
				</button>
				<a
					v-if="!wide && data?.construction_management"
					class="ss-icon-btn"
					:href="excel_url"
					:title="`ดาวน์โหลด Excel (${month_label})`"
					:aria-label="`ดาวน์โหลด Excel (${month_label})`"
					><Icon name="download" :size="20"
				/></a>
			</template>
		</TopBar>

		<div class="ss-content">
			<Skeleton v-if="data === null" />
			<Empty
				v-else-if="!data.construction_management"
				icon="layers"
				title="โครงการนี้ยังไม่มีแผนงาน"
				text="บันทึกคอนกรีตต้องอ้างงาน (WBS) ในแผนงานก่อสร้าง"
			/>
			<template v-else>
				<div class="ss-stats" :class="wide ? 'ss-stats--3' : 'ss-stats--2'">
					<KpiCard
						:label="month ? month_label : 'เดือนนี้'"
						:value="num(month_total)"
						unit="คิว"
						icon="calendar"
						tone="orange"
						:zero="!month_total"
						:note="
							wide
								? confirmed_note(month_docs)
								: `${num(month_docs.length)} จุด · ${num(month_trucks)} คัน`
						"
					/>
					<KpiCard
						label="ทั้งโครงการ"
						:value="num(project_total.qty)"
						unit="คิว"
						icon="truck"
						tone="orange"
						:zero="!project_total.qty"
						:note="
							project_total.confirmed !== project_total.qty
								? `ยืนยันแล้ว ${num(project_total.confirmed)} คิว`
								: ''
						"
					/>
					<KpiCard
						v-if="wide"
						label="จุดที่เท"
						:value="num(docs.length)"
						unit="จุด"
						icon="flag"
						tone="orange"
						:zero="!docs.length"
						:note="drafts ? `ร่าง ${num(drafts)} จุด รอยืนยัน` : ''"
					/>
				</div>

				<ListHead
					v-if="wide"
					model-value="all"
					:tabs="[{ value: 'all', label: 'ใบเทคอนกรีต', count: data.docs.length }]"
					v-model:search="txt"
					search_placeholder="ค้นหางาน WBS หรือตำแหน่ง"
					:loading="loading"
					:create="boot.can.concrete ? 'เทคอนกรีต' : ''"
					:filter_count="month ? 1 : 0"
					@filters="filter_sheet = true"
					@clear-filters="month = ''"
					@refresh="load"
					@create="go('concrete-form')"
				>
					<template #tools>
						<a
							class="ss-icon-btn"
							:href="excel_url"
							title="Excel รายงานการใช้คอนกรีตของเดือน"
							aria-label="Excel รายงานการใช้คอนกรีตของเดือน"
							><Icon name="file" :size="17"
						/></a>
					</template>
					<template #filters>
						<MonthNav v-model="month" clearable />
					</template>
				</ListHead>
				<!-- มือถือ: ค้นหา + ปุ่มตัวกรอง (เดือนอยู่ใน sheet ตัวกรอง) แบบ DocList -->
				<div v-else class="ss-toolbar">
					<label class="ss-toolbar-search">
						<Icon name="search" :size="17" />
						<input v-model="txt" type="search" placeholder="ค้นหางาน WBS หรือตำแหน่ง" />
					</label>
					<FilterButton
						:count="month ? 1 : 0"
						@open="filter_sheet = true"
						@clear="month = ''"
					/>
				</div>

				<Empty
					v-if="!data.docs.length && !project_total.count"
					icon="truck"
					title="ยังไม่มีบันทึกการเท"
					text="กดปุ่ม + เพื่อเริ่มบันทึกการเทจุดแรก"
				/>
				<Empty
					v-else-if="!data.docs.length"
					icon="calendar"
					:title="`ไม่มีการเทคอนกรีต${month_label}`"
					text="เลือกเดือนอื่นด้านบน"
				/>
				<Empty v-else-if="!shown_docs.length" icon="search" title="ไม่พบรายการ" />
				<DataTable
					v-else-if="wide"
					:rows="shown_docs"
					:columns="COLUMNS"
					@open="(d) => go('concrete-form', { name: d.name })"
				>
					<template #name="{ row }">
						<span class="ss-doc-no">{{ row.name }}</span>
						<span class="ss-doc-meta"
							><span v-if="row.docstatus === 0" class="ss-tag tone-amber">ร่าง</span
							><span v-else class="ss-tag tone-green">ยืนยันแล้ว</span></span
						>
					</template>
					<template #task_name="{ row }">
						<span
							class="ss-cell-main"
							:title="[row.wbs, row.task_name].filter(Boolean).join(' ')"
							>{{ [row.wbs, row.task_name].filter(Boolean).join(" ") }}</span
						>
						<small v-if="row.location">{{ row.location }}</small>
					</template>
					<template #date="{ row }">{{ thai_date(row.date, { year: true }) }}</template>
					<template #concrete_item_name="{ row }">{{ row.concrete_item_name }}</template>
					<template #total_qty="{ row }"
						><b>{{ num(row.total_qty) }}</b></template
					>
					<template #planned_qty="{ row }">{{
						row.planned_qty ? num(row.planned_qty) : "—"
					}}</template>
					<template #employer_qty="{ row }">{{
						row.employer_qty ? num(row.employer_qty) : "—"
					}}</template>
				</DataTable>
				<div v-else class="ss-list">
					<!-- การ์ดแบบ DocCard: งาน + สถานะ / วันที่ WBS ตำแหน่ง + ปริมาณ / คัน แผน ผู้ว่าจ้าง คอนกรีต -->
					<button
						v-for="(d, i) in shown_docs"
						:key="d.name"
						type="button"
						class="ss-card ss-concrete-card"
						:style="{ '--i': i % 30 }"
						@click="go('concrete-form', { name: d.name })"
					>
						<div class="ss-doc-row">
							<span class="ss-doc-title">{{ d.task_name || d.wbs }}</span>
							<span v-if="d.docstatus === 0" class="ss-tag tone-amber">ร่าง</span>
							<span v-else class="ss-tag tone-green">ยืนยันแล้ว</span>
						</div>
						<div class="ss-doc-row is-sub">
							<span class="ss-doc-meta">{{
								[thai_date(d.date), d.wbs, d.location].filter(Boolean).join(" · ")
							}}</span>
							<b class="ss-doc-money">{{ num(d.total_qty) }} <small>คิว</small></b>
						</div>
						<div class="ss-chips">
							<span class="ss-chip"><Icon name="truck" :size="13" /> {{ d.ticket_count }} คัน</span>
							<span
								v-if="d.planned_qty"
								class="ss-chip"
								:class="{ 'ss-text-danger': d.total_qty > d.planned_qty * 1.05 }"
								>แผน {{ num(d.planned_qty) }}</span
							>
							<span v-if="d.employer_qty" class="ss-tag tone-violet"
								>ผู้ว่าจ้าง {{ num(d.employer_qty) }}</span
							>
							<span v-if="d.concrete_item_name" class="ss-chip ss-concrete-item">{{
								d.concrete_item_name
							}}</span>
						</div>
					</button>
				</div>
			</template>
		</div>

		<Sheet :open="filter_sheet" title="ตัวกรอง" @close="filter_sheet = false">
			<div class="ss-form">
				<div class="ss-field">
					<span class="ss-field-label">เดือนที่เท</span>
					<DateInput
						:model-value="month"
						@update:model-value="(v) => (month = v ? String(v).slice(0, 7) : '')"
						picker="month"
						label="เดือนที่เท"
						placeholder="ทุกเดือน"
						clearable
					/>
				</div>
			</div>
			<template #footer>
				<button type="button" class="ss-btn ss-btn--ghost" @click="month = ''">ล้าง</button>
				<button
					type="button"
					class="ss-btn ss-btn--primary ss-grow"
					@click="filter_sheet = false"
				>
					ดู {{ shown_docs.length }} รายการ
				</button>
			</template>
		</Sheet>

		<Teleport to="#ss-layer">
			<Transition name="ss-pop">
				<button
					v-if="data?.construction_management && !wide && boot.can.concrete"
					type="button"
					class="ss-fab"
					@click="go('concrete-form')"
				>
					<Icon name="plus" :size="26" :stroke="2.6" />
					<span>เทคอนกรีต</span>
				</button>
			</Transition>
		</Teleport>
	</div>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import FilterButton from "../../../shared/components/FilterButton.vue";
import MonthNav from "../../../shared/components/MonthNav.vue";
import Sheet from "../../../shared/components/Sheet.vue";
import DateInput from "../../../shared/components/DateInput.vue";
import Icon from "../../../shared/components/Icon.vue";
import TopBar from "../../../shared/components/TopBar.vue";
import Skeleton from "../../../shared/components/Skeleton.vue";
import Empty from "../../../shared/components/Empty.vue";
import DataTable from "../../../shared/components/DataTable.vue";
import ListHead from "../../../shared/components/ListHead.vue";
import KpiCard from "../../../shared/components/KpiCard.vue";
import { matches, use_wide } from "../../../shared/table.js";
import {
	call,
	go,
	num,
	show_error,
	state,
	thai_date,
	today,
	boot,
	replace_params,
} from "../../../shared/api.js";

const COLUMNS = [
	{ key: "name", label: "เลขที่", sort: true, class: "col-no" },
	{ key: "task_name", label: "งาน", sort: true, class: "col-subject" },
	{ key: "date", label: "วันที่เท", sort: true, class: "col-date is-date" },
	// ชื่อคอนกรีตแสดงเต็ม (ไม่ตัด …) คอลัมน์งานรับที่เหลือ
	{ key: "concrete_item_name", label: "คอนกรีต", sort: true, class: "col-nowrap" },
	{ key: "total_qty", label: "ปริมาณ (คิว)", sort: true, class: "is-num" },
	{ key: "ticket_count", label: "จำนวนคัน", sort: true, class: "is-num" },
	{ key: "planned_qty", label: "ตามแผน", sort: true, class: "is-num col-wide" },
	{ key: "employer_qty", label: "ผู้ว่าจ้าง", sort: true, class: "is-num col-wide" },
];

const data = ref(null);
const loading = ref(false);
const wide = use_wide();
const txt = ref("");
const filter_sheet = ref(false);

// เดือนที่เลือก (?month=YYYY-MM ค่าเริ่มต้นเดือนนี้) กรองรายการ + KPI + Excel ของเดือนนั้น
// ล้างเดือน = "" (URL ?month=all) แสดงทุกใบของโครงการ Excel = ทั้งโครงการ
const saved = state.route.params.month || "";
const month = ref(
	saved === "all" ? "" : /^\d{4}-(0[1-9]|1[0-2])$/.test(saved) ? saved : today().slice(0, 7)
);
const month_label = computed(() => {
	if (!month.value) return "ทุกเดือน";
	const [y, m] = month.value.split("-").map(Number);
	return new Intl.DateTimeFormat("th-TH", { month: "long", year: "numeric" }).format(
		new Date(y, m - 1, 1)
	);
});
const excel_url = computed(
	() =>
		`/api/method/consbiz.store_app.export_concrete?${new URLSearchParams({
			project: state.project.name,
			...(month.value ? { month: month.value } : {}),
		})}`
);

// ตัวเลขสรุปนับทั้งใบร่างและใบที่ยืนยันแล้ว (ใบร่างคือการเทที่เกิดขึ้นจริงแต่ยังไม่ได้กดยืนยัน)
const docs = computed(() => data.value?.docs || []);
const project_total = computed(() => data.value?.project_total || { qty: 0, confirmed: 0, count: 0 });
const sum_qty = (rows) => rows.reduce((s, d) => s + (d.total_qty || 0), 0);
// ล้างเดือนแล้ว: การ์ดแรก = เดือนนี้ (คิดจากทุกใบที่โหลดมา)
const month_docs = computed(() =>
	month.value ? docs.value : docs.value.filter((d) => String(d.date).slice(0, 7) === today().slice(0, 7))
);
const month_total = computed(() => sum_qty(month_docs.value));
const month_trucks = computed(() => month_docs.value.reduce((s, d) => s + (d.ticket_count || 0), 0));
const drafts = computed(() => docs.value.filter((d) => d.docstatus === 0).length);
function confirmed_note(rows) {
	if (!rows.some((d) => d.docstatus === 0)) return "";
	return `ยืนยันแล้ว ${num(sum_qty(rows.filter((d) => d.docstatus === 1)))} คิว`;
}
const shown_docs = computed(() =>
	(data.value?.docs || []).filter((row) =>
		matches(txt.value, row.task_name, row.wbs, row.location, row.name)
	)
);

// เปลี่ยนเดือนเร็ว ๆ: ใช้ผลของคำขอล่าสุดเท่านั้น
let seq = 0;
async function load() {
	const mine = ++seq;
	loading.value = true;
	try {
		const result = await call("get_concrete", {
			project: state.project.name,
			month: month.value || null,
		});
		if (mine === seq) data.value = result;
	} catch (error) {
		if (mine === seq) {
			show_error(error);
			data.value ??= { docs: [] };
		}
	} finally {
		if (mine === seq) loading.value = false;
	}
}
load();
watch(month, () => {
	replace_params("concrete", { month: month.value || "all" });
	load();
});
</script>
