<!-- ใบเบิกงวดทั้งหมดของผู้รับเหมา (ที่ร่างเอง + ที่อนุมัติแล้ว) แท็บตามสถานะ กดแล้วเปิด/แก้ใบเบิก -->
<template>
	<div>
		<TopBar title="ใบเบิกงวด" no_project>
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
			<LoadError v-if="failed" @retry="load" />
			<Skeleton v-else-if="rows === null" :rows="3" />
			<template v-else>
				<ListHead
					v-if="wide"
					v-model="tab"
					v-model:search="txt"
					search_placeholder="ค้นหาเลขที่ หรือชื่องวด"
					:tabs="tabs"
					:loading="loading"
					@refresh="load"
				/>
				<StatusTabs v-else v-model="tab" :options="tabs" />
				<Empty
					v-if="!shown.length"
					:icon="txt ? 'search' : 'receive'"
					:title="txt ? 'ไม่พบใบเบิกที่ค้นหา' : 'ไม่มีใบเบิก'"
					:text="txt ? 'ลองเปลี่ยนคำค้นหา' : 'สร้างใบเบิกได้จากหน้าสัญญา (เมนูสัญญา)'"
				/>
				<ListCard v-else :on="wide">
					<DataTable
						v-if="wide"
						:rows="shown"
						:columns="COLUMNS"
						@open="(c) => go('contractor-claim', { name: c.name })"
					>
						<template #title="{ row }">
							<span class="ss-cell-main" :title="row.title">งวดที่ {{ row.claim_no }} · {{ row.title }}</span>
							<small>{{ row.name }}</small>
						</template>
						<template #posting_date="{ row }">{{ thai_date(row.posting_date, { year: true }) }}</template>
						<template #status_label="{ row }">
							<span class="ss-tag" :class="`tone-${row.status_tone}`">{{ row.status_label }}</span>
						</template>
						<template #gross_amount="{ row }"><b>{{ money(row.gross_amount) }}</b></template>
					</DataTable>
					<div v-else class="ss-list">
						<button
							v-for="(c, i) in shown"
							:key="c.name"
							type="button"
							class="ss-card ss-card--row"
							:style="{ '--i': i }"
							@click="go('contractor-claim', { name: c.name })"
						>
							<span class="ss-avatar" :class="`tone-${c.status_tone}`"
								><Icon name="receive" :size="18"
							/></span>
							<span class="ss-card-main">
								<span class="ss-card-title">งวดที่ {{ c.claim_no }} · {{ c.title }}</span>
								<span class="ss-card-meta"
									>{{ thai_date(c.posting_date, { year: true }) }} ·
									<span class="ss-tag" :class="`tone-${c.status_tone}`">{{
										c.status_label
									}}</span></span
								>
							</span>
							<span class="ss-qty"
								><b>{{ money(c.gross_amount) }}</b><small>บาท</small></span
							>
						</button>
					</div>
				</ListCard>
			</template>
		</div>
	</div>
</template>

<script setup>
import { computed, ref } from "vue";
import Empty from "../../shared/components/Empty.vue";
import Icon from "../../shared/components/Icon.vue";
import ListHead from "../../shared/components/ListHead.vue";
import ListCard from "../../shared/components/ListCard.vue";
import DataTable from "../../shared/components/DataTable.vue";
import LoadError from "../../shared/components/LoadError.vue";
import Skeleton from "../../shared/components/Skeleton.vue";
import StatusTabs from "../../shared/components/StatusTabs.vue";
import TopBar from "../../shared/components/TopBar.vue";
import { go, money, show_error, thai_date } from "../../shared/api.js";
import { matches, use_wide } from "../../shared/table.js";
import { capi } from "../api.js";

const COLUMNS = [
	{ key: "title", label: "งวด / รายการ", sort: true, class: "col-subject" },
	{ key: "posting_date", label: "วันที่", sort: true, class: "col-date is-date" },
	{ key: "status_label", label: "สถานะ", sort: true, class: "col-status" },
	{ key: "gross_amount", label: "ยอดเบิก (บาท)", sort: true, class: "is-num" },
];
const FILTERS = [
	{ value: "open", label: "กำลังดำเนินการ", test: (c) => c.docstatus === 0 },
	{ value: "approved", label: "อนุมัติแล้ว", test: (c) => c.docstatus === 1 },
	{ value: "all", label: "ทั้งหมด", test: () => true },
];
const wide = use_wide();
const txt = ref("");
const rows = ref(null);
const failed = ref(false);
const loading = ref(false);
const tab = ref("open");
const tabs = computed(() =>
	FILTERS.map((f) => ({
		value: f.value,
		label: f.label,
		count: (rows.value || []).filter(f.test).length,
	}))
);
const shown = computed(() =>
	(rows.value || []).filter(
		(c) => FILTERS.find((f) => f.value === tab.value).test(c) && matches(txt.value, c.name, c.title, c.claim_no)
	)
);

async function load() {
	loading.value = true;
	failed.value = false;
	try {
		rows.value = (await capi("get_home")).claims;
		if (tab.value === "open" && !rows.value.some(FILTERS[0].test)) tab.value = "all";
	} catch (error) {
		show_error(error);
		if (rows.value === null) failed.value = true;
	} finally {
		loading.value = false;
	}
}
load();
</script>
