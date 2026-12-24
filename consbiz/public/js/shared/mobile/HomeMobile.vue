<!-- Home มือถือแบบใหม่ (Desktop.vue เมื่อ lab_on): ค้นหา → การ์ดสวัสดี + ทางลัด 4 ปุ่มที่ผู้ใช้เลือกเอง → รอคุณทำ → ทุกหมวด
     ข้อมูลและกติกาของแต่ละแถวอยู่ใน home.js เมนูล่างของหน้านี้อยู่ใน AppShell (home_tabs) -->
<template>
	<div>
		<TopBar title="Home" no_project>
			<template #title>
				<component :is="can_pick ? 'button' : 'div'" :type="can_pick ? 'button' : undefined" class="m-home-title" :aria-haspopup="can_pick ? 'dialog' : undefined" @click="can_pick && open_company()">
					<b>Home</b>
					<small v-if="boot.companies?.length"><span>{{ state.company || "ทุกบริษัท" }}</span><Icon v-if="can_pick" name="chevron-down" :size="13" /></small>
				</component>
			</template>
		</TopBar>
		<div class="m-page m-body m-home">
			<button v-if="open_search" type="button" class="m-find is-page" @click="open_search()"><Icon name="search" :size="18" /> ค้นหาทั้งระบบ</button>
			<InstallCard />
			<section class="m-hero">
				<div class="m-hello">
					<div>
						<span class="m-hero-label">สวัสดี</span>
						<b>{{ hello }}</b>
						<p v-if="total">มี <strong>{{ total }} เรื่อง</strong> รอคุณอยู่</p>
						<p v-else-if="loading">กำลังดูงานของคุณ…</p>
						<p v-else-if="!failed">{{ no_project ? "ยังไม่ได้เลือกโครงการ" : "ไม่มีงานค้าง" }}</p>
					</div>
					<button type="button" aria-haspopup="dialog" @click="editing = true">แก้ทางลัด</button>
				</div>
				<div class="m-four">
					<button v-for="s in shortcuts" :key="s.key" type="button" @click="s.open()"><i><Icon :name="s.icon" :size="22" /></i>{{ s.label }}</button>
					<button v-if="!shortcuts.length" type="button" @click="editing = true"><i><Icon name="plus" :size="22" /></i>เพิ่มทางลัด</button>
				</div>
			</section>

			<div v-if="failed" class="m-alert is-inline" role="status">
				<Icon name="alert" :size="20" /><span>โหลดงานค้างบางส่วนไม่สำเร็จ</span>
				<button type="button" @click="load(true)">ลองใหม่</button>
			</div>
			<section v-if="rows.length || no_project">
				<h2 class="m-home-h">รอคุณทำ</h2>
				<div class="m-rows">
					<button v-for="r in shown" :key="r.key" type="button" class="m-row m-todo" @click="r.open()">
						<Icon :name="r.icon" :size="21" />
						<span><b>{{ r.label }}</b><small v-if="r.note">{{ r.note }}</small></span>
						<em class="m-status" :class="`is-${r.tone}`">{{ r.count }}</em>
						<Icon name="chevron-right" :size="18" />
					</button>
					<button v-if="no_project" type="button" class="m-row m-todo" aria-haspopup="dialog" @click="open_picker()">
						<Icon name="hardhat" :size="21" /><span><b>เลือกโครงการ</b><small>เพื่อดูงานค้างของหน้างาน</small></span><Icon name="chevron-right" :size="18" />
					</button>
				</div>
				<button v-if="rows.length > shown.length" type="button" class="m-more" @click="all_rows = true">ดูอีก {{ rows.length - shown.length }} อย่าง</button>
			</section>

			<section>
				<h2 class="m-home-h">ทุกหมวด</h2>
				<div class="m-card m-four is-modules">
					<component :is="m.local ? 'button' : 'a'" v-for="m in modules" :key="m.key" :type="m.local ? 'button' : undefined" :href="m.local ? undefined : m.url" @click="m.local && switch_section(m.section)">
						<i><Icon :name="m.icon" :size="22" /><em v-if="badge(m)">{{ badge(m) > 99 ? "99+" : badge(m) }}</em></i>{{ m.label }}
					</component>
				</div>
			</section>
		</div>
		<ShortcutSheet :open="editing" :groups="groups" :picked="picked_keys" @close="editing = false" />
	</div>
</template>

<script setup>
import { computed, inject, onMounted, ref, watch } from "vue";
import Icon from "../components/Icon.vue";
import InstallCard from "../components/InstallCard.vue";
import TopBar from "../components/TopBar.vue";
import ShortcutSheet from "./ShortcutSheet.vue";
import { app, is_filter_section } from "../app.js";
import { boot, call, state, switch_section } from "../api.js";
import { module_badge, module_list } from "../modules.js";
import { default_shortcuts, has_module, shortcut_groups, TODO_SECTIONS, todo_rows } from "./home.js";

const SHOWN = 5;
// งานจากแอปพนักงาน (คนละ bundle) AppShell ไม่ได้โหลดให้
const REMOTE = { approve: "consbiz.approvals.get_summary", self: "consbiz.self_service.get_summary" };

const open_company = inject("open_company_picker", null);
const open_picker = inject("open_project_picker");
const open_search = inject("open_global_search", null);
const reload_summary = inject("reload_summary");
const can_pick = (boot.companies || []).length > 1;
const modules = module_list();
const editing = ref(false);
const all_rows = ref(false);

const name = boot.full_name || boot.user || "";
const hello = /^(คุณ|นาย|นาง)/.test(name) ? name : `คุณ${name}`;

const rows = computed(todo_rows);
const shown = computed(() => (all_rows.value ? rows.value : rows.value.slice(0, SHOWN)));
const total = computed(() => rows.value.reduce((sum, r) => sum + (r.one ? 1 : r.count), 0));
// หมวดของหน้างานยังไม่มีตัวเลขจนกว่าจะเลือกโครงการ
const sources = computed(() =>
	TODO_SECTIONS.filter((key) => has_module(key) && (REMOTE[key] || (app.summary_api[key] && (state.project || is_filter_section(key)))))
);
const no_project = computed(() => !state.project && TODO_SECTIONS.some((key) => has_module(key) && app.summary_api[key] && !is_filter_section(key)));
const failed = computed(() => sources.value.some((key) => state.summary_failed[key]));
const loading = computed(() => sources.value.some((key) => !state.summaries[key] && !state.summary_failed[key]));

function badge(m) {
	if (m.local) return module_badge(m, state);
	const s = state.summaries[m.section];
	return m.section === "approve" ? s?.total || 0 : (s?.missing_out || 0) + (s?.overdue_clearing || 0);
}

async function load_remote(key) {
	try {
		state.summaries[key] = await call(REMOTE[key]);
		delete state.summary_failed[key];
	} catch {
		state.summary_failed[key] = true;
	}
}
// local = โหลดตัวเลขของหมวดใน bundle นี้ใหม่ด้วย (เปิดแอปครั้งแรก AppShell โหลดอยู่แล้ว)
function load(local) {
	for (const key of sources.value) {
		if (REMOTE[key]) load_remote(key);
		else if (local) reload_summary(key);
	}
}
onMounted(() => load(Object.keys(state.summaries).length > 0));
// เปลี่ยนบริษัท/โครงการ: AppShell ล้างตัวเลขทั้งหมดแล้วโหลดเฉพาะของ bundle นี้
watch(() => [state.company, state.project?.name], () => load(false));

const groups = shortcut_groups();
const all = new Map(groups.flatMap((g) => g.items).map((s) => [s.key, s]));
const saved = ref(boot.home_shortcuts);
const picked_keys = computed(() => (saved.value ? saved.value.filter((key) => all.has(key)) : default_shortcuts(all)));
const shortcuts = computed(() => picked_keys.value.map((key) => all.get(key)));
watch(editing, (open) => !open && (saved.value = boot.home_shortcuts));
</script>
