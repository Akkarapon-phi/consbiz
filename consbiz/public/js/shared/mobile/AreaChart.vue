<!-- กราฟเส้นโค้งพื้นที่ แตะที่เดือนเพื่อดูยอด points = [{ key, label, value }] v-model = ลำดับที่เลือก -->
<template>
	<div class="m-chart">
		<svg :viewBox="`0 0 ${W} ${H}`" preserveAspectRatio="none" aria-hidden="true">
			<defs>
				<linearGradient :id="uid" x1="0" y1="0" x2="0" y2="1">
					<stop offset="0" class="m-chart-from" /><stop offset="1" class="m-chart-to" />
				</linearGradient>
			</defs>
			<path :d="`${line}L${W - PAD} ${H}L${PAD} ${H}z`" :fill="`url(#${uid})`" />
			<path :d="line" class="m-chart-line" vector-effect="non-scaling-stroke" />
		</svg>
		<div class="m-chart-hits" role="group" :aria-label="label">
			<button
				v-for="(p, i) in points"
				:key="p.key"
				type="button"
				:class="{ 'is-active': i === modelValue }"
				:aria-pressed="i === modelValue"
				:aria-label="`${p.label} ${money(p.value)} บาท`"
				@click="$emit('update:modelValue', i)"
			>
				<i :style="{ top: `${(dots[i][1] / H) * 100}%` }"></i><span>{{ p.label }}</span>
			</button>
		</div>
	</div>
</template>

<script setup>
import { computed, getCurrentInstance } from "vue";
import { money } from "../api.js";

const props = defineProps({ points: { type: Array, required: true }, modelValue: Number, label: String });
defineEmits(["update:modelValue"]);
const uid = `m-area-${getCurrentInstance().uid}`;
const W = 600;
const H = 200;
const TOP = 16;
const PAD = computed(() => W / props.points.length / 2).value;

const dots = computed(() => {
	const peak = Math.max(1, ...props.points.map((p) => p.value));
	return props.points.map((p, i) => [PAD + (i * (W - PAD * 2)) / Math.max(1, props.points.length - 1), H - 6 - (p.value / peak) * (H - TOP - 6)]);
});
// โค้งแนวนอนที่ทุกจุด (ควบคุมกึ่งกลาง) = ไม่โค้งเลยค่าจริง ไม่ต่ำกว่า 0
const line = computed(() =>
	dots.value.reduce((d, [x, y], i, all) => {
		if (!i) return `M${x} ${y}`;
		const [px, py] = all[i - 1];
		const mid = (px + x) / 2;
		return `${d}C${mid} ${py} ${mid} ${y} ${x} ${y}`;
	}, "")
);
</script>
