<!-- แผนการตัดบนมือถือ: การ์ดเหล็กที่ใช้ → รายการแผน (หน้าแผนใช้ views/work/RebarPlan.vue ร่วมกับจอใหญ่) -->
<template>
	<div>
		<SiteTop title="แผนการตัด"><button type="button" class="ss-icon-btn" :class="{ 'is-spinning': loading }" aria-label="โหลดใหม่" @click="load"><Icon name="refresh" :size="20" /></button></SiteTop>
		<div class="m-page m-body sf-page st-fabspace">
			<section v-if="rows?.length" class="m-hero"><span class="m-hero-label">เหล็กที่ใช้</span><strong class="m-hero-value">{{ num(Math.round(sum("total_weight"))) }} กก.</strong><dl class="st-split"><div><dt>แผนตัด</dt><dd>{{ rows.length }} แผน</dd></div><div><dt>เศษทิ้งเฉลี่ย</dt><dd>{{ loss.toFixed(1) }}%</dd></div></dl></section>
			<FindBox v-model="txt" label="ค้นหาแผนตัดเหล็ก" />
			<ListState :loading="loading" :ready="!!rows" :failed="failed" :empty="!shown.length" :icon="txt ? 'search' : 'list-ordered'" :title="txt ? 'ไม่พบรายการ' : 'ยังไม่มีแผนตัดเหล็ก'" @retry="load">
				<div class="m-rows"><button v-for="r in shown" :key="r.name" type="button" class="m-row m-todo" @click="go('rebar-plan', { name: r.name })"><span><b>{{ r.title || r.name }}</b><small>{{ r.name }} · {{ thai_date(r.date, { year: true }) }}</small><small>{{ num(r.pieces) }} ชิ้น · ใช้ {{ num(Math.round(r.total_stock_length || 0)) }} ม. · เศษทิ้ง {{ (r.loss_percent || 0).toFixed(1) }}%</small></span><span class="st-end st-big"><b>{{ num(Math.round(r.total_weight || 0)) }}</b><small>กก.</small></span></button></div>
			</ListState>
		</div>
		<CreateFab v-if="boot.can.bar_cut_write" label="แผนตัดเหล็ก" :options="[{ key: 'new', label: 'แผนตัดเหล็ก', onclick: () => go('rebar-plan', { name: 'new' }) }]" />
	</div>
</template>

<script setup>
import { computed, ref } from "vue";
import Icon from "../../shared/components/Icon.vue";
import CreateFab from "../../shared/mobile/CreateFab.vue";
import FindBox from "./FindBox.vue";
import ListState from "./ListState.vue";
import SiteTop from "./SiteTop.vue";
import { boot, call, go, num, show_error, state, thai_date } from "../../shared/api.js";
import { matches } from "../../shared/table.js";

const rows = ref(null);
const loading = ref(false);
const failed = ref(false);
const txt = ref("");
const shown = computed(() => (rows.value || []).filter((r) => matches(txt.value, r.name, r.title)));
const sum = (f) => rows.value.reduce((n, r) => n + (r[f] || 0), 0);
// เศษทิ้งเฉลี่ยถ่วงตามความยาวเหล็กที่ใช้
const loss = computed(() => (sum("total_stock_length") ? rows.value.reduce((n, r) => n + (r.loss_percent || 0) * (r.total_stock_length || 0), 0) / sum("total_stock_length") : 0));
async function load() {
	loading.value = true;
	failed.value = false;
	try {
		rows.value = await call("consbiz.bar_cut_app.get_plans", { project: state.project.name });
	} catch (error) {
		failed.value = true;
		show_error(error);
	} finally {
		loading.value = false;
	}
}
load();
</script>
