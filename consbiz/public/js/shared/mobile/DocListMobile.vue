<!-- รายการเอกสารบนมือถือแบบใหม่: การ์ดสรุปยอด/VAT → แท็บเป็นตัวกรอง (ค้างบนจอเมื่อเลื่อน) → รายการยาว
     ข้อมูลและตัวกรองทั้งหมดเป็นของ DocList.vue -->
<template>
	<div class="m-page">
		<label v-if="searching" class="m-find">
			<Icon name="search" :size="18" />
			<input ref="input" type="search" :value="search" :placeholder="placeholder" enterkeyhint="search" @input="$emit('update:search', $event.target.value)" />
			<button type="button" aria-label="ปิดค้นหา" @click="$emit('close-search')"><Icon name="x" :size="18" /></button>
		</label>
		<section class="m-hero m-hero--sum" :class="{ 'is-stale': loading }">
			<span class="m-hero-top"><span class="m-hero-label">ยอดรวม (บาท)</span><span class="m-hero-chip">{{ total ?? "…" }} ใบ</span></span>
			<b class="m-hero-value"><CountUp :value="sums.amount || 0" /></b>
			<dl>
				<div><dt>ก่อน VAT</dt><dd>{{ money(sums.net) }}</dd></div>
				<div><dt>VAT</dt><dd>{{ money(sums.tax) }}</dd></div>
			</dl>
		</section>
			<div class="m-tabrow">
				<div ref="strip" class="m-tabs" role="tablist" aria-label="สถานะ">
					<button
						v-for="t in tabs"
						:key="t.value"
						type="button"
						role="tab"
						:aria-selected="t.value === modelValue"
						:class="{ 'is-active': t.value === modelValue, 'is-late': t.value === 'late' && t.count }"
						@click="$emit('update:modelValue', t.value)"
					>
						{{ t.label }}<span v-if="t.count != null">{{ t.count }}</span>
					</button>
				</div>
				<button type="button" class="m-filter" :class="{ 'is-active': filter_count }" :aria-label="filter_count ? `ตัวกรอง ใช้อยู่ ${filter_count}` : 'ตัวกรอง'" @click="$emit('filters')">
					<Icon name="filter" :size="18" />
					<i v-if="filter_count">{{ filter_count }}</i>
				</button>
			</div>

		<div class="m-list">
			<slot name="chips" />
			<Skeleton v-if="rows === null" :rows="6" />
			<LoadError v-else-if="failed" @retry="$emit('reload')" />
			<div v-else-if="!rows.length" class="m-empty">
				<i><Icon :name="config.icon" :size="26" /></i>
				<b>ไม่มี{{ config.label }}{{ empty_text ? "ที่ตรงกับตัวกรอง" : "ในแท็บนี้" }}</b>
				<button v-if="empty_text" type="button" class="ss-btn ss-btn--soft" @click="$emit('clear')">ล้างคำค้นและตัวกรอง</button>
			</div>
			<div v-else class="m-rows" :class="{ 'is-first': first }">
				<button v-for="(row, i) in rows" :key="row.name" type="button" class="m-row" :style="{ '--i': Math.min(i, 10) }" @click="go_doc(kind, 'doc', { name: row.name })">
					<span class="m-line"><b>{{ row.party || row.title || row.name }}</b><b v-if="row.amount != null">{{ money(row.amount) }}</b></span>
					<span class="m-line is-sub"><span>{{ row.project_name || row.project || "ไม่ระบุโครงการ" }}</span></span>
					<span class="m-line is-sub">
						<span>{{ [row.name, note(row).detail].filter(Boolean).join(" · ") }}</span>
						<em class="m-status" :class="`is-${note(row).tone}`">{{ note(row).text }}</em>
					</span>
				</button>
			</div>
			<button v-if="rows?.length && more" ref="tail" type="button" class="m-more" :disabled="loading" @click="$emit('more')">
				<span v-if="loading" class="ss-spinner"></span>
				<template v-else>โหลดเพิ่ม ({{ rows.length }} จาก {{ total }})</template>
			</button>
		</div>
	</div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from "vue";
import Icon from "../components/Icon.vue";
import LoadError from "../components/LoadError.vue";
import Skeleton from "../components/Skeleton.vue";
import CountUp from "./CountUp.vue";
import { DOC_KINDS, go_doc } from "../docs/kinds.js";
import { today, money, thai_date } from "../api.js";
import { first_play } from "./lab.js";

const props = defineProps({
	kind: String,
	modelValue: String,
	tabs: Array,
	rows: Array,
	total: Number,
	sums: { type: Object, default: () => ({}) },
	more: Boolean,
	loading: Boolean,
	failed: Boolean,
	search: String,
	searching: Boolean,
	placeholder: String,
	filter_count: Number,
	empty_text: String,
});
const emit = defineEmits(["update:modelValue", "update:search", "close-search", "filters", "reload", "more", "clear"]);
const config = computed(() => DOC_KINDS[props.kind]);
const first = first_play(`list:${props.kind}`);

const DAY = 86400000;
const days_to = (date) => Math.round((new Date(String(date).slice(0, 10)) - new Date(today())) / DAY);
// บรรทัดสาม: ป้ายสถานะ (สีตามความหมาย) + รายละเอียดข้างเลขที่ เรื่องด่วนกว่าขึ้นป้ายก่อน: ช้า > วันนี้ > ทำไปบางส่วน > สถานะ
function note(row) {
	const waiting = row.docstatus === 1 && (row.overdue || ["amber", "rose"].includes(row.status_tone));
	const received = props.kind === "po" && Number(row.per_received) >= 100;
	const part = partial(row);
	if (!waiting || !row.due || received) return { text: part || row.status_label, tone: part ? "blue" : row.status_tone, detail: thai_date(row.date) };
	const days = days_to(row.due);
	const verb = props.kind === "po" ? "ส่ง" : props.kind === "pi" ? "จ่าย" : "ใช้";
	if (days < 0) return { text: `ช้า ${-days} วัน`, tone: "rose", detail: part };
	if (days === 0) return { text: `${verb}วันนี้`, tone: "amber", detail: part };
	return { text: part || row.status_label, tone: part ? "blue" : row.status_tone, detail: `${verb} ${thai_date(row.due, { year: days > 180 })}` };
}
function partial(row) {
	const [field, label] = { po: ["per_received", "รับ"], mr: ["per_ordered", "สั่ง"] }[props.kind] || [];
	const value = Math.round(Number(row[field]) || 0);
	return row.docstatus === 1 && value > 0 && value < 100 ? `${label} ${value}%` : "";
}

const input = ref(null);
watch(() => props.searching, (on) => on && nextTick(() => input.value?.focus()));
// แท็บที่เลือกอยู่ในระยะเห็นเสมอ
const strip = ref(null);
watch(
	() => [props.modelValue, props.tabs.some((t) => t.count != null)],
	() =>
		nextTick(() => {
			const on = strip.value?.querySelector(".is-active");
			if (on) strip.value.scrollTo({ left: on.offsetLeft - 72, behavior: "smooth" });
		}),
	{ immediate: true }
);
// ใกล้ท้ายรายการ = โหลดต่อเอง (ปุ่มยังอยู่เผื่อกดเอง)
const tail = ref(null);
const observer = new IntersectionObserver(([entry]) => entry.isIntersecting && !props.loading && emit("more"), { rootMargin: "400px" });
watch(tail, (el, old) => {
	if (old) observer.unobserve(old);
	if (el) observer.observe(el);
});
onBeforeUnmount(() => observer.disconnect());
</script>
