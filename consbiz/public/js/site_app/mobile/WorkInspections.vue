<!-- ตรวจงานบนมือถือ: การ์ดสรุปที่รอ → ใบขอตรวจงาน / Punch List (หน้าดูและฟอร์มใช้ views/project_docs ร่วมกับจอใหญ่) -->
<template>
	<div>
		<SiteTop title="ตรวจงาน"><button type="button" class="ss-icon-btn" :class="{ 'is-spinning': loading }" aria-label="โหลดใหม่" @click="load"><Icon name="refresh" :size="20" /></button></SiteTop>
		<div class="m-page m-body sf-page st-fabspace">
			<section v-if="s" class="m-hero"><span class="m-hero-label">รอตรวจ</span><strong class="m-hero-value">{{ s.inspections_pending }} ใบ</strong><dl class="st-split"><div><dt>ไม่ผ่าน รอขอตรวจซ้ำ</dt><dd>{{ s.inspections_failed }} ใบ</dd></div><div><dt>Punch List ค้างแก้</dt><dd>{{ s.punch_open }} รายการ</dd></div></dl></section>
			<SegTabs v-if="boot.can.inspection && boot.can.punch_list" v-model="tab" :options="[{ value: 'inspection', label: 'ขอตรวจงาน' }, { value: 'punch', label: 'Punch List' }]" />
			<FindBox v-model="txt" label="เรื่อง งาน หรือตำแหน่ง" />
			<ListState :loading="loading" :ready="!!rows" :failed="failed" :empty="!shown.length" :icon="txt ? 'search' : 'search-check'" :title="txt ? 'ไม่พบรายการ' : tab === 'punch' ? 'ยังไม่มี Punch List' : 'ยังไม่มีใบขอตรวจงาน'" @retry="load">
				<div class="m-rows"><button v-for="r in shown.slice(0, limit)" :key="r.name" type="button" class="m-row m-todo" @click="go('site-doc', { kind: tab, name: r.name })"><span><b>{{ r.title || r.name }}</b><small>{{ tab === "punch" ? r.name : [r.wbs, r.location].filter(Boolean).join(" · ") }}</small><small>{{ note(r) }}</small></span><em class="m-status" :class="`is-${r.status_tone === 'teal' ? 'green' : r.status_tone}`">{{ tab === "punch" && r.open_items > 0 && r.docstatus === 1 ? `ค้าง ${r.open_items}` : r.status_label }}</em></button></div>
				<button v-if="shown.length > limit" type="button" class="m-more" @click="limit += 50">ดูเพิ่ม</button>
			</ListState>
		</div>
		<CreateFab v-if="can_create" :key="tab" :label="tab === 'punch' ? 'สร้าง Punch List' : 'ขอตรวจงาน'" :options="[{ key: 'new', onclick: () => go('site-form', { kind: tab, name: 'new' }) }]" />
	</div>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import Icon from "../../shared/components/Icon.vue";
import CreateFab from "../../shared/mobile/CreateFab.vue";
import FindBox from "./FindBox.vue";
import ListState from "./ListState.vue";
import SegTabs from "./SegTabs.vue";
import SiteTop from "./SiteTop.vue";
import { boot, call, go, remember_tab, show_error, state, thai_date } from "../../shared/api.js";
import { matches } from "../../shared/table.js";

const tab = ref((state.route.params.tab === "punch" && boot.can.punch_list) || !boot.can.inspection ? "punch" : "inspection");
const s = computed(() => state.summaries.work);
const rows = ref(null);
const loading = ref(false);
const failed = ref(false);
const txt = ref("");
const limit = ref(50);
const shown = computed(() => (rows.value || []).filter((r) => matches(txt.value, r.title, r.wbs, r.item_name, r.location, r.name)));
const can_create = computed(() => s.value?.construction_management && (tab.value === "punch" ? boot.can.create_punch_list : boot.can.create_inspection));
const note = (r) => (tab.value === "punch" ? [thai_date(r.date), r.inspection_request && `อ้าง ${r.inspection_request}`] : [r.inspection_date ? `นัด ${thai_date(r.inspection_date)}` : `ขอ ${thai_date(r.request_date)}`, r.inspector]).filter(Boolean).join(" · ");
let seq = 0;
async function load() {
	const mine = ++seq;
	loading.value = true;
	failed.value = false;
	try {
		const result = await call("consbiz.site_app.get_inspections", { project: state.project.name, kind: tab.value });
		if (mine === seq) rows.value = result;
	} catch (error) {
		if (mine !== seq) return;
		failed.value = true;
		show_error(error);
	} finally {
		if (mine === seq) loading.value = false;
	}
}
watch(tab, (value) => {
	remember_tab("inspections", value, "inspection");
	rows.value = null;
	load();
});
load();
</script>
