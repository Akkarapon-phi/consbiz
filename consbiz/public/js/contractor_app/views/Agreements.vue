<!-- หน้าแรกของแอปผู้รับเหมา: สัญญาของผู้รับเหมาที่ผู้ใช้ผูกอยู่ (contractor_app.get_home) กดแล้วดูสัญญา -->
<template>
	<div>
		<TopBar title="สัญญาของฉัน" no_project>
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
			<Empty
				v-if="boot.link_error"
				icon="alert"
				title="ลิงก์ใช้ไม่ได้"
				:text="boot.link_error"
			/>
			<Empty
				v-else-if="!boot.suppliers?.length"
				icon="user"
				title="บัญชีนี้ยังไม่ได้ผูกกับผู้รับเหมา"
				text="ติดต่อเจ้าหน้าที่ของบริษัทให้เพิ่มบัญชีของคุณในข้อมูลผู้รับเหมา"
			/>
			<LoadError v-else-if="failed" @retry="load" />
			<Skeleton v-else-if="data === null" :rows="3" />
			<template v-else>
				<div v-if="returned.length" class="ss-notice tone-rose">
					<Icon name="alert" :size="22" />
					<div>
						<div class="ss-notice-title">ใบเบิกถูกส่งกลับให้แก้ {{ returned.length }} ใบ</div>
						<div class="ss-notice-text">
							<a
								v-for="c in returned"
								:key="c.name"
								href="#"
								@click.prevent="go('contractor-claim', { name: c.name })"
								>งวดที่ {{ c.claim_no }} · {{ c.title }}<br
							/></a>
						</div>
					</div>
				</div>
				<ListHead
					v-if="wide"
					v-model:search="txt"
					search_placeholder="ค้นหาสัญญา หรือโครงการ"
					:loading="loading"
					@refresh="load"
				/>
				<Empty
					v-if="!shown.length"
					:icon="txt ? 'search' : 'file'"
					:title="txt ? 'ไม่พบสัญญาที่ค้นหา' : 'ยังไม่มีสัญญา'"
					:text="txt ? 'ลองเปลี่ยนคำค้นหา' : 'สัญญาจะแสดงเมื่อบริษัทอนุมัติสัญญาจ้างเหมาช่วงของคุณแล้ว'"
				/>
				<ListCard v-else :on="wide">
					<DataTable
						v-if="wide"
						:rows="shown"
						:columns="COLUMNS"
						@open="(a) => go('contractor-agreement', { name: a.name })"
					>
						<template #title="{ row }">
							<span class="ss-cell-main" :title="row.title">{{ row.title }}</span>
							<small>{{ row.project_name }}<template v-if="suppliers > 1"> · {{ row.supplier_name }}</template></small>
						</template>
						<template #progress_percent="{ row }">{{ num(row.progress_percent) }}%</template>
						<template #total_amount="{ row }"><b>{{ money(row.total_amount) }}</b></template>
						<template #status_label="{ row }">
							<span class="ss-tag" :class="`tone-${row.status_tone}`">{{ row.status_label }}</span>
						</template>
					</DataTable>
					<div v-else class="ss-list">
						<button
							v-for="(a, i) in shown"
							:key="a.name"
							type="button"
							class="ss-card ss-card--row"
							:style="{ '--i': i }"
							@click="go('contractor-agreement', { name: a.name })"
						>
							<span class="ss-avatar" :class="`tone-${a.status_tone}`"
								><Icon name="file" :size="18"
							/></span>
							<span class="ss-card-main">
								<span class="ss-card-title">{{ a.title }}</span>
								<span class="ss-card-meta"
									>{{ a.project_name }}
									<template v-if="suppliers > 1"> · {{ a.supplier_name }}</template></span
								>
								<span class="ss-progress">
									<span :style="{ width: `${Math.min(a.progress_percent || 0, 100)}%` }"></span>
									<em>เบิกแล้ว {{ num(a.progress_percent) }}%</em>
								</span>
							</span>
							<span class="ss-qty"
								><b>{{ money(a.total_amount, { short: true }) }}</b
								><small>{{ a.status_label }}</small></span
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
import TopBar from "../../shared/components/TopBar.vue";
import { boot, go, money, num, show_error } from "../../shared/api.js";
import { matches, use_wide } from "../../shared/table.js";
import { capi } from "../api.js";

const COLUMNS = [
	{ key: "title", label: "สัญญา / โครงการ", sort: true, class: "col-subject" },
	{ key: "progress_percent", label: "เบิกแล้ว", sort: true, class: "is-num" },
	{ key: "total_amount", label: "มูลค่า (บาท)", sort: true, class: "is-num" },
	{ key: "status_label", label: "สถานะ", sort: true, class: "col-status" },
];
const wide = use_wide();
const txt = ref("");
const data = ref(null);
const failed = ref(false);
const loading = ref(false);
const suppliers = (boot.suppliers || []).length;
const returned = computed(() => (data.value?.claims || []).filter((c) => c.status === "Returned"));
const shown = computed(() =>
	(data.value?.agreements || []).filter((a) =>
		matches(txt.value, a.title, a.name, a.project_name, a.supplier_name)
	)
);

async function load() {
	if (!suppliers) return;
	loading.value = true;
	failed.value = false;
	try {
		data.value = await capi("get_home");
	} catch (error) {
		show_error(error);
		if (data.value === null) failed.value = true;
	} finally {
		loading.value = false;
	}
}
load();
</script>
