<!-- สโตร์ คลัง: ยอดคงเหลือ แถบสี = เหลือเท่าไรของที่รับเข้ามา (ส้ม = ใกล้หมด) -->
<template>
	<div>
		<SiteTop title="คลัง"><button type="button" class="ss-icon-btn" :class="{ 'is-spinning': loading }" aria-label="โหลดใหม่" @click="load"><Icon name="refresh" :size="20" /></button></SiteTop>
		<div class="m-page">
			<div class="m-body st-tight"><FindBox v-model="txt" label="หาของในคลัง" /></div>
			<div class="m-tabrow"><div ref="strip" class="m-tabs" role="tablist" aria-label="กรองของ">
				<button v-for="f in FILTERS" :key="f.value" type="button" role="tab" :aria-selected="filter === f.value" :class="{ 'is-active': filter === f.value }" @click="filter = f.value">{{ f.label }}<span v-if="items">{{ count(f) }}</span></button>
			</div></div>
			<div class="m-list">
				<ListState :loading="loading" :ready="!!items" :failed="failed" :empty="!rows.length" icon="warehouse" :title="txt ? 'ไม่พบของ' : 'ไม่มีของในตัวกรองนี้'" :note="txt ? 'ลองคำอื่น หรือเปลี่ยนตัวกรอง' : ''" @retry="load">
					<div class="m-rows">
						<button v-for="i in rows.slice(0, limit)" :key="i.item_code" type="button" class="m-row m-todo" @click="detail = i">
							<span><b>{{ i.item_name }}</b><span class="m-bar" :class="is_low(i) ? 'is-low' : 'is-full'"><BarFill :value="bar(i)" /></span><small>{{ [i.employer > 0 && `ผู้ว่าจ้าง ${num(i.employer)}`, i.pending > 0 ? `ค้างส่ง ${num(i.pending)}` : `รับ ${num(i.received)} · ใช้ ${num(i.used)}`].filter(Boolean).join(" · ") }}</small></span>
							<span class="st-end st-big" :class="{ 'is-late': i.balance <= 0 }"><b>{{ num(i.balance) }}</b><small>{{ i.uom }}</small></span>
						</button>
					</div>
					<button v-if="rows.length > limit" type="button" class="m-more" @click="limit += 80">ดูเพิ่มอีก {{ num(rows.length - limit) }} อย่าง</button>
				</ListState>
			</div>
		</div>
		<Sheet :open="!!detail" :title="detail?.item_name" :subtitle="detail?.item_code" @close="detail = null">
			<div v-if="detail" class="st-check">
				<div class="st-big-qty"><strong>{{ num(detail.balance) }}</strong> {{ detail.uom }} คงเหลือ</div>
				<dl class="m-pairs"><div v-for="f in facts" :key="f[0]"><dt>{{ f[0] }}</dt><dd>{{ num(f[1]) }}</dd></div></dl>
			</div>
			<template v-if="boot.can.issue && detail?.balance > 0" #footer><button type="button" class="ss-btn ss-btn--primary ss-btn--lg ss-btn--block" @click="take">เบิกของนี้</button></template>
		</Sheet>
	</div>
</template>

<script setup>
import { computed, nextTick, ref, watch } from "vue";
import BarFill from "../../shared/components/BarFill.vue";
import Icon from "../../shared/components/Icon.vue";
import Sheet from "../../shared/components/Sheet.vue";
import FindBox from "./FindBox.vue";
import ListState from "./ListState.vue";
import SiteTop from "./SiteTop.vue";
import { boot, call, go, num, show_error, state } from "../../shared/api.js";
import { matches } from "../../shared/table.js";
import { is_low, take_item } from "./store.js";

const FILTERS = [
	{ value: "stock", label: "มีของ", test: (i) => i.balance > 0 },
	{ value: "low", label: "ใกล้หมด", test: is_low },
	{ value: "empty", label: "หมด", test: (i) => i.balance <= 0 && i.received > 0 },
	{ value: "pending", label: "ค้างส่ง", test: (i) => i.pending > 0 },
	{ value: "employer", label: "ผู้ว่าจ้าง", test: (i) => i.employer > 0 },
	{ value: "all", label: "ทั้งหมด", test: () => true },
];
const items = ref(null);
const loading = ref(false);
const failed = ref(false);
const txt = ref("");
const filter = ref("stock");
const limit = ref(80);
const detail = ref(null);
const test = computed(() => FILTERS.find((f) => f.value === filter.value).test);
const count = (f) => items.value.filter(f.test).length;
const rows = computed(() => (items.value || []).filter((i) => test.value(i) && matches(txt.value, i.item_name, i.item_code)));
const bar = (i) => (i.received > 0 ? Math.max(0, Math.min(100, (i.balance / i.received) * 100)) : i.balance > 0 ? 100 : 0);
const facts = computed(() => {
	const i = detail.value;
	return [["รับเข้า", i.received], ["ใช้ไป", i.used], ["ของบริษัท", i.company], ["ผู้ว่าจ้างจัดหา", i.employer], ["สั่งแล้วค้างส่ง", i.pending], ["ต้องใช้ตามแผน", i.need]];
});
watch([txt, filter], () => (limit.value = 80));
// แท็บที่เลือกต้องเห็นเสมอ (เปิดที่ "ทั้งหมด" เองเมื่อคลังว่าง)
const strip = ref(null);
watch(filter, () => nextTick(() => strip.value?.scrollTo({ left: strip.value.querySelector(".is-active").offsetLeft - 72, behavior: "smooth" })));

function take() {
	take_item.value = detail.value.item_code;
	detail.value = null;
	go("issue");
}
async function load() {
	loading.value = true;
	failed.value = false;
	try {
		items.value = (await call("get_stock", { project: state.project.name })).items;
		// ยังไม่มีของในคลัง: เปิดที่ "ทั้งหมด" (เห็นรายการค้างส่ง) แทนหน้าว่าง
		if (filter.value === "stock" && !items.value.some((i) => i.balance > 0)) filter.value = "all";
	} catch (error) {
		failed.value = true;
		show_error(error);
	} finally {
		loading.value = false;
	}
}
load();
</script>
