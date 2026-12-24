<!-- บอร์ด 4 ขั้น จอเมาส์ลากการ์ดข้ามช่องได้เฉพาะที่สิทธิ์ยอม (move_action) มือถือปัดทีละช่อง เปลี่ยนขั้นในหน้ารายละเอียด -->
<template>
	<div class="td-board">
		<section v-for="s in STEPS" :key="s.key" class="td-lane" :class="{ 'is-ok': drag && move_action(drag, s.key), 'is-no': drag && drag.status !== s.key && !move_action(drag, s.key) }" :aria-label="s.label" @dragover="over($event, s.key)" @drop.prevent="drop(s.key)">
			<h2 class="td-h">{{ s.label }} <small>{{ lanes[s.key].length }}</small></h2>
			<button v-for="r in lanes[s.key]" :key="r.name" type="button" class="td-kard" :draggable="mouse" @dragstart="start($event, r)" @dragend="drag = null" @click="go('todo-item', { name: r.name })">
				<b>{{ r.title }}</b>
				<small v-if="!hide_project">{{ r.project_name }}</small>
				<span v-if="r.items_total" class="td-pct"><span class="td-track"><BarFill tag="i" :value="r.progress" /></span>{{ Math.round(r.progress) }}%</span>
				<span class="td-kard-foot"><em v-if="tag(r)" class="td-pill" :class="`is-${tag(r).tone}`">{{ tag(r).label }}</em><span class="td-who"><span class="ss-avatar" :class="`tone-${tone(r.assignees[0] || '')}`" :title="r.assignees.map((u) => users[u]).join(', ')">{{ initials(users[r.assignees[0]] || "?") }}</span><small v-if="r.assignees.length > 1">+{{ r.assignees.length - 1 }}</small></span></span>
			</button>
			<p v-if="!lanes[s.key].length" class="td-note">ไม่มีงาน</p>
		</section>
	</div>
</template>

<script setup>
import { computed, ref } from "vue";
import BarFill from "../../../shared/components/BarFill.vue";
import { go, initials, tone } from "../../../shared/api.js";
import { move_action, pill, STEPS } from "./todo.js";

const props = defineProps({ rows: Array, users: Object, today: String, hide_project: Boolean });
const emit = defineEmits(["move"]);
const mouse = matchMedia("(hover: hover) and (pointer: fine)").matches;
const drag = ref(null);
const lanes = computed(() => Object.fromEntries(STEPS.map((s) => [s.key, props.rows.filter((r) => r.status === s.key)])));
// ช่องบอกขั้นอยู่แล้ว ป้ายเหลือแค่กำหนด
const tag = (r) => (["Done", "To Review"].includes(r.status) ? null : pill(r, props.today));

function start(event, row) {
	drag.value = row;
	event.dataTransfer.effectAllowed = "move";
	event.dataTransfer.setData("text/plain", row.name);
}
function over(event, to) {
	if (drag.value && move_action(drag.value, to)) event.preventDefault();
}
function drop(to) {
	const row = drag.value;
	drag.value = null;
	const action = row && move_action(row, to);
	if (action) emit("move", row, action);
}
</script>
