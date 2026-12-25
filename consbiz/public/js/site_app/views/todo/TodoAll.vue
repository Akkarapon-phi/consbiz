<!-- งานทั้งหมด (ตกลง 2026-12-24): รายการ / บอร์ด / ปฏิทิน / ไทม์ไลน์ ใช้ข้อมูลและตัวกรองชุดเดียวกัน จำมุมมองล่าสุดในเครื่อง
     หมวดงาน (todo-all = ทุกโครงการ) และเมนู งานที่มอบหมาย ในหมวดโครงการ (pm-todo = โครงการที่เลือก) -->
<template>
	<div>
		<TopBar title="งานทั้งหมด" :subtitle="in_project ? state.project?.project_name : ''" :no_project="!in_project" :back_to="lab_on ? (in_project ? 'pm' : 'todo') : undefined">
			<template v-if="lab_on" #title>
				<button type="button" class="m-home-title" aria-haspopup="dialog" @click="picking = true">
					<b>{{ tab === "review" ? "รอฉันตรวจ" : "งานทั้งหมด" }}</b><small><span>{{ filter_label }}</span><Icon name="chevron-down" :size="13" /></small>
				</button>
			</template>
			<template v-if="lab_on" #search>
				<button type="button" class="ss-icon-btn" aria-label="ค้นหางาน" @click="toggle_search"><Icon name="search" :size="22" /></button>
			</template>
		</TopBar>
		<div :class="lab_on ? 'm-page' : ['ss-content', { 'ss-content--full': mode === 'timeline' }]">
			<template v-if="lab_on">
				<label v-if="searching" class="m-find">
					<Icon name="search" :size="18" />
					<input ref="input" v-model="txt" type="search" placeholder="ค้นหางาน" enterkeyhint="search" />
					<button type="button" aria-label="ปิดค้นหา" @click="toggle_search"><Icon name="x" :size="18" /></button>
				</label>
			</template>
			<ListHead v-else v-model="tab" v-model:search="txt" :tabs="tabs" search_placeholder="ค้นหางาน" :loading="loading" :create="data?.can_create ? 'มอบหมายงาน' : ''" @refresh="load" @create="create">
				<template #filters>
					<SelectBox v-if="projects.length > 1 && !in_project" v-model="project" variant="tool" :options="[{ value: '', label: 'ทุกโครงการ' }, ...projects]" label="โครงการ" />
					<ViewModes v-if="wide" v-model="mode" :modes="modes" />
				</template>
			</ListHead>

			<ViewModes v-if="!lab_on && !wide" v-model="mode" :modes="modes" class="is-wide" />
			<div class="td-body">
				<div v-if="lab_on && data && mode !== 'calendar'" class="td-bar"><span>{{ shown.length }} งาน</span><FilterIcon :count="filter_count" @click="picking = true" /></div>
				<div v-if="!lab_on && people.length > 1" class="td-people" role="group" aria-label="กรองตามคน">
					<button type="button" :class="{ 'is-active': !who }" :aria-pressed="!who" @click="who = ''">ทุกคน</button>
					<button v-for="p in people" :key="p.user" type="button" :class="{ 'is-active': who === p.user }" :aria-pressed="who === p.user" @click="who = p.user">{{ p.name }} <span>{{ p.count }}</span></button>
				</div>
				<Skeleton v-if="!data && loading" :rows="6" />
				<LoadError v-else-if="failed" title="โหลดงานไม่สำเร็จ" @retry="load" />
				<TodoKanban v-else-if="mode === 'board'" :rows="shown" :users="data.users" :today="data.today" :hide_project="in_project" @move="move" />
				<TodoCalendar v-else-if="mode === 'calendar'" :rows="shown" :users="data.users" :today="data.today" :hide_project="in_project" :project="in_project ? state.project?.name : project" @done="done"><FilterIcon v-if="lab_on" :count="filter_count" @click="picking = true" /></TodoCalendar>
				<TodoTimeline v-else-if="mode === 'timeline'" :rows="shown" :users="data.users" :today="data.today" :hide_project="in_project" />
				<Empty v-else-if="!shown.length" icon="list-checks" :title="txt ? 'ไม่มีงานที่ตรงกับคำค้น' : EMPTY[tab]" />
				<section v-for="g in groups" v-else :key="g.label">
					<h2 v-if="g.label" class="td-h" :class="{ 'is-late': g.late }">{{ g.label }} <small>{{ g.rows.length }}</small></h2>
					<TodoRows :rows="g.rows" :users="data.users" :today="data.today" :hide_project="in_project" people @done="done" />
				</section>
				<p v-if="data?.truncated" class="td-note">แสดงงานที่ค้าง 500 รายการล่าสุด</p>
			</div>
		</div>
		<CreateFab v-if="lab_on && data?.can_create" label="มอบหมายงาน" :options="[{ key: 'new', onclick: create }]" />
		<!-- แบบใหม่: ตัวกรองทั้งหมดอยู่แผ่นเดียว มีผลทันที ที่เลือกอยู่บอกใต้ชื่อหน้า -->
		<Sheet :open="picking" title="ตัวกรอง" @close="picking = false">
			<div class="td-filters">
				<section v-if="tab !== 'review'">
					<h3>แสดงงาน</h3>
					<div role="group" aria-label="แสดงงาน"><button v-for="t in tabs" :key="t.value" type="button" class="ss-choice" :class="{ 'is-active': t.value === tab }" :aria-pressed="t.value === tab" @click="tab = t.value">{{ t.label }} {{ t.count }}</button></div>
				</section>
				<section v-if="projects.length > 1">
					<h3>โครงการ</h3>
					<div role="group" aria-label="โครงการ"><button v-for="p in [{ value: '', label: 'ทุกโครงการ' }, ...projects]" :key="p.value" type="button" class="ss-choice" :class="{ 'is-active': p.value === project }" :aria-pressed="p.value === project" @click="project = p.value">{{ p.label }}</button></div>
				</section>
				<section v-if="people.length > 1 || who">
					<h3>ผู้รับผิดชอบ</h3>
					<div role="group" aria-label="ผู้รับผิดชอบ"><button v-for="p in [{ user: '', name: 'ทุกคน' }, ...people]" :key="p.user" type="button" class="ss-choice" :class="{ 'is-active': p.user === who }" :aria-pressed="p.user === who" @click="who = p.user">{{ p.name }} {{ p.count }}</button></div>
				</section>
			</div>
			<template #footer>
				<div class="m-pick-foot">
					<button type="button" class="ss-btn ss-btn--ghost ss-btn--lg" :disabled="!filter_count" @click="clear_filters">ล้าง</button>
					<button type="button" class="ss-btn ss-btn--primary ss-btn--lg" @click="picking = false">ดู {{ shown.length }} งาน</button>
				</div>
			</template>
		</Sheet>
		<Sheet :open="!!reworking" title="ส่งกลับแก้" :subtitle="reworking?.title" form @close="reworking = null">
			<label class="ss-field"><span class="ss-field-label">ต้องแก้อะไร<em>*</em></span><textarea v-model="reason" class="ss-input" rows="4"></textarea></label>
			<template #footer><button type="button" class="ss-btn ss-btn--primary ss-btn--block ss-btn--lg" :disabled="!reason.trim()" @click="rework">ส่งกลับแก้</button></template>
		</Sheet>
	</div>
</template>

<script setup>
import { computed, inject, nextTick, onBeforeUnmount, ref, watch, watchEffect } from "vue";
import Empty from "../../../shared/components/Empty.vue";
import Icon from "../../../shared/components/Icon.vue";
import ListHead from "../../../shared/components/ListHead.vue";
import LoadError from "../../../shared/components/LoadError.vue";
import SelectBox from "../../../shared/components/SelectBox.vue";
import Sheet from "../../../shared/components/Sheet.vue";
import Skeleton from "../../../shared/components/Skeleton.vue";
import TopBar from "../../../shared/components/TopBar.vue";
import CreateFab from "../../../shared/mobile/CreateFab.vue";
import { lab_on } from "../../../shared/mobile/lab.js";
import { use_wide } from "../../../shared/table.js";
import { go, replace_params, state } from "../../../shared/api.js";
import { GROUPS, group_of } from "./todo.js";
import { use_todos } from "./use_todos.js";
import FilterIcon from "./FilterIcon.vue";
import TodoCalendar from "./TodoCalendar.vue";
import TodoKanban from "./TodoKanban.vue";
import TodoRows from "./TodoRows.vue";
import TodoTimeline from "./TodoTimeline.vue";
import ViewModes from "./ViewModes.vue";

const EMPTY = { me: "ไม่มีงานค้างของคุณ", review: "ไม่มีงานรอตรวจ", by: "ยังไม่มีงานที่คุณสั่ง", all: "ยังไม่มีงานค้าง", done: "ยังไม่มีงานที่เสร็จใน 60 วันนี้" };
const MODES = [
	{ value: "list", label: "รายการ", icon: "list" },
	{ value: "board", label: "บอร์ด", icon: "panel" },
	{ value: "calendar", label: "ปฏิทิน", icon: "calendar" },
	{ value: "timeline", label: "ไทม์ไลน์", icon: "gantt" },
];
const MODE_KEY = "consbiz.todo.mode";
const view = state.route.view;
const in_project = view === "pm-todo";
const wide = use_wide();

// จอแคบไม่มีไทม์ไลน์ (แท่งเล็กเกินอ่าน) ใช้รายการแทนโดยไม่ลืมค่าที่เลือกไว้
const modes = computed(() => MODES.filter((m) => wide.value || m.value !== "timeline"));
const chosen = ref(first_mode());
const mode = computed({
	get: () => (modes.value.some((m) => m.value === chosen.value) ? chosen.value : "list"),
	set: (value) => {
		chosen.value = value;
		try {
			localStorage.setItem(MODE_KEY, value);
		} catch {
			// ใช้เฉพาะครั้งนี้
		}
	},
});
function first_mode() {
	const wanted = state.route.params.mode;
	if (MODES.some((m) => m.value === wanted)) return wanted;
	// เปิดมาที่แท็บเฉพาะของรายการ (รอฉันตรวจ จาก Home) = รายการ
	if (["review", "done"].includes(state.route.params.tab)) return "list";
	try {
		return localStorage.getItem(MODE_KEY) || "list";
	} catch {
		return "list";
	}
}

const { data, loading, failed, load, user, done, set_status } = use_todos(() => (in_project ? { project: state.project?.name } : {}));
const tab = ref(EMPTY[state.route.params.tab] ? state.route.params.tab : "all");
const txt = ref("");
const searching = ref(false);
const input = ref(null);
const project = ref("");
const picking = ref(false);
const who = ref("");

// รอฉันตรวจ / เสร็จแล้ว = แท็บของรายการเท่านั้น (มุมมองอื่นแสดงทุกขั้นอยู่แล้ว)
const LIST_ONLY = ["review", "done"];
watch(mode, (value) => value !== "list" && LIST_ONLY.includes(tab.value) && (tab.value = "all"));
watch(tab, () => (who.value = ""));
watch([tab, mode], () => replace_params(view, { tab: tab.value, mode: mode.value }));

const names = (r) => r.assignees.map(user).join(", ");
const is_open = (r) => r.status !== "Done";
const TABS = {
	all: { label: "ทั้งหมด", match: () => true },
	me: { label: "ของฉัน", match: (r) => r.mine },
	by: { label: "ฉันสั่ง", match: (r) => r.by_me },
	review: { label: "รอฉันตรวจ", match: (r) => r.status === "To Review" && (in_project ? r.can_review : r.by_me) },
	done: { label: "เสร็จแล้ว", match: (r) => !is_open(r) },
};
// รายการซ่อนงานที่เสร็จ (มีแท็บของตัวเอง)
const match = (value) => (r) => TABS[value].match(r) && (mode.value !== "list" || value === "done" || is_open(r));
const scope = computed(() => (data.value?.rows || []).filter((r) => !project.value || r.project === project.value));
// แบบใหม่: มุมมองอยู่เมนูล่างของหน้า (AppShell page_nav) รอตรวจเป็นช่องของตัวเอง จึงไม่อยู่ในแท็บ
const page_nav = inject("page_nav");
let own_nav = null;
watchEffect(() => {
	if (!lab_on.value) {
		if (page_nav.value === own_nav) page_nav.value = null;
		return;
	}
	const reviewing = mode.value === "list" && tab.value === "review";
	const waiting = scope.value.filter(TABS.review.match).length;
	own_nav = [
		...modes.value.map((m) => ({ ...m, view: m.value, active: !reviewing && mode.value === m.value, run: () => open_mode(m.value) })),
		{ view: "review", label: "รอตรวจ", icon: "search-check", badge: waiting, badge_tone: "is-danger", active: reviewing, run: () => ((mode.value = "list"), (tab.value = "review")) },
	];
	page_nav.value = own_nav;
});
function open_mode(value) {
	if (tab.value === "review") tab.value = "all";
	mode.value = value;
	window.scrollTo({ top: 0 });
}
onBeforeUnmount(() => page_nav.value === own_nav && (page_nav.value = null));
const tabs = computed(() =>
	Object.keys(TABS)
		.filter((value) => (mode.value === "list" || !LIST_ONLY.includes(value)) && !(lab_on.value && value === "review"))
		.map((value) => ({ value, label: TABS[value].label, count: scope.value.filter(match(value)).length }))
);
const matched = computed(() => scope.value.filter(match(tab.value)));
const people = computed(() => {
	if (!["all", "by"].includes(tab.value)) return [];
	const count = {};
	for (const r of matched.value) for (const u of r.assignees) count[u] = (count[u] || 0) + 1;
	return Object.entries(count).map(([id, n]) => ({ user: id, name: user(id), count: n })).sort((a, b) => b.count - a.count);
});
const shown = computed(() => {
	const q = txt.value.trim().toLowerCase();
	return matched.value.filter(
		(r) => (!who.value || r.assignees.includes(who.value)) && (!q || `${r.title} ${r.project_name} ${r.name} ${names(r)}`.toLowerCase().includes(q))
	);
});
const groups = computed(() => {
	if (LIST_ONLY.includes(tab.value)) return [{ rows: shown.value }];
	return GROUPS.map((label, i) => ({ label, late: !i, rows: shown.value.filter((r) => group_of(r, data.value.today) === i) })).filter((g) => g.rows.length);
});
const projects = computed(() => [...new Map((data.value?.rows || []).map((r) => [r.project, { value: r.project, label: r.project_name }])).values()]);
const project_label = computed(() => in_project ? state.project?.project_name || state.project?.name : projects.value.find((p) => p.value === project.value)?.label || "ทุกโครงการ");
const scoped = computed(() => !["all", "review"].includes(tab.value));
const filter_count = computed(() => [scoped.value, project.value, who.value].filter(Boolean).length);
const filter_label = computed(() => [scoped.value && TABS[tab.value].label, project_label.value, who.value && user(who.value)].filter(Boolean).join(" · "));
function clear_filters() {
	if (scoped.value) tab.value = "all";
	project.value = who.value = "";
}

// ลากการ์ดบนบอร์ด: ส่งตรวจ = ถามก่อน (รายการย่อยที่ค้าง) ส่งกลับแก้ = ต้องบอกเหตุผล
const reworking = ref(null);
const reason = ref("");
function move(row, action) {
	if (action === "submit") done(row);
	else if (action === "rework") {
		reason.value = "";
		reworking.value = row;
	} else set_status(row, action);
}
async function rework() {
	if (await set_status(reworking.value, "rework", reason.value)) reworking.value = null;
}

function toggle_search() {
	searching.value = !searching.value;
	txt.value = "";
	if (searching.value) nextTick(() => input.value?.focus());
}
const create = () => go("todo-form", { name: "new", project: in_project ? state.project?.name : project.value || undefined });
</script>
