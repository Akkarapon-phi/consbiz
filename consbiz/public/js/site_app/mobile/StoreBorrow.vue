<!-- สโตร์ ยืม-คืน: ค้างคืน (คืนครบสภาพปกติได้จากรายการเลย) / คืนครบแล้ว -->
<template>
	<div>
		<SiteTop title="ยืม-คืน"><button type="button" class="ss-icon-btn" :class="{ 'is-spinning': loading }" aria-label="โหลดใหม่" @click="load"><Icon name="refresh" :size="20" /></button></SiteTop>
		<div class="m-page m-body sf-page st-fabspace">
			<SegTabs v-model="tab" :options="[{ value: 'out', label: 'ค้างคืน', count: data?.outstanding.length }, { value: 'done', label: 'คืนครบแล้ว' }]" />
			<FindBox v-model="txt" label="ผู้ยืม เลขที่ หรือเครื่องมือ" />
			<ListState :loading="loading" :ready="!!data" :failed="failed" :empty="!rows.length" :icon="txt ? 'search' : 'check'" :title="txt ? 'ไม่พบรายการ' : tab === 'out' ? 'ไม่มีของค้างคืน' : 'ยังไม่มีใบที่คืนครบ'" @retry="load">
				<template v-if="tab === 'out'">
					<article v-for="b in rows" :key="b.name" class="m-card st-item">
						<button type="button" class="st-between st-open" @click="go('borrow-detail', { name: b.name })"><span><b>{{ b.borrower_name || b.name }}</b><small class="st-mute">{{ b.name }} · ยืม {{ relative_date(b.date) }}</small></span><em v-if="due_tag(b.due_date)" class="m-status" :class="due_tag(b.due_date).tone">{{ due_tag(b.due_date).label }}</em></button>
						<dl class="m-pairs"><div v-for="it in b.items" :key="it.item_code"><dt>{{ it.item_name || it.item_code }}</dt><dd>{{ num(it.outstanding_qty) }} {{ it.uom }}</dd></div></dl>
						<div v-if="boot.can.borrow" class="st-two-btn"><button type="button" class="ss-btn st-ok" @click="quick = b"><Icon name="check" :size="18" />คืนครบ ปกติ</button><button type="button" class="ss-btn ss-btn--soft" @click="go('borrow-detail', { name: b.name })">คืนบางส่วน</button></div>
					</article>
				</template>
				<div v-else class="m-rows"><button v-for="b in rows" :key="b.name" type="button" class="m-row m-todo" @click="go('borrow-detail', { name: b.name })"><span><b>{{ b.borrower_name || b.name }}</b><small>{{ b.name }} · ยืม {{ thai_date(b.date, { year: true }) }}</small></span><em class="m-status is-green">คืนครบ</em></button></div>
			</ListState>
		</div>
		<CreateFab v-if="boot.can.borrow && tab === 'out'" label="ให้ยืม" :options="[{ key: 'new', label: 'ให้ยืม', onclick: () => go('borrow-new') }]" />
		<Sheet :open="!!quick" title="คืนครบ สภาพปกติ" :subtitle="quick?.borrower_name" @close="quick = null">
			<div v-if="quick" class="st-check"><div class="m-rows"><div v-for="it in quick.items" :key="it.item_code" class="m-row m-todo"><span><b>{{ it.item_name || it.item_code }}</b></span><span class="st-end st-big"><b>{{ num(it.outstanding_qty) }}</b><small>{{ it.uom }}</small></span></div></div><p class="sf-hint">ของชำรุด หาย หรืออยากให้ผู้คืนเซ็น ให้ใช้ "คืนบางส่วน"</p></div>
			<template #footer><button type="button" class="ss-btn ss-btn--primary ss-btn--lg ss-btn--block" :disabled="saving" @click="return_all"><span v-if="saving" class="ss-spinner"></span>รับคืน</button></template>
		</Sheet>
	</div>
</template>

<script setup>
import { computed, inject, ref, watch } from "vue";
import Icon from "../../shared/components/Icon.vue";
import Sheet from "../../shared/components/Sheet.vue";
import CreateFab from "../../shared/mobile/CreateFab.vue";
import FindBox from "./FindBox.vue";
import ListState from "./ListState.vue";
import SegTabs from "./SegTabs.vue";
import SiteTop from "./SiteTop.vue";
import { boot, call, go, num, post, relative_date, remember_tab, show_error, state, thai_date, toast } from "../../shared/api.js";
import { matches } from "../../shared/table.js";
import { due_tag } from "./store.js";

const reload_summary = inject("reload_summary");
const tab = ref(state.route.params.tab === "done" ? "done" : "out");
const data = ref(null);
const loading = ref(false);
const failed = ref(false);
const txt = ref("");
const quick = ref(null);
const saving = ref(false);
const rows = computed(() => (data.value?.[tab.value === "out" ? "outstanding" : "returned"] || []).filter((b) => matches(txt.value, b.name, b.borrower_name, ...(b.items || []).map((it) => it.item_name || it.item_code))));

async function load() {
	loading.value = true;
	failed.value = false;
	try {
		data.value = await call("get_borrowings", { project: state.project.name });
	} catch (error) {
		failed.value = true;
		show_error(error);
	} finally {
		loading.value = false;
	}
}
async function return_all() {
	const b = quick.value;
	saving.value = true;
	try {
		await post("consbiz.consbiz.doctype.equipment_borrowing.equipment_borrowing.record_return", { name: b.name, items: b.items.map((it) => ({ item_code: it.item_code, qty: it.outstanding_qty, condition: "Good" })), returned_by: b.borrower_name });
		quick.value = null;
		toast(`${b.borrower_name} คืนครบแล้ว`, "success");
		reload_summary();
		load();
	} catch (error) {
		show_error(error);
	} finally {
		saving.value = false;
	}
}
watch(tab, (value) => remember_tab("borrow", value, "out"));
load();
</script>
