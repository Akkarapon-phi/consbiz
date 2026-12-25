<!-- สโตร์ เบิกของ: ใครเบิก ใช้ที่ไหน → เลือกของพร้อมจำนวน → ตรวจและเบิก / ประวัติ -->
<template>
	<div :class="{ 'ss-has-bar': bar }">
		<SiteTop title="เบิกของ">
			<button v-if="bar" type="button" class="st-link" @click="clear">ล้าง</button>
			<button v-else-if="!done" type="button" class="ss-icon-btn" :class="{ 'is-spinning': loading }" aria-label="โหลดใหม่" @click="load"><Icon name="refresh" :size="20" /></button>
		</SiteTop>
		<div class="m-page m-body sf-page">
			<div v-if="done" class="m-empty sf-done">
				<i><Icon name="check" :size="28" /></i><b>เบิกของแล้ว</b><p>{{ [done.name, done.who].filter(Boolean).join(" · ") }}</p>
				<div class="m-rows st-inner"><div v-for="l in done.lines" :key="l.item_code" class="m-row m-todo"><span><b>{{ l.item_name }}</b><small>เหลือในคลัง {{ num(l.left) }} {{ l.uom }}</small></span><span class="st-end st-big"><b>{{ num(l.qty) }}</b><small>{{ l.uom }}</small></span></div></div>
				<div class="st-two-btn"><button type="button" class="ss-btn ss-btn--soft" @click="show_history">ดูประวัติ</button><button type="button" class="ss-btn ss-btn--primary" @click="done = null">เบิกรายต่อไป</button></div>
			</div>
			<template v-else>
				<SegTabs v-if="boot.can.issue && !count" v-model="tab" :options="[{ value: 'new', label: 'เบิกใหม่' }, { value: 'history', label: 'ประวัติ' }]" />
				<ListState v-if="tab === 'new'" :loading="loading" :ready="!!stock" :failed="failed" @retry="load">
					<div class="st-lines">
						<Picker v-model="who" label="ผู้เบิก" placeholder="ชื่อผู้มารับของ" :options="people" allow_text clearable />
						<Picker v-model="wbs" label="ใช้กับงาน" placeholder="ไม่ระบุ" :options="wbs_options" clearable empty_text="โครงการนี้ยังไม่มีแผนงาน" />
						<label><span>หมายเหตุ</span><input v-model="remarks" placeholder="ถ้ามี" autocomplete="off" /></label>
					</div>
					<section>
						<h2 class="m-home-h">เบิกอะไร</h2>
						<PickItems v-model="cart" :items="available" left_label="เหลือหลังเบิก" />
					</section>
				</ListState>
				<template v-else>
					<FindBox v-model="txt" label="ผู้เบิก เลขที่ หรือชื่อของ" />
					<ListState :loading="loading" :ready="!!history" :failed="failed" :empty="!found.length" :icon="txt ? 'search' : 'issue'" :title="txt ? 'ไม่พบรายการ' : 'ยังไม่มีการเบิก'" @retry="load">
						<article v-for="d in found" :key="d.name" class="m-card st-item">
							<div class="st-between"><h3>{{ issuer_of(d) || "ไม่ระบุผู้เบิก" }}</h3><small class="st-mute">{{ relative_date(d.date) }} {{ short_time(d.time) }}</small></div>
							<small class="st-mute">{{ d.name }} · บันทึกโดย {{ d.owner }}</small>
							<small v-if="d.items[0]?.wbs" class="st-mute">{{ d.items[0].wbs }} {{ d.items[0].task }}</small>
							<dl class="m-pairs"><div v-for="(r, n) in d.items" :key="n"><dt>{{ r.item_name }}</dt><dd>{{ num(r.qty) }} {{ r.uom }}</dd></div></dl>
						</article>
					</ListState>
				</template>
			</template>
		</div>
		<SendBar v-if="bar" :title="`${count} รายการ`" :note="over ? 'มีจำนวนเกินของในคลัง' : who || 'ยังไม่ใส่ชื่อผู้เบิก'" label="ตรวจและเบิก" :disabled="over || !lines.length" @send="checking = true" />
		<Sheet :open="checking" title="ยืนยันเบิก" :subtitle="[who || 'ไม่ใส่ชื่อผู้เบิก', wbs_label].filter(Boolean).join(' · ')" @close="checking = false">
			<div class="st-check">
				<div class="m-rows"><div v-for="l in lines" :key="l.item_code" class="m-row m-todo"><span><b>{{ l.item_name }}</b><small>เหลือ {{ num(l.left) }} {{ l.uom }}</small></span><span class="st-end st-big"><b>{{ num(l.qty) }}</b><small>{{ l.uom }}</small></span></div></div>
				<p class="sf-hint">ตัดยอดในคลังทันที</p>
			</div>
			<template #footer><button type="button" class="ss-btn ss-btn--primary ss-btn--lg ss-btn--block" :disabled="saving" @click="submit"><span v-if="saving" class="ss-spinner"></span>ยืนยันเบิก</button></template>
		</Sheet>
	</div>
</template>

<script setup>
import { computed, inject, ref, watch } from "vue";
import Icon from "../../shared/components/Icon.vue";
import Picker from "../../shared/components/Picker.vue";
import Sheet from "../../shared/components/Sheet.vue";
import SendBar from "../../shared/mobile/SendBar.vue";
import FindBox from "./FindBox.vue";
import ListState from "./ListState.vue";
import PickItems from "./PickItems.vue";
import SegTabs from "./SegTabs.vue";
import SiteTop from "./SiteTop.vue";
import { boot, call, num, post, relative_date, remember_tab, short_time, show_error, state, use_leave_guard, vibrate } from "../../shared/api.js";
import { matches } from "../../shared/table.js";
import { use_hidden_nav } from "./nav.js";
import { issuer_of, round3, take_item } from "./store.js";

const reload_summary = inject("reload_summary");
const project = state.project.name;
const tab = ref(state.route.params.tab === "history" || !boot.can.issue ? "history" : "new");
const stock = ref(null);
const history = ref(null);
const wbs_options = ref([]);
const loading = ref(false);
const failed = ref(false);
const txt = ref("");
const cart = ref({});
const who = ref(null);
const wbs = ref(null);
const remarks = ref("");
const checking = ref(false);
const saving = ref(false);
const done = ref(null);

const available = computed(() => (stock.value || []).filter((i) => i.balance > 0).map((i) => ({ ...i, stock: round3(i.balance) })));
const count = computed(() => Object.keys(cart.value).length);
const bar = computed(() => tab.value === "new" && !done.value && count.value > 0);
const lines = computed(() =>
	available.value.filter((i) => cart.value[i.item_code] > 0).map((i) => ({ item_code: i.item_code, item_name: i.item_name, uom: i.uom, qty: cart.value[i.item_code], left: round3(i.stock - cart.value[i.item_code]) }))
);
const over = computed(() => lines.value.some((l) => l.left < 0));
const wbs_label = computed(() => wbs_options.value.find((o) => o.value === wbs.value)?.label || wbs.value || "");
// คนที่เคยเบิกในโครงการนี้ขึ้นให้เลือก พิมพ์ชื่อใหม่ก็ได้
const people = computed(() => [...new Set((history.value || []).map(issuer_of).filter(Boolean))].map((n) => ({ value: n, label: n })));
const found = computed(() => (history.value || []).filter((d) => matches(txt.value, d.name, issuer_of(d), d.owner, ...d.items.map((r) => r.item_name))));
use_hidden_nav(bar);
use_leave_guard(() => bar.value);

function clear() {
	cart.value = {};
}
function show_history() {
	done.value = null;
	tab.value = "history";
}
async function load_new() {
	const [data, options] = await Promise.all([call("get_stock", { project }), wbs_options.value.length ? null : call("get_wbs", { project })]);
	stock.value = data.items;
	if (options) wbs_options.value = options;
	const code = take_item.value;
	take_item.value = null;
	if (code && available.value.some((i) => i.item_code === code)) cart.value = { ...cart.value, [code]: Math.min(1, available.value.find((i) => i.item_code === code).stock) };
	// ชื่อคนที่เคยเบิก: ไม่จำเป็นต่อการเบิก โหลดไม่ได้ก็พิมพ์ชื่อเองได้
	history.value ??= await call("get_issue_history", { project }).catch(() => null);
}
async function load() {
	loading.value = true;
	failed.value = false;
	try {
		if (tab.value === "new") await load_new();
		else history.value = await call("get_issue_history", { project });
	} catch (error) {
		failed.value = true;
		show_error(error);
	} finally {
		loading.value = false;
	}
}
async function submit() {
	saving.value = true;
	try {
		const result = await post("submit_issue", { project, items: lines.value.map((l) => ({ item_code: l.item_code, qty: l.qty, wbs: wbs.value })), issued_to: who.value || "", remarks: remarks.value });
		vibrate([12, 60, 18]);
		checking.value = false;
		done.value = { name: result.name, who: who.value, lines: lines.value };
		cart.value = {};
		who.value = wbs.value = null;
		remarks.value = "";
		history.value = null;
		window.scrollTo({ top: 0 });
		reload_summary();
		load();
	} catch (error) {
		show_error(error);
	} finally {
		saving.value = false;
	}
}
watch(
	tab,
	(value) => {
		remember_tab("issue", value, "new");
		load();
	},
	{ immediate: true }
);
</script>
