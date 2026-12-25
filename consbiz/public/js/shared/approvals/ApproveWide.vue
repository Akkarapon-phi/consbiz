<!-- หน้าอนุมัติบนจอ ≥768: ซ้าย = กองตามเรื่อง (พับได้) ขวา = เอกสารเต็มใบ + ปุ่ม กดแล้วใบถัดไปขึ้นเอง ลูกศรขึ้นลงเลื่อนใบ -->
<template>
	<div>
		<TopBar title="อนุมัติ" no_project />
		<div class="ss-content ss-content--full ap-page">
			<ListHead v-model="mode" :tabs="tabs" :loading="inbox.loading[mode]" @refresh="load(mode)" />
			<Skeleton v-if="!inbox[mode] && !inbox.failed[mode]" :rows="6" />
			<LoadError v-else-if="inbox.failed[mode]" title="โหลดรายการไม่สำเร็จ" @retry="load(mode)" />
			<Empty v-else-if="!items.length" icon="clipboard-check" :title="history ? 'ยังไม่มีเอกสารที่พิจารณาแล้ว' : 'ไม่มีเอกสารรออนุมัติ'" :text="history ? 'แสดงย้อนหลัง 31 วัน' : ''" />
			<div v-else class="ap-desk">
				<div ref="list" class="ap-list" @keydown.down.prevent="step(1)" @keydown.up.prevent="step(-1)">
					<section v-for="p in piles" :key="p.kind">
						<button type="button" class="ap-group" :aria-expanded="!shut[p.kind]" @click="shut[p.kind] = !shut[p.kind]">
							<Icon :name="p.icon" :size="17" /><b>{{ p.label }}</b><span>{{ p.items.length }}</span><Icon :name="shut[p.kind] ? 'chevron-right' : 'chevron-down'" :size="16" />
						</button>
						<template v-if="!shut[p.kind]">
							<button v-for="i in p.items" :key="i.key" type="button" class="ap-row" :class="{ 'is-active': i.key === item?.key }" :aria-current="i.key === item?.key || undefined" @click="picked = i.key">
								<b>{{ i.head }}</b><b v-if="i.amount" class="ap-num">{{ money(i.amount) }}</b>
								<small>{{ i.who }}</small>
								<small v-if="history" class="ap-num"><span class="ss-tag" :class="`tone-${i.status?.tone}`">{{ i.status?.label }}</span></small>
								<small v-else class="ap-num" :class="{ 'is-late': i.age > LATE_DAYS }">{{ age_text(i.age) }}</small>
							</button>
						</template>
					</section>
				</div>
				<article v-if="item" class="ap-pane">
					<div ref="scroller" class="ap-scroll">
						<header class="ap-head">
							<div>
								<h2>{{ item.head }}</h2>
								<p>{{ [KINDS[item.kind].label, item.row.name, item.who].filter(Boolean).join(" · ") }}<template v-if="!history"> · <span :class="{ 'is-late': item.age > LATE_DAYS }">{{ age_text(item.age) }}</span></template></p>
								<button v-if="KINDS[item.kind].open" type="button" class="ss-link" @click="KINDS[item.kind].open(item.row.name)">เปิดเอกสารเต็ม</button>
							</div>
							<strong v-if="item.amount">{{ money(item.amount) }}</strong>
						</header>
						<ReviewBody :key="item.key" :item="item" :review="review" :history="history" split />
					</div>
					<footer v-if="!history" class="ap-acts"><small>เสร็จแล้วใบถัดไปขึ้นเอง</small><ReviewBar :review="review" /></footer>
				</article>
			</div>
		</div>
	</div>
</template>

<script setup>
import { computed, inject, nextTick, reactive, ref, watch } from "vue";
import Empty from "../components/Empty.vue";
import Icon from "../components/Icon.vue";
import ListHead from "../components/ListHead.vue";
import LoadError from "../components/LoadError.vue";
import Skeleton from "../components/Skeleton.vue";
import TopBar from "../components/TopBar.vue";
import ReviewBar from "./ReviewBar.vue";
import ReviewBody from "./ReviewBody.vue";
import { money } from "../api.js";
import { age_text, KINDS, LATE_DAYS } from "./kinds.js";
import { inbox, items_of, load, piles_of, remove } from "./inbox.js";
import { use_review } from "./review.js";
import { use_opened } from "./use_opened.js";

const props = defineProps({ kind: String, name: String, done: Boolean });
const reload_summary = inject("reload_summary");
const mode = ref(props.done ? "done" : "pending");
const history = computed(() => mode.value === "done");
const items = computed(() => items_of(mode.value));
const tabs = computed(() => [
	{ value: "pending", label: "รออนุมัติ", count: inbox.pending ? items_of("pending").length : undefined },
	{ value: "done", label: "พิจารณาแล้ว" },
]);
const piles = computed(() => piles_of(items.value));
const shut = reactive({});
const list = ref(null);
const scroller = ref(null);

// ลำดับตามที่เห็น (กองที่พับไว้ไม่นับ) ใบที่เลือกหายไป = ใบที่มาแทนที่ตำแหน่งเดิม
const order = computed(() => piles.value.flatMap((p) => (shut[p.kind] ? [] : p.items)));
const picked = ref(null);
const item = computed(() => items.value.find((i) => i.key === picked.value) || null);
let place = 0;
watch(
	[order, picked],
	() => {
		const at = order.value.findIndex((i) => i.key === picked.value);
		if (at >= 0) place = at;
		else if (!item.value) picked.value = (order.value[Math.min(place, order.value.length - 1)] || items.value[0])?.key || null;
	},
	{ immediate: true }
);
function show(key) {
	picked.value = key;
	nextTick(() => list.value?.querySelector(".is-active")?.scrollIntoView({ block: "nearest" }));
}
if (props.kind && piles.value.length) picked.value = piles.value.find((p) => p.kind === props.kind)?.items[0].key || picked.value;
use_opened(props.name, (i) => show(i.key));
function step(by) {
	const next = order.value[order.value.findIndex((i) => i.key === picked.value) + by];
	if (!next) return;
	show(next.key);
	nextTick(() => list.value?.querySelector(".is-active")?.focus({ preventScroll: true }));
}
watch(picked, () => scroller.value && (scroller.value.scrollTop = 0));
watch(mode, (value) => {
	place = 0;
	picked.value = null;
	load(value);
});

const review = use_review(item, ({ key }) => {
	remove(key);
	load("pending");
	reload_summary("approve");
});
</script>
