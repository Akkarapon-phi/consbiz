<!-- รายการทั่วไป (KindList.vue) บนมือถือแบบใหม่: การ์ดสรุป (ถ้าชนิดนั้นมี kind.summary) → แท็บเลื่อนได้ → แถว 3 บรรทัด
     ข้อมูล ตัวกรอง และการเปิดแถวเป็นของ KindList.vue หน้านี้แสดงผลอย่างเดียว -->
<template>
	<div class="m-page">
		<label v-if="searching" class="m-find">
			<Icon name="search" :size="18" />
			<input ref="input" type="search" :value="search" :placeholder="`ค้นหา${kind.label}`" enterkeyhint="search" @input="$emit('update:search', $event.target.value)" />
			<button type="button" aria-label="ปิดค้นหา" @click="$emit('close-search')"><Icon name="x" :size="18" /></button>
		</label>
		<section v-if="summary" class="m-hero m-hero--sum" :class="{ 'is-stale': loading }">
			<span class="m-hero-top"><span class="m-hero-label">{{ summary.label }}</span><span class="m-hero-chip">{{ summary.count }} ใบ</span></span>
			<b class="m-hero-value"><CountUp :value="summary.value" /></b>
			<dl><div v-for="p in summary.parts" :key="p.label"><dt>{{ p.label }}</dt><dd>{{ money(p.value) }}</dd></div></dl>
		</section>
		<div class="m-tabrow">
			<div ref="strip" class="m-tabs" role="tablist" aria-label="สถานะ">
				<button v-for="t in tabs" :key="t.value" type="button" role="tab" :aria-selected="t.value === modelValue" :class="{ 'is-active': t.value === modelValue, 'is-late': t.value === kind.alert_tab && t.count }" @click="$emit('update:modelValue', t.value)">
					{{ t.label }}<span>{{ t.count }}</span>
				</button>
			</div>
		</div>
		<div class="m-list">
			<Skeleton v-if="loading && !shown.length" :rows="6" />
			<LoadError v-else-if="failed" @retry="$emit('reload')" />
			<div v-else-if="!shown.length" class="m-empty">
				<i><Icon :name="kind.icon" :size="26" /></i>
				<b>ไม่มี{{ kind.label }}{{ search ? "ที่ตรงกับคำค้น" : "ในแท็บนี้" }}</b>
				<button v-if="search" type="button" class="ss-btn ss-btn--soft" @click="$emit('close-search')">ล้างคำค้น</button>
			</div>
			<div v-else class="m-rows" :class="{ 'is-first': first }">
				<button v-for="row in shown" :key="row.name" type="button" class="m-row" @click="$emit('open', row)">
					<span class="m-line"><b>{{ lines(row)[0] || row.name }}</b><b v-if="kind.amount">{{ money(row[kind.amount]) }}</b></span>
					<span v-if="lines(row)[1]" class="m-line is-sub"><span>{{ lines(row)[1] }}</span></span>
					<span class="m-line is-sub">
						<span>{{ [row[kind.date] && `${kind.date_short || kind.date_label} ${thai_date(row[kind.date], { year: true })}`, row.name !== lines(row)[0] && row.name, kind.note?.(row)].filter(Boolean).join(" · ") }}</span>
						<em class="m-status" :class="`is-${row.status_tone}`">{{ row.status_label }}</em>
					</span>
				</button>
			</div>
		</div>
	</div>
</template>

<script setup>
import { computed, nextTick, ref, watch } from "vue";
import Icon from "../components/Icon.vue";
import LoadError from "../components/LoadError.vue";
import Skeleton from "../components/Skeleton.vue";
import CountUp from "./CountUp.vue";
import { money, thai_date } from "../api.js";
import { first_play } from "./lab.js";

const props = defineProps({
	view: String,
	kind: Object, // LIST_KINDS
	modelValue: String,
	tabs: Array,
	rows: Array, // ทุกแถว (สรุปยอดไม่ขึ้นกับแท็บ)
	shown: Array,
	loading: Boolean,
	failed: Boolean,
	search: String,
	searching: Boolean,
});
defineEmits(["update:modelValue", "update:search", "close-search", "open", "reload"]);
const first = first_play(`kind:${props.view}`);
// title_first = ชื่อ/เรื่องขึ้นก่อนคู่ค้า (ข้อมูลหลัก หนังสือ พนักงาน)
const lines = (row) => {
	const [a, b] = [props.kind.party(row), props.kind.title(row)];
	const [main, sub] = props.kind.title_first ? [b, a] : [a, b];
	return main ? [main, sub] : [sub, ""];
};
const summary = computed(() => props.kind.summary?.(props.rows || []));

const input = ref(null);
watch(() => props.searching, (on) => on && nextTick(() => input.value?.focus()));
const strip = ref(null);
watch(
	() => [props.modelValue, props.rows],
	() =>
		nextTick(() => {
			const on = strip.value?.querySelector(".is-active");
			if (on) strip.value.scrollTo({ left: on.offsetLeft - 72, behavior: "smooth" });
		}),
	{ immediate: true }
);
</script>
