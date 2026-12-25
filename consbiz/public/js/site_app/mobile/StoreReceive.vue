<!-- สโตร์ รับของ: รอรับ / รับแล้ว -->
<template>
	<div>
		<SiteTop title="รับของ"><button type="button" class="ss-icon-btn" :class="{ 'is-spinning': loading }" aria-label="โหลดใหม่" @click="load"><Icon name="refresh" :size="20" /></button></SiteTop>
		<div class="m-page m-body sf-page">
			<SegTabs v-if="can_receive" v-model="tab" :options="[{ value: 'pending', label: 'รอรับ', count: pending?.length }, { value: 'done', label: 'รับแล้ว' }]" />
			<FindBox v-model="txt" label="ผู้ขาย เลขที่ หรือชื่อของ" />
			<ListState :loading="loading" :ready="!!list" :failed="failed" :empty="!rows.length" :icon="txt ? 'search' : 'check'" :title="txt ? 'ไม่พบรายการ' : tab === 'pending' ? 'ไม่มีของรอรับ' : 'ยังไม่มีใบรับของ'" @retry="load">
				<div v-if="tab === 'pending'" class="m-rows"><PendingRow v-for="d in rows" :key="d.name" :d="d" /></div>
				<div v-else class="m-rows">
					<button v-for="d in rows" :key="d.name" type="button" class="m-row m-todo" @click="go('receipt', { doctype: d.doctype, name: d.name })">
						<span><b>{{ d.party || "ไม่ระบุผู้ส่ง" }}</b><small class="st-one st-ink">{{ names_text(d.items) }}</small><small>{{ [d.name, d.delivery_note, d.employer && "ผู้ว่าจ้างจัดหา"].filter(Boolean).join(" · ") }}</small></span>
						<span class="st-end"><small>{{ relative_date(d.date) }} {{ short_time(d.time) }}</small><em v-if="d.rejected" class="m-status is-rose">มีตีกลับ</em></span>
					</button>
				</div>
			</ListState>
		</div>
	</div>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import Icon from "../../shared/components/Icon.vue";
import FindBox from "./FindBox.vue";
import ListState from "./ListState.vue";
import PendingRow from "./PendingRow.vue";
import SegTabs from "./SegTabs.vue";
import SiteTop from "./SiteTop.vue";
import { boot, call, go, relative_date, remember_tab, short_time, show_error, state } from "../../shared/api.js";
import { matches } from "../../shared/table.js";
import { names_text } from "./store.js";

const can_receive = boot.can.receive || boot.can.receive_employer;
const tab = ref(state.route.params.tab === "done" || !can_receive ? "done" : "pending");
const pending = ref(null);
const done = ref(null);
const loading = ref(false);
const failed = ref(false);
const txt = ref("");
const list = computed(() => (tab.value === "pending" ? pending.value : done.value));
const rows = computed(() => (list.value || []).filter((d) => matches(txt.value, d.name, d.party, d.delivery_note, ...d.items.names)));

async function load() {
	loading.value = true;
	failed.value = false;
	const target = tab.value === "pending" ? pending : done;
	try {
		target.value = await call(target === pending ? "get_pending_receipts" : "get_receipt_history", { project: state.project.name });
	} catch (error) {
		failed.value = true;
		show_error(error);
	} finally {
		loading.value = false;
	}
}
watch(
	tab,
	(value) => {
		remember_tab("receive", value, "pending");
		load();
	},
	{ immediate: true }
);
</script>
