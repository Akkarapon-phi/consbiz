<!-- รายการเอกสารจัดซื้อ/ขาย (kind = ชื่อหน้า: mr/po/pi/qtn/so/si) แบบระบบ SaaS:
     แท็บสถานะ (มีจำนวน) / แถบเครื่องมือ (ค้นหา ช่วงวันที่ คู่ค้า เกินกำหนด ขอบเขต ส่งออก) / ตารางเรียงคอลัมน์ได้ เลือกหลายแถว
     ท้ายตาราง: ยอดรวมทั้งชุดตามตัวกรอง + แบ่งหน้า  มือถือ: การ์ด + ตัวกรองใน sheet + โหลดเพิ่ม -->
<template>
	<div :class="{ 'ss-has-bar': selected.size }">
		<!-- หน้างาน: ปุ่มเลือกโครงการที่แถบบน (รายการเป็นของโครงการที่เลือกเท่านั้น) / ออฟฟิศ: ตัวกรองโครงการในหัวรายการ -->
		<TopBar :title="config.label" :subtitle="subtitle" :no_project="app.project_filter">
			<template v-if="lab_on" #search>
				<button type="button" class="ss-icon-btn" :aria-label="`ค้นหา${config.label}`" :aria-expanded="searching" @click="searching ? close_search() : (searching = true)">
					<Icon name="search" :size="20" />
				</button>
			</template>
			<template #actions>
				<button
					v-if="!wide && !lab_on"
					type="button"
					class="ss-icon-btn"
					:class="{ 'is-spinning': loading }"
					aria-label="โหลดใหม่"
					title="โหลดใหม่"
					@click="reload"
				>
					<Icon name="refresh" :size="20" />
				</button>
				<button
					v-if="!wide && !lab_on && can_create"
					type="button"
					class="ss-btn ss-btn--primary ss-list-create"
					:aria-label="`สร้าง${config.label}`"
					@click="go_doc(kind, 'form', { name: 'new' })"
				>
					<Icon name="plus" :size="18" :stroke="2.6" />
					<span>สร้าง{{ config.label }}</span>
				</button>
			</template>
		</TopBar>

		<!-- มือถือแบบใหม่ (ทดลอง, shared/mobile/) -->
		<template v-if="lab_on">
			<DocListMobile
				v-model="filter"
				v-model:search="search"
				:kind="kind"
				:tabs="lab_tabs"
				:rows="rows"
				:total="total"
				:sums="sums"
				:more="more"
				:loading="loading"
				:failed="failed"
				:searching="searching"
				:placeholder="`ค้นหา${config.label}`"
				:filter_count="filter_count"
				:empty_text="empty_text"
				@close-search="close_search"
				@filters="open_sheet"
				@reload="reload"
				@more="load(true)"
				@clear="clear_all"
			>
				<template v-if="active_filters.length" #chips>
					<div class="ss-active-filters">
						<span v-for="f in active_filters" :key="f.key" class="ss-filter-chip">
							{{ f.label }}
							<button type="button" :aria-label="`ล้าง ${f.label}`" @click="f.clear()"><Icon name="x" :size="13" :stroke="2.6" /></button>
						</span>
						<button type="button" class="ss-link" @click="clear_filters">ล้างทั้งหมด</button>
					</div>
				</template>
			</DocListMobile>
			<CreateFab v-if="can_create" :label="kind === 'po' ? 'สั่งซื้อ' : kind === 'mr' ? 'ขอซื้อ' : 'สร้าง'" :title="`สร้าง${config.label}`" :options="create_options" />
		</template>
		<div v-else class="ss-content ss-list-page">
			<!-- แท็บสถานะ พร้อมจำนวนตามตัวกรองปัจจุบัน -->
			<!-- มือถือ: แท็บสถานะ / จอ ≥768: แท็บอยู่ในหัวรายการ ต่อเป็นการ์ดเดียวกับตาราง -->
			<StatusTabs v-if="!wide" v-model="filter" :options="status_options" class="ss-list-tabs--mobile" />

			<!-- จอ ≥768: หัวรายการกลาง (แท็บ / ส่งออก โหลดใหม่ สร้าง / ค้นหา ตัวกรอง ตัวกรองรวม) -->
			<ListHead
				v-if="wide"
				ref="search_input"
				v-model="filter"
				:tabs="status_options"
				v-model:search="search"
				:search_placeholder="search_placeholder"
				:loading="loading"
				:create="can_create ? `สร้าง${config.label}` : ''"
				:filter_count="advanced.length"
				wrap_filters
				@clear-filters="clear_advanced"
				@refresh="reload"
				@create="go_doc(kind, 'form', { name: 'new' })"
				@filters="open_advanced"
			>
				<template v-if="can_export" #tools>
					<button
						type="button"
						class="ss-icon-btn"
						:disabled="exporting"
						aria-label="ส่งออก CSV"
						title="ส่งออก CSV (ตามตัวกรอง)"
						@click="export_csv()"
					>
						<Icon name="receive" :size="19" />
					</button>
				</template>
				<template #filters>
						<SelectBox
							v-model="range"
							variant="tool"
							label="ช่วงวันที่"
							:options="RANGES"
							placeholder="ทุกวันที่"
						>
							<template #prefix><Icon name="calendar" :size="15" /></template>
						</SelectBox>
						<template v-if="range === 'custom'">
							<DateInput
								v-model="date_from"
								variant="tool"
								label="ตั้งแต่"
								placeholder="ตั้งแต่"
								clearable
							/>
							<DateInput
								v-model="date_to"
								variant="tool"
								label="ถึง"
								placeholder="ถึง"
								clearable
							/>
						</template>
						<Picker
							v-if="config.party"
							v-model="party"
							class="ss-tool-picker"
							:label="config.party"
							:placeholder="`${config.party}ทั้งหมด`"
							:display_value="party_label"
							:remote_fn="search_parties"
							clearable
							@select="(o) => (party_label = o.label)"
						/>
						<button
							v-if="config.due"
							type="button"
							class="ss-tool ss-tool--toggle"
							:class="{ 'is-active': overdue }"
							:aria-pressed="overdue"
							@click="overdue = !overdue"
						>
							<Icon name="alert" :size="15" /> เกินกำหนด
						</button>
						<ProjectFilter v-if="app.project_filter && config.project" />
				</template>
			</ListHead>
			<!-- มือถือ: ค้นหา + ปุ่มตัวกรอง -->
			<div v-else class="ss-toolbar">
				<label class="ss-toolbar-search">
					<Icon name="search" :size="17" />
					<input
						ref="search_input"
						v-model="search"
						type="search"
						:placeholder="search_placeholder"
					/>
				</label>
				<FilterButton
					:count="filter_count"
					@open="open_sheet"
					@clear="clear_filters"
				/>
				<SortButton :options="sort_options" :sort="sort" :order="order" @sort="set_sort" />
			</div>

			<!-- ตัวกรองที่ใช้อยู่ -->
			<div v-if="!wide && active_filters.length" class="ss-active-filters">
				<span v-for="f in active_filters" :key="f.key" class="ss-filter-chip">
					{{ f.label }}
					<button type="button" :aria-label="`ล้าง ${f.label}`" @click="f.clear()">
						<Icon name="x" :size="13" :stroke="2.6" />
					</button>
				</span>
				<button type="button" class="ss-link" @click="clear_filters">ล้างทั้งหมด</button>
			</div>

			<!-- จอ ≥768: การ์ดเดียวต่อจากหัวรายการ สูงถึงล่างจอ (ข้อมูลน้อย = พื้นที่ว่างในการ์ด, ไม่มีข้อมูล = Empty ในการ์ด)
			     จอ ≥1480 คลิกแถว = ตัวอย่างเอกสารเป็นช่องขวาของการ์ดเดียวกัน (คั่นด้วยเส้น) หัวรายการไม่ขยับ -->
			<div v-if="wide" class="ss-list-card" :class="{ 'has-preview': preview_on }">
				<div class="ss-list-main">
					<Skeleton v-if="rows === null" table :rows="8" />
					<LoadError v-else-if="failed" @retry="reload" />
					<Empty
						v-else-if="!rows.length"
						:icon="config.icon"
						:title="`ไม่มี${config.label}`"
						:text="empty_text"
					>
						<button v-if="empty_text" type="button" class="ss-btn ss-btn--soft" @click="clear_all">ล้างคำค้นและตัวกรอง</button>
						<button v-else-if="can_create" type="button" class="ss-btn ss-btn--primary" @click="create_new">สร้าง{{ config.label }}</button>
					</Empty>
					<template v-else>
						<DocTable
							:rows="rows"
							:kind="kind"
							:sort="sort"
							:order="order"
							:selected="selected"
							:previewable="xl"
							:preview="preview_on"
							:active="active"
							@sort="set_sort"
							@toggle="toggle"
							@toggle-all="toggle_all"
							@select="toggle_preview"
						/>
						<!-- ท้ายรายการ: ยอดรวมทั้งชุด + แบ่งหน้า (มือถือ = โหลดเพิ่ม) -->
						<footer class="ss-list-foot">
							<span class="ss-list-range">
								แสดง <b>{{ start + 1 }}–{{ start + rows.length }}</b> จาก
								<b>{{ total }}</b>
							</span>
							<span v-if="sums.amount != null" class="ss-list-sum">
								ยอดรวม <b>{{ money(sums.amount) }}</b>
							</span>
							<span v-if="sums.outstanding" class="ss-list-sum is-due">
								ค้าง <b>{{ money(sums.outstanding) }}</b>
							</span>
							<span class="ss-toolbar-gap"></span>
							<label class="ss-list-size">
								แถวต่อหน้า
								<SelectBox
									v-model="page_size"
									variant="tool"
									label="แถวต่อหน้า"
									:options="
										[30, 50, 100].map((n) => ({ value: n, label: String(n) }))
									"
								/>
							</label>
							<div class="ss-pager">
								<button
									type="button"
									class="ss-icon-btn ss-icon-btn--sm"
									aria-label="หน้าก่อน"
									:disabled="!start || loading"
									@click="page(-1)"
								>
									<Icon name="chevron-left" :size="18" />
								</button>
								<span>{{ page_no }} / {{ page_count }}</span>
								<button
									type="button"
									class="ss-icon-btn ss-icon-btn--sm"
									aria-label="หน้าถัดไป"
									:disabled="!more || loading"
									@click="page(1)"
								>
									<Icon name="chevron-right" :size="18" />
								</button>
							</div>
						</footer>
					</template>
				</div>
				<!-- จอ ≥1480: ตัวอย่างเอกสารข้างตาราง -->
				<DocPreview
					v-if="preview_on"
					:key="active"
					:kind="kind"
					:name="active"
					@close="active = null"
					@changed="load()"
				/>
			</div>
			<!-- มือถือ: การ์ดเอกสาร + โหลดเพิ่ม -->
			<template v-else>
				<Skeleton v-if="rows === null" :rows="4" />
				<LoadError v-else-if="failed" @retry="reload" />
				<Empty
					v-else-if="!rows.length"
					:icon="config.icon"
					:title="`ไม่มี${config.label}`"
					:text="empty_text"
				>
					<button v-if="empty_text" type="button" class="ss-btn ss-btn--soft" @click="clear_all">ล้างคำค้นและตัวกรอง</button>
					<button v-else-if="can_create" type="button" class="ss-btn ss-btn--primary" @click="create_new">สร้าง{{ config.label }}</button>
				</Empty>
				<template v-else>
					<TransitionGroup tag="div" class="ss-list" name="ss-list" appear>
						<DocCard
							v-for="(row, i) in rows"
							:key="row.name"
							:row="row"
							:kind="kind"
							:i="i % 30"
						/>
					</TransitionGroup>
					<button
						v-if="more"
						type="button"
						class="ss-btn ss-btn--ghost ss-btn--block"
						:disabled="loading"
						@click="load(true)"
					>
						<span v-if="loading" class="ss-spinner"></span>
						<template v-else>โหลดเพิ่ม ({{ rows.length }} จาก {{ total }})</template>
					</button>
				</template>
			</template>
		</div>

		<!-- เลือกหลายแถว: ยืนยันเอกสารร่าง / ส่งออกที่เลือก -->
		<Teleport to="#ss-layer">
			<Transition name="ss-bar">
				<div v-if="selected.size" class="ss-bottom-bar ss-bulk-bar">
					<span class="ss-bar-summary">
						เลือก <b>{{ selected.size }}</b> รายการ
						<template v-if="selected_sum"> · {{ money(selected_sum) }}</template>
					</span>
					<button
						type="button"
						class="ss-btn ss-btn--ghost"
						@click="selected = new Set()"
					>
						ยกเลิกเลือก
					</button>
					<button
						v-if="can_export"
						type="button"
						class="ss-btn ss-btn--ghost"
						@click="export_csv(selected_rows)"
					>
						<Icon name="receive" :size="16" /> ส่งออก
					</button>
					<button
						v-if="can_submit"
						type="button"
						class="ss-btn ss-btn--primary"
						:disabled="!selected_drafts.length"
						:title="selected_drafts.length ? '' : 'ยืนยันได้เฉพาะเอกสารร่าง'"
						@click="bulk_sheet = true"
					>
						<Icon name="send" :size="16" /> ยืนยันเอกสาร ({{ selected_drafts.length }})
					</button>
				</div>
			</Transition>
		</Teleport>

		<Sheet
			:open="bulk_sheet"
			:title="`ยืนยัน${config.label} ${selected_drafts.length} ใบ`"
			@close="bulk_sheet = false"
		>
			<template v-if="bulk_results">
				<div class="ss-bulk-results">
					<div
						v-for="r in bulk_results"
						:key="r.name"
						class="ss-bulk-row"
						:class="{ 'is-fail': !r.ok }"
					>
						<Icon :name="r.ok ? 'check' : 'alert'" :size="16" />
						<b>{{ r.name }}</b>
						<span>{{ r.ok ? "ยืนยันแล้ว" : r.error }}</span>
					</div>
				</div>
			</template>
			<p v-else class="ss-muted">
				ยืนยันแล้วแก้ไขไม่ได้ ใบที่ไม่ผ่านจะไม่กระทบใบอื่น
				<template v-if="selected.size > selected_drafts.length">
					(ข้ามใบที่ไม่ใช่ร่าง {{ selected.size - selected_drafts.length }} ใบ)</template
				>
			</p>
			<template #footer>
				<button
					v-if="!bulk_results"
					type="button"
					class="ss-btn ss-btn--primary ss-btn--block ss-btn--lg"
					:disabled="busy"
					@click="bulk_submit"
				>
					<span v-if="busy" class="ss-spinner"></span>
					<template v-else>ยืนยัน {{ selected_drafts.length }} ใบ</template>
				</button>
				<button
					v-else
					type="button"
					class="ss-btn ss-btn--ghost ss-btn--block"
					@click="bulk_sheet = false"
				>
					ปิด
				</button>
			</template>
		</Sheet>

		<!-- จอ ≥768: ตัวกรองละเอียดใต้ปุ่มตัวกรอง (ตัวกรองประจำอยู่บนหัวรายการ) -->
		<FilterPopover
			v-if="wide"
			:anchor="filter_anchor"
			@close="filter_anchor = null"
			@apply="apply_advanced"
			@clear="clear_advanced"
		>
			<FilterRows v-model="draft" :fields="filter_fields" @submit="apply_advanced" />
		</FilterPopover>

		<!-- มือถือ: ตัวกรองประจำ + ตัวกรองละเอียด -->
		<Sheet :open="filter_sheet" title="ตัวกรอง" @close="filter_sheet = false">
			<div class="ss-form">
				<div class="ss-field">
					<span class="ss-field-label">ช่วงวันที่</span>
					<div class="ss-choices">
						<button
							v-for="r in RANGES"
							:key="r.value"
							type="button"
							class="ss-choice"
							:class="{ 'is-active': range === r.value }"
							@click="range = r.value"
						>
							{{ r.label }}
						</button>
					</div>
					<div v-if="range === 'custom'" class="ss-form-row">
						<DateInput
							v-model="date_from"
							label="ตั้งแต่"
							placeholder="ตั้งแต่"
							clearable
						/>
						<DateInput v-model="date_to" label="ถึง" placeholder="ถึง" clearable />
					</div>
				</div>
				<Picker
					v-if="config.party"
					v-model="party"
					:label="config.party"
					:placeholder="`${config.party}ทั้งหมด`"
					:display_value="party_label"
					:remote_fn="search_parties"
					clearable
					@select="(o) => (party_label = o.label)"
				/>
				<div v-if="lab_on" class="ss-field">
					<span class="ss-field-label">เรียงตาม</span>
					<SortButton :options="sort_options" :sort="sorting.sort" :order="sorting.order" @sort="lab_sort" />
				</div>
				<label v-if="config.due" class="ss-toggle" :class="{ 'is-on': overdue }">
					<input v-model="overdue" type="checkbox" />
					<span class="ss-toggle-track"><span></span></span>
					<span><b>เฉพาะที่เกินกำหนด</b></span>
				</label>
				<div v-if="app.project_filter && config.project" class="ss-field">
					<span class="ss-field-label">โครงการ</span>
					<ProjectFilter />
				</div>
				<div class="ss-field">
					<span class="ss-field-label">ตัวกรองละเอียด</span>
					<FilterRows v-model="draft" :fields="filter_fields" @submit="apply_sheet" />
				</div>
			</div>
			<template #footer>
				<div class="ss-sheet-actions ss-sheet-actions--end">
				<button type="button" class="ss-btn ss-btn--ghost" @click="clear_filters">
					ล้าง
				</button>
				<button
					type="button"
					class="ss-btn ss-btn--primary ss-grow"
					@click="apply_sheet"
				>
					ใช้ตัวกรอง
				</button>
				</div>
			</template>
		</Sheet>

		<!-- พิมพ์: แบบ HTML = HtmlViewer, ไม่มี = PdfViewer (DocPrint เลือกให้) -->
		<DocPrint
			v-if="pdf_row"
			ref="printer"
			:doctype="config.doctype"
			:name="pdf_row.name"
			:title="config.label"
			:format="pdf_row.print_html?.format"
			:with_copies="!!pdf_row.print_html?.copies"
			:fast_pdf="!!pdf_row.print_html?.fast_pdf"
			:landscape="!!pdf_row.print_html?.landscape"
			:no_letterhead="!!pdf_row.print_html?.no_letterhead"
			:pdf_url="pdf_row.pdf_url"
		/>
	</div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch, inject } from "vue";
import Icon from "../components/Icon.vue";
import TopBar from "../components/TopBar.vue";
import Skeleton from "../components/Skeleton.vue";
import LoadError from "../components/LoadError.vue";
import Empty from "../components/Empty.vue";
import Picker from "../components/Picker.vue";
import Sheet from "../components/Sheet.vue";
import DocPrint from "./DocPrint.vue";
import SelectBox from "../components/SelectBox.vue";
import DateInput from "../components/DateInput.vue";
import DocCard from "./DocCard.vue";
import DocTable from "./DocTable.vue";
import DocPreview from "./DocPreview.vue";
import ProjectFilter from "./ProjectFilter.vue";
import FilterButton from "../components/FilterButton.vue";
import ListHead from "../components/ListHead.vue";
import SortButton from "../components/SortButton.vue";
import FilterRows from "../components/FilterRows.vue";
import DocListMobile from "../mobile/DocListMobile.vue";
import CreateFab from "../mobile/CreateFab.vue";
import { lab_on } from "../mobile/lab.js";
import FilterPopover from "../components/FilterPopover.vue";
import { blank_row, complete_rows } from "../filter_rows.js";
import StatusTabs from "../components/StatusTabs.vue";
import { use_shortcuts } from "../shortcuts.js";
import { app } from "../app.js";
import { DOC_KINDS, can_doc, doc_kind, go_doc } from "./kinds.js";
import {
	call,
	go,
	iso_date,
	money,
	post,
	replace_params,
	scope_args,
	scope_key,
	show_error,
	state,
	thai_date,
	toast,
} from "../api.js";

const view = state.route.view;
const kind = doc_kind(view);
const config = DOC_KINDS[kind];
const FILTERS = ["todo", "pending", "draft", "done", "all"];
// แท็บของมือถือแบบใหม่ (DOCS[].tabs ใน site_docs.py) สั่งซื้อแยก "รอรับ/วางบิล" เป็นสองแท็บ
const LAB_TABS = {
	po: [["late", "เกินกำหนด"], ["recv", "รอรับของ"], ["bill", "รอวางบิล"]],
	pi: [["late", "เกินกำหนด"], ["todo", config.todo]],
	mr: [["todo", config.todo]],
	so: [["late", "เลยกำหนดส่ง"], ["todo", config.todo]],
	si: [["late", "เกินกำหนด"], ["todo", config.todo]],
}[kind] || [["todo", config.todo]];
const LAB_ONLY = ["late", "recv", "bill"];
const RANGES = [
	{ value: "", label: "ทุกวันที่" },
	{ value: "month", label: "เดือนนี้" },
	{ value: "last_month", label: "เดือนก่อน" },
	{ value: "90", label: "90 วันล่าสุด" },
	{ value: "year", label: "ปีนี้" },
	{ value: "custom", label: "กำหนดเอง" },
];
const PREF_KEY = `consbiz.site.list.${kind}`;

// ชนิดที่มีขั้นอนุมัติ/ลงนาม (config.pending = ป้าย, consbiz/doc_approval.py) มีแท็บ รออนุมัติ/รอลงนาม
const tabs = [
	{ value: "todo", label: config.todo },
	...(config.pending ? [{ value: "pending", label: config.pending }] : []),
	{ value: "draft", label: "ร่าง" },
	{ value: "done", label: "เสร็จแล้ว" },
	{ value: "all", label: "ทั้งหมด" },
];
const choose_project = inject("choose_project");
const sort_options = [
	{ value: "date", label: "วันที่" },
	...(config.due ? [{ value: "due", label: config.due }] : []),
	{ value: "name", label: "เลขที่" },
	...(config.party ? [{ value: "party", label: config.party }] : []),
	...(kind !== "mr" ? [{ value: "amount", label: "ยอดเงิน" }] : []),
];

// การเรียง/จำนวนแถวต่อหน้า จำในเครื่อง
const prefs = (() => {
	try {
		return JSON.parse(localStorage.getItem(PREF_KEY) || "{}");
	} catch {
		return {};
	}
})();

function first_filter(value) {
	if (lab_on.value) {
		if (!value) return "all";
		if (kind === "po" && value === "todo") return "recv";
		if (LAB_TABS.some(([key]) => key === value)) return value;
	} else if (LAB_ONLY.includes(value)) return "todo";
	return FILTERS.includes(value) ? value : "todo";
}
const filter = ref(first_filter(state.route.params.filter));
// เปิด/ปิดหน้าตาใหม่หรือหมุนจอ: แท็บที่อีกแบบไม่มี = แท็บใกล้เคียง
watch(lab_on, () => {
	const next = first_filter(filter.value);
	if (next !== filter.value) filter.value = next;
	else reload();
});
const searching = ref(false);
function close_search() {
	searching.value = false;
	search.value = "";
}
const lab_tabs = computed(() =>
	[
		["all", "ทั้งหมด"],
		...LAB_TABS,
		...(config.pending ? [["pending", config.pending]] : []),
		["draft", "ร่าง"],
		["done", "เสร็จแล้ว"],
	].map(([value, label]) => ({ value, label, count: counts.value?.[value] }))
);
const search = ref("");
const range = ref("");
const date_from = ref("");
const date_to = ref("");
const party = ref(null);
const party_label = ref("");
const overdue = ref(false);
const sort = ref(prefs.sort || "date");
const order = ref(prefs.order || "desc");
const page_size = ref(prefs.page_size || 30);
const start = ref(0);

const rows = ref(null);
const total = ref(null);
const counts = ref(null);
const status_options = computed(() =>
	tabs.map((f) => ({ ...f, count: counts.value ? counts.value[f.value] ?? 0 : undefined }))
);
const sums = ref({});
const more = ref(false);
const loading = ref(false);
// โหลดไม่สำเร็จ = LoadError แทน "ไม่มีรายการ"
const failed = ref(false);
const exporting = ref(false);
const can_create = can_doc(kind, "create");
const can_submit = can_doc(kind, "submit");
const can_export = can_doc(kind, "export");
const selected = ref(new Set());
const filter_sheet = ref(false);
const bulk_sheet = ref(false);
const bulk_results = ref(null);
const busy = ref(false);
const pdf_row = ref(null);
const printer = ref(null);

// จอใหญ่มาก (≥1480): ตารางคู่กับตัวอย่างเอกสาร คลิกแถว = ดูตัวอย่าง
const mq_xl = window.matchMedia("(min-width: 1480px)");
const xl = ref(mq_xl.matches);
const on_xl = () => (xl.value = mq_xl.matches);
mq_xl.addEventListener("change", on_xl);
onBeforeUnmount(() => mq_xl.removeEventListener("change", on_xl));
const active = ref(null);
const preview_on = computed(() => xl.value && !!active.value && !!rows.value?.length);
// คลิกแถว (จอ ≥1480) = ดูตัวอย่างของแถวนั้น ไม่เปิดเองตอนเข้าหน้า ปิดด้วย X ของตัวอย่าง
function toggle_preview(row) {
	active.value = row.name;
}
// โหลดรายการใหม่: แถวที่ดูอยู่ไม่อยู่ในหน้านี้แล้ว = ปิดตัวอย่าง
watch(rows, (list) => {
	if (list && active.value && !list.some((r) => r.name === active.value)) active.value = null;
});

const mq_wide = window.matchMedia("(min-width: 768px)");
const wide = ref(mq_wide.matches);
const on_media = () => (wide.value = mq_wide.matches);
mq_wide.addEventListener("change", on_media);
onBeforeUnmount(() => mq_wide.removeEventListener("change", on_media));

const subtitle = computed(() => {
	const { scope, company } = scope_args();
	const project =
		config.project && scope === "project" ? state.project?.project_name : "ทุกโครงการ";
	return company ? `${project} · ${company}` : project;
});
const page_no = computed(() => Math.floor(start.value / page_size.value) + 1);
const page_count = computed(() => Math.max(1, Math.ceil((total.value || 0) / page_size.value)));
const empty_text = computed(() =>
	search.value || active_filters.value.length
		? "ลองเปลี่ยนคำค้นหรือล้างตัวกรอง"
		: ""
);

// ช่วงวันที่สำเร็จรูป → วันเริ่ม-วันสิ้นสุด
const dates = computed(() => {
	const now = new Date();
	const y = now.getFullYear();
	const m = now.getMonth();
	if (range.value === "month")
		return [iso_date(new Date(y, m, 1)), iso_date(new Date(y, m + 1, 0))];
	if (range.value === "last_month")
		return [iso_date(new Date(y, m - 1, 1)), iso_date(new Date(y, m, 0))];
	if (range.value === "90") return [iso_date(new Date(y, m, now.getDate() - 90)), iso_date(now)];
	if (range.value === "year")
		return [iso_date(new Date(y, 0, 1)), iso_date(new Date(y, 11, 31))];
	if (range.value === "custom") return [date_from.value || null, date_to.value || null];
	return [null, null];
});

const active_filters = computed(() => {
	const out = [];
	if (range.value) {
		const [from, to] = dates.value;
		const label =
			range.value === "custom"
				? [from && thai_date(from, { year: true }), to && thai_date(to, { year: true })]
						.filter(Boolean)
						.join(" – ") || "กำหนดเอง"
				: RANGES.find((r) => r.value === range.value).label;
		out.push({ key: "range", label, clear: () => (range.value = "") });
	}
	if (party.value) {
		out.push({
			key: "party",
			label: party_label.value || party.value,
			clear: () => ((party.value = null), (party_label.value = "")),
		});
	}
	if (overdue.value)
		out.push({ key: "overdue", label: "เกินกำหนด", clear: () => (overdue.value = false) });
	if (advanced.value.length)
		out.push({
			key: "advanced",
			label: `ตัวกรองละเอียด ${advanced.value.length}`,
			clear: () => (advanced.value = []),
		});
	return out;
});

// มือถือ: นับรวมโครงการที่เลือก เพราะตัวกรองอยู่ใน sheet มองไม่เห็นบนหน้า
const filter_count = computed(
	() =>
		active_filters.value.length +
		(app.project_filter && config.project && state.project ? 1 : 0)
);

// หน้าว่าง: ล้างคำค้น + ตัวกรอง / สร้างเอกสารใหม่
function clear_all() {
	search.value = "";
	clear_filters();
}
// มือถือแบบใหม่: แท็บที่รอดำเนินการเรียงตามกำหนด (ช้าสุดก่อน) จนกว่าผู้ใช้เลือกเรียงเอง
const picked_sort = ref(null);
const sorting = computed(() => {
	if (!lab_on.value) return { sort: sort.value, order: order.value };
	if (picked_sort.value) return picked_sort.value;
	return config.due && ["late", "recv", "bill", "todo"].includes(filter.value)
		? { sort: "due", order: "asc" }
		: { sort: "date", order: "desc" };
});
function lab_sort(key) {
	const now = sorting.value;
	picked_sort.value =
		now.sort === key
			? { sort: key, order: now.order === "asc" ? "desc" : "asc" }
			: { sort: key, order: ["name", "party", "due"].includes(key) ? "asc" : "desc" };
	reload();
}
const create_options = [
	...(kind === "po" && can_doc("mr")
		? [{ key: "mr", label: "จากใบขอซื้อ", note: "เลือกใบที่รอสั่งซื้อ แล้วกดสร้างใบสั่งซื้อ", icon: "inbox", onclick: () => go("mr", { filter: "todo" }) }]
		: []),
	{ key: "new", label: "กรอกใหม่", note: "เริ่มจากใบเปล่า", icon: "pen", onclick: () => create_new() },
];
const create_new = () => go_doc(kind, "form", { name: "new" });
function clear_filters() {
	range.value = "";
	date_from.value = "";
	date_to.value = "";
	party.value = null;
	party_label.value = "";
	overdue.value = false;
	advanced.value = [];
	draft.value = [blank_row()];
	if (app.project_filter && config.project && state.project) choose_project(null);
}

// ---------------------------------------------------------------- ตัวกรองละเอียด
// draft = แถวที่กำลังแก้, advanced = ที่ใช้อยู่ (ปิดกล่องโดยไม่กดใช้ = ทิ้ง)

const advanced = ref([]);
const draft = ref([blank_row()]);
const filter_fields = ref([]);
const filter_anchor = ref(null);

async function load_draft() {
	draft.value = advanced.value.length ? advanced.value.map((r) => ({ ...r })) : [blank_row()];
	if (!filter_fields.value.length)
		filter_fields.value = await call("consbiz.site_docs.get_filter_fields", { kind });
}
function open_advanced(event) {
	if (filter_anchor.value) return (filter_anchor.value = null);
	filter_anchor.value = event.currentTarget;
	load_draft();
}
function open_sheet() {
	filter_sheet.value = true;
	load_draft();
}
function apply_advanced() {
	advanced.value = complete_rows(draft.value);
	filter_anchor.value = null;
}
function apply_sheet() {
	apply_advanced();
	filter_sheet.value = false;
}
function clear_advanced() {
	advanced.value = [];
	draft.value = [blank_row()];
	filter_anchor.value = null;
}

function args(extra = {}) {
	const [from, to] = dates.value;
	return {
		kind,
		...(advanced.value.length ? { advanced: advanced.value } : {}),
		...scope_args(),
		filter: filter.value,
		search: search.value.trim() || undefined,
		...sorting.value,
		detail: lab_on.value ? 1 : undefined,
		date_from: from || undefined,
		date_to: to || undefined,
		party: party.value || undefined,
		overdue: overdue.value ? 1 : undefined,
		page_size: page_size.value,
		...extra,
	};
}

let request_id = 0;
async function load(append = false) {
	const id = ++request_id;
	loading.value = true;
	const offset = append ? rows.value.length : start.value;
	try {
		const result = await call("consbiz.site_docs.get_docs", args({ start: offset }));
		if (id !== request_id) return;
		failed.value = false;
		rows.value = append ? [...rows.value, ...result.rows] : result.rows;
		total.value = result.total;
		counts.value = result.counts;
		sums.value = result.sums || {};
		more.value = result.more;
	} catch (error) {
		if (id !== request_id) return;
		show_error(error);
		if (!append) failed.value = true;
		rows.value ??= [];
	} finally {
		if (id === request_id) loading.value = false;
	}
}

// ตัวกรองเปลี่ยน = กลับหน้าแรก ล้างที่เลือก
function reload() {
	start.value = 0;
	selected.value = new Set();
	rows.value = null;
	load();
}

function page(delta) {
	start.value = Math.max(0, start.value + delta * page_size.value);
	selected.value = new Set();
	load();
	window.scrollTo({ top: 0, behavior: "smooth" });
}

function set_sort(key) {
	if (sort.value === key) order.value = order.value === "asc" ? "desc" : "asc";
	else {
		sort.value = key;
		order.value = ["name", "party"].includes(key) ? "asc" : "desc";
	}
}

function save_prefs() {
	try {
		localStorage.setItem(
			PREF_KEY,
			JSON.stringify({ sort: sort.value, order: order.value, page_size: page_size.value })
		);
	} catch {
		/* เก็บไม่ได้: ใช้ค่าเริ่มต้นครั้งหน้า */
	}
}

let timer = null;
watch(search, () => {
	clearTimeout(timer);
	timer = setTimeout(reload, 300);
});
watch(filter, (value) => {
	replace_params(view, { filter: value });
	reload();
});
watch([scope_key, dates, party, overdue, advanced], reload);
watch([sort, order, page_size], () => {
	save_prefs();
	reload();
});

// ---------------------------------------------------------------- เลือกหลายแถว

const selected_rows = computed(() => (rows.value || []).filter((r) => selected.value.has(r.name)));
const selected_drafts = computed(() => selected_rows.value.filter((r) => r.docstatus === 0));
const selected_sum = computed(() =>
	selected_rows.value.reduce((s, r) => s + (Number(r.amount) || 0), 0)
);

function toggle(name) {
	const next = new Set(selected.value);
	next.has(name) ? next.delete(name) : next.add(name);
	selected.value = next;
}

function toggle_all() {
	const all = rows.value.every((r) => selected.value.has(r.name));
	selected.value = all ? new Set() : new Set(rows.value.map((r) => r.name));
}

watch(bulk_sheet, (open) => open && (bulk_results.value = null));

async function bulk_submit() {
	busy.value = true;
	try {
		const results = await post("consbiz.site_docs.submit_docs", {
			kind,
			names: selected_drafts.value.map((r) => r.name),
		});
		bulk_results.value = results;
		const ok = results.filter((r) => r.ok).length;
		toast(
			`ส่งแล้ว ${ok} จาก ${results.length} ใบ`,
			ok === results.length ? "success" : "error"
		);
		selected.value = new Set();
		load();
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
	}
}

// ---------------------------------------------------------------- อื่นๆ

function open_pdf(row) {
	pdf_row.value = row;
	nextTick(() => printer.value?.print());
}

async function search_parties(txt) {
	return call("consbiz.site_docs.search_parties", { kind, txt });
}

// CSV (UTF-8 + BOM ให้ Excel อ่านภาษาไทยได้) ส่งออกทุกแถวตามตัวกรอง หรือเฉพาะที่เลือก
async function export_csv(only = null) {
	exporting.value = true;
	try {
		const data = only || (await call("consbiz.site_docs.get_docs", args({ export: 1 }))).rows;
		const columns = [
			["name", "เลขที่"],
			...(config.party ? [["party", config.party]] : [["title", "เรื่อง"]]),
			...(config.project ? [["project", "โครงการ"]] : []),
			["date", "วันที่"],
			...(config.due ? [["due", config.due]] : []),
			...(kind !== "mr" ? [["amount", "ยอดเงิน"]] : []),
			...(["pi", "si"].includes(kind) ? [["outstanding", "ค้าง"]] : []),
			["status_label", "สถานะ"],
		];
		const cell = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
		const lines = [columns.map(([, label]) => cell(label)).join(",")];
		for (const row of data) lines.push(columns.map(([field]) => cell(row[field])).join(","));
		const blob = new Blob(["﻿" + lines.join("\r\n")], { type: "text/csv;charset=utf-8" });
		const href = URL.createObjectURL(blob);
		const link = Object.assign(document.createElement("a"), {
			href,
			download: `${config.label}-${iso_date(new Date())}.csv`,
		});
		document.body.appendChild(link);
		link.click();
		link.remove();
		setTimeout(() => URL.revokeObjectURL(href), 2000);
		toast(`ส่งออก ${data.length} รายการ`, "success");
	} catch (error) {
		show_error(error);
	} finally {
		exporting.value = false;
	}
}

// มือถือ: แท็บที่เลือกอยู่ต้องเห็น (แถบแท็บเลื่อนข้างได้)
onMounted(async () => {
	await nextTick();
	document
		.querySelector(".ss-tab.is-active")
		?.scrollIntoView({ block: "nearest", inline: "center" });
});

load();

// คีย์ลัด (แอปออฟฟิศ): / ค้นหา, n สร้างใหม่, j/k เลื่อนแถว (Enter เปิด)
const search_input = ref(null);
// ค้นได้: เลขที่ / คู่ค้า / เลขที่บิลผู้ขาย (PI) / ชื่อหรือรหัสสินค้า (site_docs.search_filters)
const search_placeholder = `ค้นหาเลขที่${config.party ? ` / ${config.party}` : ""}${
	kind === "pi" ? " / เลขที่บิล" : ""
} / สินค้า`;
use_shortcuts({
	"/": () => search_input.value?.focus(),
	n: () => can_create && go_doc(kind, "form", { name: "new" }),
	j: () => document.querySelector(".ss-table--list tbody tr")?.focus(),
	k: () => document.querySelector(".ss-table--list tbody tr:last-child")?.focus(),
});
</script>
