<!-- รายการงานที่มอบหมาย: หมวดงาน (todo = ทุกโครงการ เริ่มที่ของฉัน) และเมนู งาน ในหมวดโครงการ (pm-todo = โครงการที่เลือก)
     โหลดงานที่เห็นได้ทั้งหมดครั้งเดียว แท็บ/คน/โครงการ/ค้นหา กรองในหน้า -->
<template>
	<div>
		<TopBar title="งาน" :subtitle="in_project ? state.project?.project_name : ''" :no_project="!in_project">
			<template v-if="lab_on" #title>
				<button type="button" class="m-home-title" aria-haspopup="dialog" @click="picking = true">
					<b>งาน</b><small><span>{{ project_label }}</span><Icon name="chevron-down" :size="13" /></small>
				</button>
			</template>
			<template v-if="lab_on" #search>
				<button type="button" class="ss-icon-btn" aria-label="ค้นหางาน" @click="toggle_search"><Icon name="search" :size="22" /></button>
			</template>
		</TopBar>
		<div :class="lab_on ? 'm-page' : 'ss-content'">
			<template v-if="lab_on">
				<label v-if="searching" class="m-find">
					<Icon name="search" :size="18" />
					<input ref="input" v-model="txt" type="search" placeholder="ค้นหางาน" enterkeyhint="search" />
					<button type="button" aria-label="ปิดค้นหา" @click="toggle_search"><Icon name="x" :size="18" /></button>
				</label>
				<section v-if="data" class="m-hero m-hero--sum">
					<span class="m-hero-label">งานของฉันที่ค้าง</span>
					<b class="m-hero-value">{{ mine.length }} <small>เรื่อง</small></b>
					<dl class="td-three"><div v-for="n in 3" :key="n"><dt>{{ GROUPS[n - 1] }}</dt><dd>{{ mine.filter((r) => group_of(r, data.today) === n - 1).length }}</dd></div></dl>
				</section>
				<div class="m-tabrow"><div ref="strip" class="m-tabs" role="tablist" aria-label="กรองงาน">
					<button v-for="t in tabs" :key="t.value" type="button" role="tab" :aria-selected="t.value === tab" :class="{ 'is-active': t.value === tab }" @click="tab = t.value">{{ t.label }}<span>{{ t.count }}</span></button>
				</div></div>
			</template>
			<ListHead v-else v-model="tab" v-model:search="txt" :tabs="tabs" search_placeholder="ค้นหางาน" :loading="loading" :create="data?.can_create ? 'มอบหมายงาน' : ''" @refresh="load" @create="create">
				<template v-if="projects.length > 1 && !in_project" #filters>
					<SelectBox v-model="project" :options="[{ value: '', label: 'ทุกโครงการ' }, ...projects]" aria-label="โครงการ" />
				</template>
			</ListHead>

			<div class="td-body">
				<div v-if="people.length > 1" class="td-people" role="group" aria-label="กรองตามคน">
					<button type="button" :class="{ 'is-active': !who }" :aria-pressed="!who" @click="who = ''">ทุกคน</button>
					<button v-for="p in people" :key="p.user" type="button" :class="{ 'is-active': who === p.user }" :aria-pressed="who === p.user" @click="who = p.user">{{ p.name }} <span>{{ p.count }}</span></button>
				</div>
				<Skeleton v-if="!data && loading" :rows="6" />
				<LoadError v-else-if="failed" title="โหลดงานไม่สำเร็จ" @retry="load" />
				<Empty v-else-if="!shown.length" icon="list-checks" :title="txt ? 'ไม่มีงานที่ตรงกับคำค้น' : EMPTY[tab]" />
				<section v-for="g in groups" v-else :key="g.label">
					<h2 v-if="g.label" class="td-h" :class="{ 'is-late': g.late }">{{ g.label }} <small>{{ g.rows.length }}</small></h2>
					<div class="td-rows">
						<button v-for="r in g.rows" :key="r.name" type="button" class="td-row" @click="go('todo-item', { name: r.name })">
							<i class="td-dot" :class="`is-${r.status.replace(' ', '-').toLowerCase()}`"><Icon v-if="r.status === 'Done'" name="check" :size="14" :stroke="3" /></i>
							<span class="td-main">
								<b>{{ r.title }}</b>
								<small>{{ note(r) }}</small>
								<span v-if="r.items_total" class="td-meter"><span class="td-track"><BarFill tag="i" :value="r.progress" /></span><em>{{ Math.round(r.progress) }}%</em></span>
							</span>
							<span class="td-end">
								<em v-if="r.pill" class="td-pill" :class="`is-${r.pill.tone}`">{{ r.pill.label }}</em>
								<span class="td-who"><span class="ss-avatar" :class="`tone-${tone(r.assignees[0] || '')}`" :title="names(r)">{{ initials(user(r.assignees[0])) }}</span><small v-if="r.assignees.length > 1">+{{ r.assignees.length - 1 }}</small></span>
							</span>
						</button>
					</div>
				</section>
				<p v-if="data?.truncated" class="td-note">แสดงงานที่ค้าง 500 รายการล่าสุด</p>
			</div>
		</div>
		<CreateFab v-if="lab_on && data?.can_create" label="มอบหมายงาน" :options="[{ key: 'new', onclick: create }]" />
		<Sheet :open="picking" title="โครงการ" @close="picking = false">
			<div class="m-options">
				<button v-for="p in [{ value: '', label: 'ทุกโครงการ' }, ...projects]" :key="p.value" type="button" class="m-option" :class="{ 'is-active': p.value === project }" @click="(project = p.value), (picking = false)"><span>{{ p.label }}</span></button>
			</div>
		</Sheet>
	</div>
</template>

<script setup>
import { computed, inject, nextTick, onMounted, ref, watch } from "vue";
import BarFill from "../../../shared/components/BarFill.vue";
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
import { call, go, initials, remember_tab, show_error, state, tone } from "../../../shared/api.js";
import { API, GROUPS, group_of, pill } from "./todo.js";

const EMPTY = { me: "ไม่มีงานค้างของคุณ", review: "ไม่มีงานรอตรวจ", by: "ยังไม่มีงานที่คุณสั่ง", all: "ยังไม่มีงานค้าง", done: "ยังไม่มีงานที่เสร็จใน 60 วันนี้" };
const view = state.route.view;
const in_project = view === "pm-todo";
const reload_summary = inject("reload_summary");
const first = in_project ? "all" : "me";
const tab = ref(EMPTY[state.route.params.tab] ? state.route.params.tab : first);
const data = ref(null);
const loading = ref(false);
const failed = ref(false);
const txt = ref("");
const searching = ref(false);
const input = ref(null);
const project = ref("");
const picking = ref(false);
const who = ref("");

async function load() {
	loading.value = true;
	failed.value = false;
	try {
		data.value = await call(`${API}get_todos`, in_project ? { project: state.project?.name } : {});
	} catch (error) {
		failed.value = !data.value;
		show_error(error);
	} finally {
		loading.value = false;
	}
}
onMounted(() => {
	load();
	reload_summary("todo");
});
const strip = ref(null);
watch(
	[tab, data],
	() =>
		nextTick(() => {
			const on = strip.value?.querySelector(".is-active");
			if (on) strip.value.scrollTo({ left: on.offsetLeft - 72, behavior: "smooth" });
		}),
	{ immediate: true }
);
watch(tab, (value) => {
	who.value = "";
	remember_tab(view, value, first);
});

const user = (id) => data.value.users[id] || id || "?";
const names = (r) => r.assignees.map(user).join(", ");
const open = (r) => r.status !== "Done";
const scope = computed(() => (data.value?.rows || []).filter((r) => !project.value || r.project === project.value));
const mine = computed(() => scope.value.filter((r) => r.mine && open(r) && r.status !== "To Review"));
const TABS = {
	me: { label: "ของฉัน", match: (r) => r.mine && open(r) },
	review: { label: "รอฉันตรวจ", match: (r) => r.status === "To Review" && (in_project ? r.can_review : r.by_me) },
	by: { label: "ฉันสั่ง", match: (r) => r.by_me && open(r) },
	all: { label: "ทั้งหมด", match: open },
	done: { label: "เสร็จแล้ว", match: (r) => !open(r) },
};
const tabs = computed(() =>
	(in_project ? ["all", "me", "review", "done"] : ["me", "review", "by", "all", "done"]).map((value) => ({
		value,
		label: TABS[value].label,
		count: scope.value.filter(TABS[value].match).length,
	}))
);
const matched = computed(() => scope.value.filter(TABS[tab.value].match));
// กรองตามคนเฉพาะแท็บที่มีงานของหลายคน
const people = computed(() => {
	if (!["all", "by"].includes(tab.value)) return [];
	const count = {};
	for (const r of matched.value) for (const u of r.assignees) count[u] = (count[u] || 0) + 1;
	return Object.entries(count).map(([id, n]) => ({ user: id, name: user(id), count: n })).sort((a, b) => b.count - a.count);
});
const shown = computed(() => {
	const q = txt.value.trim().toLowerCase();
	return matched.value
		.filter((r) => (!who.value || r.assignees.includes(who.value)) && (!q || `${r.title} ${r.project_name} ${r.name} ${names(r)}`.toLowerCase().includes(q)))
		.map((r) => ({ ...r, pill: pill(r, data.value.today) }));
});
const groups = computed(() => {
	if (tab.value === "done" || tab.value === "review") return [{ rows: shown.value }];
	return GROUPS.map((label, i) => ({ label, late: !i, rows: shown.value.filter((r) => group_of(r, data.value.today) === i) })).filter((g) => g.rows.length);
});
const projects = computed(() => [...new Map((data.value?.rows || []).map((r) => [r.project, { value: r.project, label: r.project_name }])).values()]);
const project_label = computed(() => projects.value.find((p) => p.value === project.value)?.label || "ทุกโครงการ");
const note = (r) => [!in_project && r.project_name, r.items_total ? `ย่อย ${r.items_done}/${r.items_total}` : "", r.by_me ? "" : `จาก ${user(r.assigned_by)}`].filter(Boolean).join(" · ");

function toggle_search() {
	searching.value = !searching.value;
	txt.value = "";
	if (searching.value) nextTick(() => input.value?.focus());
}
const create = () => go("todo-form", { name: "new", project: in_project ? state.project?.name : project.value || undefined });
</script>
