<!-- ไล่อนุมัติทีละใบบนมือถือแบบใหม่ (approve-pile/<ชนิด หรือ all>) เรียงใบที่รอนานก่อน กดแล้วใบถัดไปขึ้นเอง ข้าม = ไปต่อท้าย
     เปิดเอกสารเต็มแล้วกลับมาอยู่ใบเดิม (flow ใน inbox.js) name = เริ่มที่ใบนั้น -->
<template>
	<div class="ss-has-bar">
		<TopBar back_to="approve" no_project>
			<template #title><div class="m-home-title"><b>{{ kind === "all" ? "ทุกเรื่อง" : KINDS[kind]?.label }}</b><small v-if="item">ใบที่ {{ flow.total - queue.length + 1 }} จาก {{ flow.total }}</small></div></template>
		</TopBar>
		<div class="m-page m-body ap-mobile">
			<Skeleton v-if="!inbox.pending && !inbox.failed.pending" :rows="5" />
			<LoadError v-else-if="inbox.failed.pending" title="โหลดรายการไม่สำเร็จ" @retry="load()" />
			<div v-else-if="!item" class="m-empty">
				<i><Icon name="check" :size="26" /></i><b>{{ kind === "all" ? "อนุมัติครบทุกใบแล้ว" : "หมดกองนี้แล้ว" }}</b>
				<button type="button" class="ss-btn ss-btn--primary" @click="back('approve')">{{ left ? `ยังเหลือเรื่องอื่นอีก ${left} ใบ` : "กลับ" }}</button>
			</div>
			<template v-else>
				<span class="m-bar ap-progress" role="img" :aria-label="`ทำแล้ว ${flow.total - queue.length} จาก ${flow.total} ใบ`"><BarFill :value="((flow.total - queue.length) / flow.total) * 100" /></span>
				<section class="ap-card ap-lead">
					<div class="ap-who"><span class="ss-avatar" :class="`tone-${tone(item.who)}`">{{ initials(item.who || "?") }}</span><span><b>{{ item.who }}</b><small>{{ KINDS[item.kind].label }}</small></span><em class="m-status" :class="{ 'is-rose': item.age > LATE_DAYS }">{{ age_text(item.age) }}</em></div>
					<strong v-if="item.amount">{{ money(item.amount) }}</strong>
					<p>{{ item.head }}</p>
					<button v-if="KINDS[item.kind].open" type="button" class="ap-open" @click="open_full"><span>เปิดเอกสารเต็ม</span><Icon name="chevron-right" :size="18" /></button>
				</section>
				<ReviewBody :key="item.key" :item="item" :review="review" />
			</template>
		</div>
		<Teleport v-if="item" to="#ss-layer"><div class="ss-bottom-bar ss-form-bar ap-bar"><ReviewBar :review="review" :skip="queue.length > 1" @skip="skip" /></div></Teleport>
	</div>
</template>

<script setup>
import { computed, inject, watch } from "vue";
import BarFill from "../components/BarFill.vue";
import Icon from "../components/Icon.vue";
import LoadError from "../components/LoadError.vue";
import Skeleton from "../components/Skeleton.vue";
import TopBar from "../components/TopBar.vue";
import ReviewBar from "../approvals/ReviewBar.vue";
import ReviewBody from "../approvals/ReviewBody.vue";
import { age_text, KINDS, LATE_DAYS } from "../approvals/kinds.js";
import { by_age, flow, inbox, items_of, load, load_detail, remove, start_flow } from "../approvals/inbox.js";
import { use_review } from "../approvals/review.js";
import { back, initials, money, tone } from "../api.js";

const props = defineProps({ kind: { type: String, default: "all" }, name: String, done: Boolean });
const reload_summary = inject("reload_summary");
start_flow(props.kind);

const pending = computed(() => by_age(items_of("pending")));
// ใบที่ข้ามไปต่อท้ายตามลำดับที่ข้าม
const queue = computed(() => {
	const mine = pending.value.filter((i) => props.kind === "all" || i.kind === props.kind);
	const rank = (i) => (flow.skipped.length ? flow.skipped.indexOf(i.key) + 1 : i.row.name === props.name ? -1 : 0);
	return mine.sort((a, b) => rank(a) - rank(b));
});
const item = computed(() => queue.value[0] || null);
const left = computed(() => pending.value.length);
watch(() => queue.value.length, (n) => (flow.total = Math.max(flow.total, n)), { immediate: true });
// โหลดใบถัดไปรอไว้ กดแล้วขึ้นทันที
watch(() => queue.value[1]?.key, () => load_detail(queue.value[1], true), { immediate: true });
watch(() => item.value?.key, () => window.scrollTo({ top: 0 }));

function skip() {
	const key = item.value.key;
	flow.skipped = [...flow.skipped.filter((k) => k !== key), key];
}
function open_full() {
	flow.keep = true;
	KINDS[item.value.kind].open(item.value.row.name);
}
const review = use_review(item, ({ key }) => {
	remove(key);
	load();
	reload_summary("approve");
});
</script>
