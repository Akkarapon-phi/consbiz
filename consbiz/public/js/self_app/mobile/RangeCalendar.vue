<!-- เลือกช่วงวันบนปฏิทิน: แตะวันเริ่ม แล้วแตะวันสุดท้าย (แตะวันเดียว = วันเดียว แตะครั้งที่สามเริ่มใหม่) v-model:from / v-model:to = YYYY-MM-DD -->
<template>
	<section class="m-card sf-cal sf-range">
		<header>
			<button type="button" class="ss-icon-btn" aria-label="เดือนก่อน" @click="move(-1)"><Icon name="chevron-left" :size="20" /></button>
			<b aria-live="polite">{{ MONTHS[at.m] }} {{ at.y + 543 }}</b>
			<button type="button" class="ss-icon-btn" aria-label="เดือนถัดไป" @click="move(1)"><Icon name="chevron-right" :size="20" /></button>
		</header>
		<div class="sf-grid">
			<small v-for="d in DOW" :key="d">{{ d }}</small>
			<span v-for="n in blanks" :key="`b${n}`"></span>
			<button
				v-for="d in days"
				:key="d.iso"
				type="button"
				:class="{ 'is-in': d.iso > from && d.iso < to, 'is-from': d.iso === from, 'is-to': d.iso === to, 'is-today': d.iso === now }"
				:aria-pressed="!!from && d.iso >= from && d.iso <= to"
				:aria-label="thai_date(d.iso, { year: true })"
				@click="pick(d.iso)"
			>{{ d.day }}</button>
		</div>
	</section>
</template>

<script setup>
import { computed, ref } from "vue";
import Icon from "../../shared/components/Icon.vue";
import { thai_date, today } from "../../shared/api.js";
import { DOW, iso_of, MONTHS } from "../attendance.js";

const props = defineProps({ from: { type: String, default: "" }, to: { type: String, default: "" } });
const emit = defineEmits(["update:from", "update:to"]);
const now = today();
const [y, m] = (props.from || now).split("-").map(Number);
const at = ref({ y, m: m - 1 });
const blanks = computed(() => new Date(at.value.y, at.value.m, 1).getDay());
const days = computed(() =>
	Array.from({ length: new Date(at.value.y, at.value.m + 1, 0).getDate() }, (_, i) => ({ day: i + 1, iso: iso_of(new Date(at.value.y, at.value.m, i + 1)) }))
);
function move(n) {
	const d = new Date(at.value.y, at.value.m + n, 1);
	at.value = { y: d.getFullYear(), m: d.getMonth() };
}
function pick(iso) {
	if (!props.from || props.from !== props.to || iso < props.from) emit("update:from", iso);
	emit("update:to", iso);
}
</script>
