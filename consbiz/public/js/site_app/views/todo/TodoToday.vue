<!-- หน้าเบื้องต้นของงาน (ตกลง 2026-12-24): วันนี้ฉันต้องทำอะไร
     แถบ 7 วัน → เลยกำหนด (ปักไว้เสมอ) → รอฉันตรวจ → งานของวันที่เลือก → (วันนี้) กำลังทำอยู่ / ยังไม่มีกำหนด  มุมมองอื่นอยู่หน้า todo-all -->
<template>
	<div>
		<TopBar title="งาน" no_project :back_to="STAFF && lab_on ? 'checkin' : undefined">
			<template v-if="lab_on" #title><div class="m-home-title"><b>งาน</b><small>{{ data ? `ของฉันค้าง ${mine.length} เรื่อง` : "" }}</small></div></template>
			<template v-if="lab_on" #search><button type="button" class="ss-icon-btn" aria-label="ดูงานทั้งหมด" title="ดูงานทั้งหมด" @click="open_all('me')"><Icon name="list-checks" :size="22" /></button></template>
		</TopBar>
		<div :class="lab_on ? 'm-page m-body' : 'ss-content td-body'">
			<section class="td-week" :class="{ 'm-hero': lab_on }" aria-label="เลือกวัน">
				<div class="td-week-top">
					<b>{{ long_day }}</b>
					<button v-if="!lab_on && data?.can_create" type="button" class="ss-btn ss-btn--primary" @click="create"><Icon name="plus" :size="18" />มอบหมายงาน</button>
				</div>
				<div class="td-days">
					<button v-for="d in days" :key="d.date" type="button" :class="{ 'is-active': d.date === day }" :aria-pressed="d.date === day" :aria-label="`${thai_date(d.date)} ${d.count} งาน`" @click="day = d.date">
						<small>{{ d.label }}</small><b>{{ Number(d.date.slice(8)) }}</b><i :class="{ 'is-on': d.count }"></i>
					</button>
				</div>
			</section>
			<Skeleton v-if="!data && loading" :rows="5" />
			<LoadError v-else-if="failed" title="โหลดงานไม่สำเร็จ" @retry="load" />
			<template v-else-if="data">
				<section v-for="s in sections" :key="s.key">
					<h2 class="td-h" :class="{ 'is-late': s.key === 'late' }">{{ s.label }} <small>{{ s.rows.length }}</small></h2>
					<TodoRows :rows="s.rows" :users="data.users" :today="data.today" :people="s.key === 'review'" @done="done" />
				</section>
				<Empty v-if="!day_rows.length && (day !== data.today || !sections.length)" icon="list-checks" :title="day === data.today ? 'วันนี้ไม่มีงานค้าง' : `ไม่มีงานครบกำหนด ${thai_date(day)}`" />
				<button type="button" class="td-more" @click="open_all('me')">ดูงานทั้งหมด <Icon name="chevron-right" :size="17" /></button>
			</template>
		</div>
		<CreateFab v-if="lab_on && data?.can_create" label="มอบหมายงาน" :options="[{ key: 'new', onclick: create }]" />
	</div>
</template>

<script setup>
import { computed, ref } from "vue";
import Empty from "../../../shared/components/Empty.vue";
import Icon from "../../../shared/components/Icon.vue";
import LoadError from "../../../shared/components/LoadError.vue";
import Skeleton from "../../../shared/components/Skeleton.vue";
import TopBar from "../../../shared/components/TopBar.vue";
import CreateFab from "../../../shared/mobile/CreateFab.vue";
import { lab_on } from "../../../shared/mobile/lab.js";
import { STAFF } from "../../../shared/staff.js";
import { go, thai_date, today as local_today } from "../../../shared/api.js";
import { add_day, DOW, dow } from "./todo.js";
import { use_todos } from "./use_todos.js";
import TodoRows from "./TodoRows.vue";

const DAY_NAMES = ["อาทิตย์", "จันทร์", "อังคาร", "พุธ", "พฤหัสบดี", "ศุกร์", "เสาร์"];
const { data, loading, failed, load, done } = use_todos();
const now = computed(() => data.value?.today || local_today());
const picked = ref(null);
const day = computed({ get: () => picked.value || now.value, set: (value) => (picked.value = value) });
const long_day = computed(() => `${day.value === now.value ? "วันนี้ " : ""}วัน${DAY_NAMES[dow(day.value)]}ที่ ${thai_date(day.value, { year: true })}`);

const rows = computed(() => data.value?.rows || []);
const mine = computed(() => rows.value.filter((r) => r.mine && ["Open", "Working"].includes(r.status)));
const due = (date) => mine.value.filter((r) => r.due_date === date);
const days = computed(() =>
	Array.from({ length: 7 }, (_, n) => {
		const date = add_day(now.value, n);
		return { date, label: n ? DOW[dow(date)] : "วันนี้", count: due(date).length };
	})
);
const day_rows = computed(() => due(day.value));
const sections = computed(() => {
	const is_today = day.value === now.value;
	return [
		{ key: "late", label: "เลยกำหนด", rows: mine.value.filter((r) => r.due_date && r.due_date < now.value) },
		{ key: "review", label: "รอคุณตรวจ", rows: rows.value.filter((r) => r.by_me && r.status === "To Review") },
		{ key: "day", label: is_today ? "ครบกำหนดวันนี้" : `ครบกำหนด ${thai_date(day.value)}`, rows: day_rows.value },
		{ key: "working", label: "กำลังทำอยู่", rows: is_today ? mine.value.filter((r) => r.status === "Working" && (!r.due_date || r.due_date > now.value)) : [] },
		{ key: "none", label: "ยังไม่มีกำหนด", rows: is_today ? mine.value.filter((r) => r.status === "Open" && !r.due_date) : [] },
	].filter((s) => s.rows.length);
});
const open_all = (tab) => go("todo-all", { tab });
const create = () => go("todo-form", { name: "new" });
</script>
