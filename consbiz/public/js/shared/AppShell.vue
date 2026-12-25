<template>
	<div
		class="ss-app"
		:class="{ 'has-nav': show_nav, 'has-side': has_shell }"
		:data-section="state.section"
	>
		<a class="ss-skip-link" href="#ss-main" @click.prevent="focus_main">ข้ามไปที่เนื้อหา</a>
		<!-- แถบล่าง/ปุ่มลอยของแต่ละหน้า (Teleport มาที่นี่: ไม่ให้ transform ตอนเปลี่ยนหน้าดึงตำแหน่ง fixed) -->
		<div id="ss-layer"></div>
		<!-- แถบบน (TopBar.vue ของหน้า Teleport มาที่นี่): แถวบนสุดของโครง เต็มความกว้าง Sidebar และเนื้อหาอยู่ใต้แถวนี้ -->
		<div id="ss-header"></div>
		<!-- เมนูหลักบนแท็บเล็ตและเดสก์ท็อป -->
		<aside v-if="has_shell" class="ss-rail" aria-label="เมนูหลัก">
			<!-- หน้าแรกเปิดจากไอคอนแอปซ้ายสุดของแถบบน (ตกลง 2026-12-10: ไม่มีปุ่มหน้าแรกในแถบข้าง) -->
			<nav id="ss-module-nav" class="ss-rail-list" aria-label="หมวดงาน">
				<!-- ทุกหมวดที่ผู้ใช้มีสิทธิ์ แบ่งตามกลุ่ม (boot.modules กรองสิทธิ์จาก server แล้ว) -->
				<section v-for="g in rail_groups" :key="g.key" class="ss-rail-group" :aria-label="g.label">
					<h2 class="ss-rail-group-title">{{ g.label }}</h2>
					<component
						:is="m.local ? 'button' : 'a'"
						v-for="m in g.modules"
						:key="m.key"
						:type="m.local ? 'button' : undefined"
						:href="m.local ? undefined : m.url"
						class="ss-rail-row ss-rail-mod"
						:class="{
							'is-open': is_open(m),
							'is-active': is_open(m) && active_view === section.home,
						}"
						:aria-current="is_open(m) ? 'true' : undefined"
						:title="module_label(m)"
						:aria-label="module_label(m)"
						@click="m.local && switch_section(m.section)"
					>
						<span class="ss-rail-icon">
							<Icon :name="m.icon" :size="18" :stroke="2.1" />
							<!-- งานรอ = จุดแดง (ตัวเลขล้นขอบไอคอน) จำนวนอยู่ใน title/aria-label -->
							<span v-if="module_badge(m, state)" class="ss-rail-badge" aria-hidden="true"></span>
						</span>
						<span class="ss-rail-text">{{ m.label }}</span>
					</component>
				</section>
			</nav>
			<div class="ss-rail-foot">
				<!-- ตั้งค่าระบบ (ทุกหมวด) ท้ายสุดของแถบข้าง เฉพาะผู้ดูแลระบบ Self Service เป็นคนละ bundle จึงเป็นลิงก์ -->
				<component
					:is="app.sections.settings ? 'button' : 'a'"
					v-if="is_admin()"
					:type="app.sections.settings ? 'button' : undefined"
					:href="app.sections.settings ? undefined : '/conserp/settings'"
					class="ss-rail-row ss-rail-mod"
					:class="{ 'is-open': state.section === 'settings' }"
					:aria-current="state.section === 'settings' ? 'true' : undefined"
					title="ตั้งค่าระบบ"
					aria-label="ตั้งค่าระบบ"
					@click="app.sections.settings && go('settings')"
				>
					<span class="ss-rail-icon"><Icon name="settings" :size="18" :stroke="2.1" /></span>
					<span class="ss-rail-text">ตั้งค่าระบบ</span>
				</component>
				<button
					type="button"
					class="ss-rail-row ss-rail-toggle"
					:title="pin_label"
					:aria-label="pin_label"
					:aria-expanded="side === 'expanded'"
					aria-controls="ss-module-nav"
					@click="toggle_side"
				>
					<span class="ss-rail-icon">
						<Icon
							:name="side === 'expanded' ? 'chevrons-left' : 'chevron-right'"
							:size="18"
							:stroke="2.1"
						/>
					</span>
					<span class="ss-rail-text">{{ pin_label }}</span>
				</button>
			</div>
		</aside>

		<main id="ss-main" class="ss-stage" tabindex="-1" ref="main">
			<Transition :name="`ss-${state.direction}`">
				<component
					:is="view"
					v-if="ready"
					:key="route_key"
					class="ss-view"
					@pick-project="picker = true"
				/>
			</Transition>
		</main>

		<AppTooltip />
		<InstallHelp />
		<ShortcutHelp v-if="app.shortcuts" />
		<GlobalSearch v-if="!boot.guest" :open="search_open" @close="search_open = false" />
		<SettingsDialog
			:open="settings.open"
			:pages="settings.pages"
			:title="settings.title"
			:initial="settings.initial"
			@close="settings.open = false"
		/>

		<DockMenu
			:open="user_menu"
			:anchor="header_user_anchor"
			placement="below"
			:groups="user_groups"
			@close="user_menu = false"
		/>

		<!-- มือถือ: แถบเมนูล่างของหมวด (เฉพาะหน้าหลักของแต่ละเมนู) -->
		<Transition name="ss-nav">
			<nav
				v-if="show_nav"
				class="ss-nav"
				:style="{ '--count': nav_tabs.length }"
				aria-label="เมนูของหมวด"
			>
				<button
					v-for="tab in nav_tabs"
					:key="`${state.section}:${tab.view}`"
					type="button"
					class="ss-nav-item"
					:class="{ 'is-active': nav_active(tab) }"
					:title="tab.label"
					:aria-haspopup="tab.view === MORE || tab.menu ? 'dialog' : undefined"
					:aria-current="nav_active(tab) ? 'page' : undefined"
					:aria-expanded="tab.view === MORE ? more_open : tab.menu ? group_sheet?.group === tab.group : undefined"
					@click="tap_nav(tab)"
				>
					<span class="ss-nav-icon">
						<Icon
							:name="nav_look(tab).icon"
							:size="22"
							:stroke="nav_active(tab) ? 2.4 : 2"
						/>
						<Transition name="ss-pop">
							<span
								v-if="tab.badge"
								:key="tab.badge"
								class="ss-badge"
								:class="tab.badge_tone"
								>{{ tab.badge }}</span
							>
						</Transition>
					</span>
					<span class="ss-nav-label">{{ nav_look(tab).label }}</span>
				</button>
			</nav>
		</Transition>

		<!-- มือถือ: ใช้ sheet เดียวสำหรับกลุ่มและเมนูอื่นๆ เพื่อคงการล็อกเลื่อนหน้าระหว่างเปิดกลุ่ม -->
		<Sheet
			:open="more_open || !!group_sheet"
			:title="group_sheet?.label || 'เมนูอื่นๆ'"
			@close="close_nav_menu"
		>
			<div class="ss-menu-grid">
				<button
					v-for="tab in group_sheet?.tabs || more_tabs"
					:key="tab.view"
					type="button"
					class="ss-menu-tile"
					:class="{ 'is-active': tab.view === active_view }"
					@click="select_nav_item(tab)"
				>
					<span class="ss-menu-tile-icon"><Icon :name="tab.icon" :size="22" /></span>
					<span class="ss-menu-tile-label">{{ tab.label }}</span>
					<span v-if="tab.badge" class="ss-menu-tile-badge" :class="tab.badge_tone">{{ tab.badge }}</span>
				</button>
			</div>
		</Sheet>

		<Sheet
			:open="picker"
			top
			title="เลือกโครงการ"
			:subtitle="
				app.project_filter
					? 'แสดงเอกสารเฉพาะโครงการที่เลือก'
					: 'ข้อมูลทุกหน้าเป็นของโครงการที่เลือก'
			"
			half
			@close="close_picker"
		>
			<div class="ss-search">
				<Icon name="search" :size="18" />
				<input
					v-model="project_txt"
					type="search"
					name="project-search"
					autocomplete="off"
					aria-label="ค้นหาชื่อหรือรหัสโครงการ"
					placeholder="ค้นหาชื่อหรือรหัสโครงการ"
				/>
			</div>
			<div v-if="projects === null" class="ss-options-note">
				<span class="ss-spinner"></span>
			</div>
			<div v-else class="ss-options">
				<!-- ออฟฟิศ: ไม่กรองโครงการ -->
				<button
					v-if="app.project_filter"
					type="button"
					class="ss-option ss-option--project"
					:class="{ 'is-active': !state.project }"
					@click="choose_project(null)"
				>
					<span class="ss-avatar tone-blue"><Icon name="layers" :size="18" /></span>
					<span class="ss-option-main">
						<span class="ss-option-label">ทุกโครงการ</span>
						<span class="ss-option-desc">{{
							state.company ? `ทุกโครงการของ ${company_label}` : "ไม่กรองโครงการ"
						}}</span>
					</span>
					<Icon v-if="!state.project" name="check" :size="18" />
				</button>
				<button
					v-for="p in filtered_projects"
					:key="p.name"
					type="button"
					class="ss-option ss-option--project"
					:class="{ 'is-active': p.name === state.project?.name }"
					@click="choose_project(p)"
				>
					<span class="ss-avatar" :class="`tone-${tone(p.name)}`">{{
						project_abbr(p)
					}}</span>
					<span class="ss-option-main">
						<span class="ss-option-label">{{ p.project_name || p.name }}</span>
						<span class="ss-option-desc">{{ p.name }} · {{ p.company }}</span>
					</span>
					<Icon v-if="p.name === state.project?.name" name="check" :size="18" />
				</button>
				<div v-if="!filtered_projects.length" class="ss-options-note">
					ไม่พบโครงการที่เปิดอยู่
				</div>
			</div>
		</Sheet>

		<!-- กลุ่มออฟฟิศ: เลือกบริษัทจากปุ่มบนแถบบน (TopBar) แทนปุ่มโครงการ -->
		<Sheet
			:open="company_picker"
			title="เลือกบริษัท"
			subtitle="แสดงเอกสารเฉพาะบริษัทที่เลือก"
			half
			@close="company_picker = false"
		>
			<div class="ss-options">
				<button
					type="button"
					class="ss-option ss-option--project"
					:class="{ 'is-active': !state.company }"
					@click="choose_company('')"
				>
					<span class="ss-avatar"><Icon name="layers" :size="18" /></span>
					<span class="ss-option-main">
						<span class="ss-option-label">ทุกบริษัท</span>
						<span class="ss-option-desc">เอกสารของทุกบริษัท</span>
					</span>
					<Icon v-if="!state.company" name="check" :size="18" />
				</button>
				<button
					v-for="c in companies"
					:key="c.name"
					type="button"
					class="ss-option ss-option--project"
					:class="{ 'is-active': c.name === state.company }"
					@click="choose_company(c.name)"
				>
					<span class="ss-avatar" :class="{ 'has-logo': c.company_logo }">
						<img v-if="c.company_logo" :src="c.company_logo" alt="" width="24" height="24" />
						<template v-else>{{ initials(c.name) }}</template>
					</span>
					<span class="ss-option-main">
						<span class="ss-option-label">{{ c.name }}</span>
						<span v-if="c.abbr" class="ss-option-desc">{{ c.abbr }}</span>
					</span>
					<Icon v-if="c.name === state.company" name="check" :size="18" />
				</button>
			</div>
		</Sheet>

		<SectionLauncher :open="launcher" @close="launcher = false" />
		<AppDrawer
			v-if="lab_on"
			:open="drawer"
			:groups="rail_groups"
			:user_items="user_groups.flatMap((g) => g.items)"
			:search="boot.guest ? null : () => (search_open = true)"
			:company="() => (company_picker = true)"
			@close="drawer = false"
		/>
		<MeSheet v-if="home_nav" :open="me_open" :items="user_groups.flatMap((g) => g.items)" @close="me_open = false" />
		<ConfirmDialog />

		<div class="ss-toasts" aria-live="polite">
			<TransitionGroup name="ss-toast">
				<div
					v-for="t in state.toasts"
					:key="t.id"
					class="ss-toast"
					:class="`is-${t.type}`"
				>
					<Icon
						:name="
							t.type === 'error' || t.type === 'warning' ? 'alert' : 'check'
						"
						:size="18"
					/>
					<span>{{ t.message }}</span>
				</div>
			</TransitionGroup>
		</div>

		<Transition name="ss-success">
			<div v-if="state.success" class="ss-success">
				<div class="ss-success-card">
					<svg class="ss-check" viewBox="0 0 52 52">
						<circle cx="26" cy="26" r="24" />
						<path d="M15 27l7 7 15-16" />
					</svg>
					<div class="ss-success-title">{{ state.success.title }}</div>
					<div v-if="state.success.subtitle" class="ss-success-sub">
						{{ state.success.subtitle }}
					</div>
					<div class="ss-confetti">
						<i v-for="n in 14" :key="n" :style="{ '--n': n }"></i>
					</div>
				</div>
			</div>
		</Transition>
	</div>
</template>

<script setup>
import { install_overlay_scroll } from "./overlay_scroll.js";
import { install_lab, lab_on } from "./mobile/lab.js";
import AppDrawer from "./mobile/AppDrawer.vue";
import MeSheet from "./mobile/MeSheet.vue";
import { LOGIN_URL, STAFF, STAFF_INSTALL } from "./staff.js";
import { has_module } from "./mobile/home.js";
import { computed, onBeforeUnmount, onMounted, provide, ref, shallowRef, watch } from "vue";
import Icon from "./components/Icon.vue";
import Sheet from "./components/Sheet.vue";
import DockMenu from "./components/DockMenu.vue";
import AppTooltip from "./components/AppTooltip.vue";
import GlobalSearch from "./components/GlobalSearch.vue";
import SettingsDialog from "./components/SettingsDialog.vue";
import InstallHelp from "./components/InstallHelp.vue";
import ShortcutHelp from "./components/ShortcutHelp.vue";
import { on_help_key, shortcut_help } from "./shortcuts.js";
import { install_mode, start_install } from "./install.js";
import { is_admin, module_settings_title, module_topics, personal_pages } from "./settings_pages.js";
import SectionLauncher from "./components/SectionLauncher.vue";
import ConfirmDialog from "./components/ConfirmDialog.vue";
import Desktop from "./components/Desktop.vue";
import { app, app_of, is_desktop, is_filter_section, is_tab } from "./app.js";
import { APP_LABELS, group_of, is_company_section, module_badge, module_groups, MODULE_META } from "./modules.js";
import {
	boot,
	call,
	go,
	init_app,
	initials,
	project_abbr,
	remember_project,
	remembered_project,
	scope_key,
	set_company,
	show_error,
	start_router,
	state,
	switch_section,
	tone,
} from "./api.js";

// โครงกลางของทุกแอป: Dock หมวดงาน + sidebar/แถบล่าง + หน้าเลือกโครงการ + toast
// หมวด/หน้า/component ของแต่ละแอปมาจาก app.js (configure ใน bundle ของแอป)
init_app();
const SECTIONS = app.sections;
const VIEWS = { ...app.views, desktop: Desktop };
const main = ref(null);

function focus_main() {
	main.value?.focus({ preventScroll: true });
	main.value?.scrollIntoView({ block: "start" });
}

const section = computed(() => SECTIONS[state.section]);
const view = computed(() => VIEWS[state.route.view] || VIEWS[section.value.home]);
const route_key = computed(() => {
	const { view, params } = state.route;
	const key = app.routes[view]?.query_params ? state.route_revision : JSON.stringify(params);
	return `${view}:${key}:${state.project?.name}`;
});
const desktop = computed(() => is_desktop(state.section));
// ออฟฟิศ / หน้าแรก: แสดงทั้งเปลือกแอปและหน้าโดยไม่ต้องเลือกโครงการ
// หน้าที่ระบุโครงการมาเอง (รับของจากใบสั่งซื้อ: receive-form/<doctype>/<name>/<project>) ก็ไม่ต้องเลือก
const route_project = computed(() => !!state.route.params?.project);
const has_shell = computed(
	() => !!(state.project || route_project.value || app.project_filter || app.no_project || desktop.value)
);
// หน้าแสดงหลัง AppShell อยู่ในหน้าเว็บแล้ว: TopBar ของหน้า Teleport ไป #ss-header ซึ่งต้องหาเจอใน document ตอน mount
// (Vue 3.3 ไม่มี Teleport defer และ render แรกสร้างลูกก่อนใส่ .ss-app ลงหน้าเว็บ)
const shell_mounted = ref(false);
const ready = computed(
	() =>
		shell_mounted.value &&
		(has_shell.value || state.route.view === SECTIONS[state.section]?.home)
);

// มือถือ: แถบล่างเฉพาะหน้าหลักของเมนู (หน้าแรกไม่มี)
// หมวดที่มีเมนูเดียว (เช่น แผนการตัด) ไม่มีแถบล่าง ชื่อหมวดอยู่บนแถบบนแล้ว
const show_nav = computed(
	() =>
		is_tab(state.route.view) &&
		has_shell.value &&
		(page_nav.value ? page_nav.value.length > 0 : home_nav.value || (!desktop.value && mobile_tabs.value.length > 1))
);

// tab.when(boot) = เมนูที่เห็นตามสิทธิ์ (ไม่มี when = ทุกคน)
// tab.sub = หน้าระดับเมนูแต่ไม่แสดงเป็นเมนู (tab ในหน้าของเมนู PARENT_TAB เช่น ยอดวัสดุ ในทรัพยากร)
const visible_tabs = (s) => s.tabs.filter((tab) => !tab.sub && (!tab.when || tab.when(boot)));

// เมนูทั้งหมดของหมวด (รวมเมนูย่อยในกลุ่ม) พร้อมตัวเลข
const all_tabs = computed(() => {
	return visible_tabs(section.value).map((tab) => {
		const summary = state.summaries[tab.summary || state.section];
		return {
			...tab,
			badge: tab.badge?.(summary) || 0,
			badge_tone: tab.alert?.(summary) ? "is-danger" : "",
		};
	});
});
// กลุ่มเมนู (section.groups + tab.group, ตกลง 2026-11-18 หมวดบุคคล): แถบบน/แถบล่างแสดง 1 ช่องต่อกลุ่ม
// เมนูในกลุ่ม = dropdown ของช่องนั้นบนแถบบน (SectionTabs) / bottom sheet บนมือถือ (group_sheet) ไม่มีแถวเมนูย่อย
const last_in_group = ref({});
const group_of_view = (view) => {
	const s = section.value;
	if (!s?.groups) return null;
	return s.tabs.find((t) => t.view === view)?.group || null;
};
const active_group = computed(() => group_of_view(active_view.value));
const tabs = computed(() => {
	const groups = section.value?.groups;
	if (!groups) return all_tabs.value;
	const out = [];
	for (const tab of all_tabs.value) {
		if (!tab.group) {
			out.push(tab);
			continue;
		}
		if (out.some((t) => t.group === tab.group)) continue;
		const members = all_tabs.value.filter((t) => t.group === tab.group);
		const meta = groups[tab.group] || {};
		// ช่องของกลุ่ม: กลุ่มที่เปิดอยู่ = view ปัจจุบัน (ไฮไลต์) / กลุ่มอื่น = หน้าล่าสุดที่เปิดในกลุ่ม หรือหน้าแรกของกลุ่ม
		const remembered = last_in_group.value[`${state.section}:${tab.group}`];
		const view =
			active_group.value === tab.group
				? active_view.value
				: members.find((t) => t.view === remembered)?.view || members[0].view;
		out.push({
			view,
			group: tab.group,
			menu: members.length > 1 || section.value.always_group_menu,
			label: meta.label || tab.label,
			icon: meta.icon || tab.icon,
			badge: members.reduce((sum, t) => sum + (Number(t.badge) || 0), 0),
			badge_tone: members.some((t) => t.badge_tone) ? "is-danger" : "",
		});
	}
	return out;
});
// เมนูในกลุ่ม (dropdown ของแถบบน / sheet ของแถบล่าง)
const group_members = (group) => all_tabs.value.filter((t) => t.group === group);
const group_label = (group) => section.value?.groups?.[group]?.label || "";
const group_sheet = ref(null);
// แบบใหม่: หน้าแรกของโมดูล = Dashboard (Home ของแอปอยู่ใน ☰) หมวดที่เปิดมาเป็นรายการคงชื่อเมนูเดิม
const nav_look = (tab) => (lab_on.value && !home_nav.value && state.section !== "self" && tab.view === section.value.home && (tab.icon === "home" || section.value.phone_home) ? { label: "Dashboard", icon: "chart", ...section.value.phone_home } : lab_on.value && tab.phone_label ? { ...tab, label: tab.phone_label } : tab);
function tap_nav(tab) {
	if (tab.run) tab.run();
	else if (tab.view === MORE) more_open.value = true;
	else if (tab.menu)
		group_sheet.value = { group: tab.group, label: group_label(tab.group), tabs: group_members(tab.group) };
	else open_tab(tab.view);
}
function close_nav_menu() {
	more_open.value = false;
	group_sheet.value = null;
}
function select_nav_item(tab) {
	close_nav_menu();
	tap_nav(tab);
}
// ตั้งค่าระบบของหมวด: เมนู ⋯ ในหัวรายการ (ListHead) ของหน้าเมนูหลักเท่านั้น เฉพาะผู้ดูแลระบบ (module_topics คืน [] = ไม่มีเมนู)
// key = หัวข้อที่เปิดก่อน: groups[กลุ่มที่เปิด].settings > section.settings > หัวข้อแรกของหมวด
const module_settings = computed(() => {
	const s = section.value;
	if (!s || !is_tab(state.route.view)) return null;
	const topics = module_topics(state.section);
	const wanted = s.groups?.[active_group.value]?.settings || s.settings;
	return (topics.find((p) => p.key === wanted) || topics[0])?.key || null;
});
// tab.phone_last = แบบใหม่ย้ายไปท้าย (อยู่ใน "อื่นๆ") ให้เมนูที่ใช้ทุกวันขึ้นแถบล่าง
const mobile_tabs = computed(() => {
	const list = tabs.value.filter((t) => !t.wide_only);
	return lab_on.value ? [...list.filter((t) => !t.phone_last), ...list.filter((t) => t.phone_last)] : list;
});
// แถบล่างมีได้ NAV_MAX ช่อง เกินแล้วช่องสุดท้ายเป็น "อื่นๆ" (เปิด sheet เลือกเมนูที่เหลือ)
const NAV_MAX = 5;
const MORE = "__more";
const more_open = ref(false);
const more_tabs = computed(() => (mobile_tabs.value.length > NAV_MAX ? mobile_tabs.value.slice(NAV_MAX - 1) : []));
const more_active = computed(() => more_tabs.value.some((t) => t.view === active_view.value));
// Home แบบใหม่มีเมนูล่างของตัวเอง (อนุมัติ = เฉพาะผู้มีสิทธิ์ ตัวเลข = summary ของหมวด approve)
const me_open = ref(false);
const home_nav = computed(() => lab_on.value && (desktop.value || ["todo", "approve"].includes(active_view.value)));
// หน้าที่มีเมนูล่างของตัวเอง (แอปงาน: มุมมอง) ใส่ [{ view, label, icon, badge?, badge_tone?, active, run }] เอง และล้างตอนออกจากหน้า [] = ซ่อนเมนูล่าง
const page_nav = shallowRef(null);
provide("page_nav", page_nav);
const nav_active = (tab) => tab.active ?? (tab.view === MORE ? more_active.value : tab.view === active_view.value);
const home_tabs = computed(() =>
	[
		{ view: "desktop", label: "Home", icon: "home" },
		has_module("approve") && {
			view: "approve",
			label: "อนุมัติ",
			icon: "clipboard-check",
			badge: state.summaries.approve?.total || 0,
			badge_tone: "is-danger",
		},
		has_module("todo") && {
			view: "todo",
			label: "งาน",
			icon: "list-checks",
			badge: SECTIONS.todo?.badge(state.summaries.todo) || 0,
			badge_tone: "is-danger",
		},
		{ view: "__me", label: "ฉัน", icon: "user", menu: true, run: () => (me_open.value = true) },
	].filter(Boolean)
);
const staff_tabs = computed(() => {
	const summary = state.summaries.self;
	return visible_tabs(SECTIONS.self).map((t) => ({ ...t, badge: t.badge?.(summary) || 0, badge_tone: t.alert?.(summary) ? "is-danger" : "" }));
});
const nav_tabs = computed(() => {
	if (page_nav.value) return page_nav.value;
	// แอพพนักงาน: หน้างานใช้เมนูล่างของพนักงาน (หน้าแรก / ปฏิทิน / คำขอ / ฉัน)
	if (home_nav.value) return STAFF ? staff_tabs.value : home_tabs.value;
	if (!more_tabs.value.length) return mobile_tabs.value;
	const badge = more_tabs.value.reduce((sum, t) => sum + (Number(t.badge) || 0), 0);
	const more = {
		view: MORE,
		label: "อื่นๆ",
		icon: "more",
		badge,
		badge_tone: more_tabs.value.some((t) => t.badge_tone) ? "is-danger" : "",
	};
	return [...mobile_tabs.value.slice(0, NAV_MAX - 1), more];
});

// Sidebar: ทุกหมวดที่ผู้ใช้มีสิทธิ์ แบ่งตามกลุ่ม (GROUPS ใน modules.js)
// + หมวดที่เปิดอยู่ถ้าไม่อยู่ในรายการ (เช่น ขอซื้อของหน้างานที่ซ่อนเพราะมีจัดซื้อของออฟฟิศ) ต่อท้ายกลุ่มของมัน
const rail_groups = computed(() => {
	const groups = module_groups();
	const owner = app_of(state.section);
	const meta = MODULE_META[owner]?.[state.section];
	if (!meta || groups.some((g) => g.modules.some((m) => m.local && m.section === state.section))) return groups;
	const current = { ...meta, app: owner, section: state.section, key: `${owner}:${state.section}`, group: group_of(state.section), local: true };
	const group = groups.find((g) => g.key === current.group);
	if (group) return groups.map((g) => (g === group ? { ...g, modules: [...g.modules, current] } : g));
	return [...groups, { key: current.group, label: APP_LABELS[current.group] || current.group, modules: [current] }];
});
const is_open = (m) => m.local && m.section === state.section;
// หน้าเอกสารจัดซื้อ/ขาย (ดู/ฟอร์ม) ไฮไลต์เมนูของชนิดเอกสาร (params.kind)
const active_view = computed(
	() =>
		app.parent_tab[state.route.view] ||
		(app.kind_pages.includes(state.route.view) && state.route.params.kind) ||
		state.route.view
);
watch(
	() => [active_view.value, active_group.value],
	([view, group]) => {
		if (group) last_in_group.value[`${state.section}:${group}`] = view;
	}
);
function open_tab(name) {
	if (name === state.route.view) {
		window.scrollTo({ top: 0, behavior: "smooth" });
		return;
	}
	// สลับเมนูหลักแทนที่ประวัติ, จากหน้าย่อย (จอใหญ่) เพิ่มประวัติให้ย้อนกลับได้
	go(name, {}, { replace: is_tab(state.route.view) });
}

// ---------------------------------------------------------------- โครงการ

const picker = ref(false);
const projects = ref(null);
const project_txt = ref("");

const filtered_projects = computed(() => {
	const q = project_txt.value.trim().toLowerCase();
	// ออฟฟิศ: เฉพาะโครงการของบริษัทที่เลือก
	const list = (projects.value || []).filter(
		(p) => !is_company_section(state.section) || !state.company || p.company === state.company
	);
	return q
		? list.filter((p) =>
				`${p.name} ${p.project_name} ${p.company} ${p.custom_abbr || ""}`
					.toLowerCase()
					.includes(q)
		  )
		: list;
});

async function load_projects() {
	try {
		projects.value = await call("get_projects");
	} catch (error) {
		projects.value = [];
		show_error(error);
	}
}

function choose_project(project) {
	const changed = project?.name !== state.project?.name;
	state.project = project;
	if (changed) {
		state.summaries = {};
		state.summary_failed = {};
	}
	remember_project(project);
	picker.value = false;
	load_summaries();
}

function close_picker() {
	picker.value = false;
	// หน้างานยังไม่เลือกโครงการ: กลับหน้าแรก
	if (!state.project && !app.project_filter && !desktop.value)
		go("desktop", {}, { replace: true });
}
// เปิดหมวดของหน้างานโดยยังไม่เลือกโครงการ: ถามโครงการ
watch(
	() => [state.section, route_project.value],
	([section, own]) => {
		if (projects.value && !own && !app.project_filter && !app.no_project && !state.project && !is_desktop(section))
			picker.value = true;
	}
);

// ---------------------------------------------------------------- บริษัท (ออฟฟิศ)

const companies = boot.companies || [];
const company_label = computed(() => state.company || "ทุกบริษัท");
const company_picker = ref(false);
provide("open_company_picker", () => (company_picker.value = true));
function choose_company(company) {
	company_picker.value = false;
	const changed = company !== state.company;
	set_company(company);
	if (!changed) return;
	// โครงการที่กรองอยู่เป็นของบริษัทอื่น: เลิกกรอง
	if (state.project && company && state.project.company !== company) {
		state.project = null;
		remember_project(null);
	}
	state.summaries = {};
	state.summary_failed = {};
	load_summaries();
}

// summary ของแต่ละหมวด (ตัวเลขบนเมนูและบนปุ่มสลับหมวด) ตาม app.summary_api
const SUMMARY_API = app.summary_api;

async function load_summary(key = state.section) {
	// หน้างานต้องมีโครงการ / ออฟฟิศ: โครงการเป็นตัวกรอง (ไม่มี = ทุกโครงการ) / Self Service: ไม่ใช้โครงการ
	if ((!state.project && !is_filter_section(key) && !app.no_project) || !SUMMARY_API[key]) return;
	const stamp = scope_key();
	try {
		// summary_api คืน null = ผู้ใช้นี้ไม่ต้องโหลด (เช่น ไม่มีสิทธิ์ภาพรวมแผนงาน)
		const request = SUMMARY_API[key]();
		if (!request) return;
		const [method, args] = request;
		const summary = await call(method, { project: state.project?.name, ...args });
		// เปลี่ยนโครงการ/บริษัทระหว่างโหลด: ทิ้งผลของขอบเขตเดิม
		if (scope_key() !== stamp) return;
		state.summaries[key] = summary;
		delete state.summary_failed[key];
	} catch (error) {
		show_error(error);
		if (scope_key() === stamp) state.summary_failed[key] = true;
	}
}

// หมวดที่เปิดอยู่ก่อน แล้วหมวดอื่น (ตัวเลขบนปุ่มสลับหมวด)
function load_summaries() {
	load_summary(state.section).then(() =>
		boot.sections
			.filter((key) => key !== state.section && !SECTIONS[key].lazy)
			.forEach((key) => load_summary(key))
	);
}
provide("reload_summary", (key) => {
	const target = typeof key === "string" ? key : state.section;
	const related = SECTIONS[target] ? visible_tabs(SECTIONS[target]).map((tab) => tab.summary).filter(Boolean) : [];
	return Promise.all([...new Set([target, ...related])].map(load_summary));
});
provide("open_project_picker", () => (picker.value = true));
provide("choose_project", (project) => choose_project(project));

// ---------------------------------------------------------------- หมวดงาน

const launcher = ref(false);

// เก็บสถานะแถบข้างข้ามแอป ทั้งจอสัมผัสและจอเมาส์
const SIDE_KEY = "consbiz.conserp.sidebar";
function saved_side() {
	try {
		const value = localStorage.getItem(SIDE_KEY);
		if (value === "expanded" || value === "collapsed") return value;
	} catch {
		// Keep the default when storage is unavailable.
	}
	return app.side_default;
}
const side = ref(saved_side());
document.documentElement.dataset.side = side.value;
const pin_label = computed(() => side.value === "expanded" ? "พับแถบเมนู" : "กางแถบเมนู");
function toggle_side() {
	side.value = side.value === "expanded" ? "collapsed" : "expanded";
	document.documentElement.dataset.side = side.value;
	try {
		localStorage.setItem(SIDE_KEY, side.value);
	} catch {
		// The sidebar still works for this session.
	}
}


function module_label(module) {
	const count = module_badge(module, state);
	return count ? `${module.title} (งานรอ ${count} รายการ)` : module.title;
}

const user_menu = ref(false);
const header_user_anchor = ref(null);
function toggle_header_user_menu(anchor) {
	header_user_anchor.value = anchor;
	user_menu.value = !user_menu.value;
}

// หน้าต่างเดียว 2 ชุดหัวข้อ: บัญชีของฉัน (avatar) / ตั้งค่าระบบของหมวด (⋯ ในหัวรายการ)
const settings = ref({ open: false, pages: [], title: "ตั้งค่า", initial: null });
const PERSONAL = personal_pages();
function open_settings(initial = null) {
	settings.value = { open: true, pages: PERSONAL, title: "บัญชีของฉัน", initial };
}
function open_module_settings(key = module_settings.value) {
	const pages = module_topics(state.section);
	if (!pages.length) return;
	settings.value = { open: true, pages, title: module_settings_title(state.section), initial: key };
}
// ติดตั้งแอป (shared/install.js): แสดงเมื่อเบราว์เซอร์นี้ติดตั้งได้และยังไม่ได้ติดตั้ง
const user_groups = computed(() => [
	{
		items: [
			{
				key: "profile",
				label: boot.full_name,
				sub: boot.user,
				avatar: {
					image: boot.user_image,
					text: initials(boot.full_name || boot.user || ""),
					tone: tone(boot.user || ""),
				},
				onclick: () => open_settings("profile"),
			},
		],
	},
	...(PERSONAL.length
		? [{ items: [{ key: "settings", label: "บัญชีของฉัน", icon: "user", onclick: () => open_settings() }] }]
		: []),
	...(boot.desk && !STAFF
		? [{ items: [{ key: "desk", label: "ระบบเต็ม", icon: "monitor", href: "/app" }] }]
		: []),
	// คีย์ลัดมีประโยชน์เฉพาะจอที่ใช้คีย์บอร์ด/เมาส์
	...(app.shortcuts && matchMedia("(hover: hover) and (pointer: fine)").matches
		? [{ items: [{ key: "keys", label: "คีย์ลัด", icon: "info", onclick: () => (shortcut_help.open = true) }] }]
		: []),
	...(install_mode.value
		? [{ items: [{ key: "install", label: "ติดตั้งแอป", icon: "download", onclick: start_install }] }]
		: []),
	// แอพพนักงานเป็นอีกแอพ (ไอคอนแยก) ติดตั้งจากหน้าของตัวเอง ไม่ใช่จาก ConsERP
	...(!STAFF && (app.key === "self" || (boot.modules || []).some((m) => m.section === "self"))
		? [{ items: [{ key: "staff-app", label: "ติดตั้งแอพพนักงาน", icon: "download", href: STAFF_INSTALL }] }]
		: []),
	{ items: [{ key: "logout", label: "ออกจากระบบ", icon: "log-out", onclick: logout }] },
]);
async function logout() {
	try {
		await call("frappe.handler.logout", {}, { post: true });
	} catch {
		// ออกไม่สำเร็จก็ไปหน้าเข้าสู่ระบบ (session อาจหมดแล้ว)
	}
	window.location.href = LOGIN_URL;
}
provide("open_launcher", () => (launcher.value = true));
// ค้นหาทั้งระบบ: ปุ่มบนแถบบน + Ctrl/⌘ + K ผู้เปิดจากลิงก์ไม่ login ไม่มี
const search_open = ref(false);
function on_search_key(event) {
	if (!(event.ctrlKey || event.metaKey) || event.altKey || event.shiftKey) return;
	if (event.key.toLowerCase() !== "k") return;
	event.preventDefault();
	search_open.value = true;
}
if (!boot.guest) {
	provide("open_global_search", () => (search_open.value = true));
	window.addEventListener("keydown", on_search_key);
	onBeforeUnmount(() => window.removeEventListener("keydown", on_search_key));
}
// "?" = แผ่นคีย์ลัด (เฉพาะแอปที่เปิด app.shortcuts)
window.addEventListener("keydown", on_help_key);
onBeforeUnmount(() => window.removeEventListener("keydown", on_help_key));

// scrollbar แบบลอยทับเนื้อหา ซ่อนเอง ไม่กินพื้นที่
onBeforeUnmount(install_overlay_scroll());
// หน้าตามือถือแบบใหม่ (ทดลอง): เมนู ☰ แทนปุ่มเปลี่ยนหมวด/บริษัท/ผู้ใช้บนแถบบน
onBeforeUnmount(install_lab());
const drawer = ref(false);
provide("open_drawer", () => (drawer.value = true));
provide("user_items", computed(() => user_groups.value.flatMap((g) => g.items)));
provide("user_menu", { open: user_menu, toggle: toggle_header_user_menu });
// เมนูของหมวดบนแถบบน (SectionTabs.vue ใน TopBar จอ ≥768)
provide("section_nav", { tabs, active_view, open_tab, group_members, group_label });
provide("module_settings", {
	key: module_settings,
	title: computed(() => module_settings_title(state.section)),
	open: open_module_settings,
});

onMounted(async () => {
	shell_mounted.value = true;
	// ?project=<รหัส> เลือกโครงการให้เลย (ลิงก์จากฟอร์ม Project / CM, กดการแจ้งเตือน)
	const wanted = new URLSearchParams(location.search).get("project");
	const remembered = remembered_project();
	start_router();
	// Self Service: ไม่มีโครงการ (ผู้ใช้อาจไม่มีสิทธิ์อ่าน Project)
	if (app.no_project) {
		load_summaries();
		return;
	}
	// มี ?project: ยังไม่แสดงหน้าจนรู้โครงการ ไม่งั้นหน้าเอกสารโหลดด้วยโครงการเดิมแล้ว error
	state.project = wanted ? null : remembered;
	await load_projects();
	const linked = wanted && projects.value.find((p) => p.name === wanted);
	if (linked) {
		choose_project(linked);
		return;
	}
	state.project = remembered;
	// ค่าที่จำในเครื่องอาจเก่า (เช่น เพิ่งตั้งตัวย่อโครงการ): ใช้ข้อมูลล่าสุด
	if (state.project) {
		state.project = projects.value.find((p) => p.name === state.project.name) || null;
		remember_project(state.project);
	}
	// ออฟฟิศ: โครงการเป็นแค่ตัวกรอง ไม่ต้องเลือกก่อน (ตัวกรองต้องเป็นของบริษัทที่เลือก)
	if (app.project_filter) {
		if (
			is_company_section(state.section) &&
			state.project &&
			state.company &&
			state.project.company !== state.company
		)
			state.project = null;
		load_summaries();
	} else if (!state.project && projects.value.length === 1) {
		choose_project(projects.value[0]);
	} else if (!state.project) {
		picker.value = !desktop.value && !route_project.value;
		// หน้าแรก: หมวดออฟฟิศโหลดตัวเลขได้โดยไม่ต้องมีโครงการ (หมวดหน้างานข้ามเอง ใน load_summary)
		load_summaries();
	} else {
		load_summaries();
	}
});
</script>

<style>
/* CSS ของทุกแอปอยู่ใน style.css (ต้องผ่าน <style> ของ .vue: Frappe ฝัง CSS เข้า bundle เฉพาะแบบนี้) */
@import "./style.css";
</style>
