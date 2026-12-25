<template>
	<!-- แถบบนอยู่ในโครงแอป (#ss-header ของ AppShell: แถวบนเต็มความกว้าง Dock/เนื้อหาอยู่ใต้) ไม่ใช่ในหน้า
	     ตอนเปลี่ยนหน้ามี 2 ชุดชั่วครู่ CSS แสดงเฉพาะชุดล่าสุด (.ss-head:last-child) -->
	<Teleport to="#ss-header"><div class="ss-head">
	<header
		class="ss-topbar"
		:class="{ 'has-tabs': show_tabs, 'has-breadcrumb': breadcrumb }"
	>
		<component
			:is="show_launcher ? 'button' : 'div'"
			v-if="section && !lab_on"
			:type="show_launcher ? 'button' : undefined"
			class="ss-topbar-module"
			:class="{ 'has-back': back_to }"
			:aria-label="show_launcher ? 'เปลี่ยนหมวดงาน' : undefined"
			@click="show_launcher && open_launcher()"
		>
			<span class="ss-topbar-module-icon"><img :src="APP_ICON" alt="" width="28" height="28" /></span>
			<span v-if="show_tabs" class="ss-topbar-module-name">{{ section.label }}</span>
		</component>
		<button
			v-if="lab_on && !back_to && !STAFF"
			type="button"
			class="ss-icon-btn"
			aria-label="เมนู"
			aria-haspopup="dialog"
			@click="open_drawer()"
		>
			<Icon name="menu" :size="24" />
		</button>
		<button
			v-if="back_to"
			type="button"
			class="ss-icon-btn"
			aria-label="ย้อนกลับ"
			@click="go_back"
		>
			<Icon name="chevron-left" :size="20" :stroke="2.4" />
		</button>
		<div class="ss-topbar-title">
			<slot name="title">
			<!-- มือถือแบบใหม่ หน้าเมนูหลักที่ขึ้นกับโครงการ: ชื่อหน้า + โครงการ แตะเพื่อเปลี่ยน (แทนแถบโครงการเต็มแถว) -->
			<button v-if="phone_project" type="button" class="m-home-title" :aria-label="`${title} โครงการ ${project_label} แตะเพื่อเปลี่ยน`" @click="open_picker()"><b>{{ title }}</b><small><span>{{ project_label }}</span><Icon name="chevron-down" :size="13" /></small></button>
			<template v-else>
			<small v-if="lab_on && !back_to" class="ss-topbar-section">{{ section.label }}</small>
			<div class="ss-topbar-main" :title="title">
				<span v-if="breadcrumb" class="ss-topbar-crumb">{{ breadcrumb }}<span aria-hidden="true">›</span></span>{{ title }}
			</div>
			<div v-if="subtitle && !(lab_on && !back_to)" class="ss-topbar-sub" :class="{ 'is-project': sub_is_project }">
				{{ subtitle }}
			</div>
			</template>
			</slot>
			<!-- ป้ายสถานะของเอกสาร (หน้าดู/ฟอร์ม) ต่อจากเลขที่ -->
			<slot name="status" />
		</div>
		<!-- จอ ≥768 หน้าเมนูหลัก: แท็บเมนูของหมวดแทนชื่อหน้า (ชื่อหน้า = แท็บที่เลือก) -->
		<SectionTabs v-if="show_tabs" />
		<button
			v-if="show_company"
			type="button"
			class="ss-topbar-project ss-topbar-company"
			aria-haspopup="dialog"
			:class="{ 'is-active': state.company }"
			:title="`บริษัท: ${company_label}`"
			@click="open_company()"
		>
			<span class="ss-avatar" :class="{ 'has-logo': company?.company_logo }">
				<img v-if="company?.company_logo" :src="company.company_logo" alt="" width="24" height="24" />
				<Icon v-else-if="!state.company" name="layers" :size="15" />
				<template v-else>{{ initials(state.company) }}</template>
			</span>
			<span class="ss-topbar-project-text">{{ company_label }}</span>
			<Icon name="chevron-down" :size="14" />
		</button>
		<button
			v-if="show_project"
			type="button"
			class="ss-topbar-project"
			aria-haspopup="dialog"
			:class="{ 'is-active': state.project }"
			:title="state.project ? `โครงการ: ${project_name}` : 'กรองโครงการ'"
			@click="open_picker()"
		>
			<span class="ss-avatar" :class="`tone-${tone(state.project?.name || 'all')}`">{{
				project_initials
			}}</span>
			<span class="ss-topbar-project-text">{{ project_label }}</span>
			<Icon name="chevron-down" :size="14" />
		</button>
		<slot name="search" />
		<!-- ค้นหาทั้งระบบ (GlobalSearch ใน AppShell, Ctrl/⌘ + K) คนละอย่างกับ slot search ของหน้ารายการ -->
		<button
			v-if="open_global_search && !lab_on"
			type="button"
			class="ss-global-search-btn"
			:title="`ค้นหาทั้งระบบ (${search_key})`"
			aria-label="ค้นหาทั้งระบบ"
			@click="open_global_search()"
		>
			<Icon name="search" :size="17" />
			<kbd>{{ search_key }}</kbd>
		</button>
		<!-- ผู้ที่เปิดจากลิงก์โดยไม่ login (boot.guest, แอปผู้รับเหมา) ไม่มีการแจ้งเตือน -->
		<NotificationBell v-if="!boot.guest" />
		<slot name="actions" />
		<button
			v-if="show_header_user && !lab_on"
			ref="header_user_button"
			type="button"
			class="ss-header-user"
			:title="boot.full_name"
			aria-label="เปิดเมนูผู้ใช้"
			aria-haspopup="menu"
			:aria-expanded="user_menu.open.value"
			@click="user_menu.toggle(header_user_button)"
		>
			<span class="ss-avatar ss-user-avatar" :class="`tone-${tone(boot.user || '')}`">
				<img v-if="boot.user_image" :src="boot.user_image" alt="" width="24" height="24" />
				<template v-else>{{ user_initials }}</template>
			</span>
		</button>
	</header>
	<!-- มือถือ: ปุ่มบริษัท (กลุ่มออฟฟิศ) / ปุ่มโครงการ เต็มแถวใต้แถบบน -->
	<button v-if="show_company && !lab_on" type="button" class="ss-project-bar ss-company-bar" @click="open_company()">
		<span class="ss-avatar" :class="{ 'has-logo': company?.company_logo }">
			<img v-if="company?.company_logo" :src="company.company_logo" alt="" width="24" height="24" />
			<Icon v-else-if="!state.company" name="layers" :size="17" />
			<template v-else>{{ initials(state.company) }}</template>
		</span>
		<span class="ss-project-bar-text">
			<small>บริษัท</small>
			<b>{{ company_label }}</b>
		</span>
		<Icon name="chevron-down" :size="16" />
	</button>
	<!-- มือถือ: ปุ่มโครงการเต็มแถวใต้แถบบน แสดงชื่อเต็ม (จอ ≥768 ใช้ปุ่มในแถบบน) -->
	<button v-if="show_project && !phone_project" type="button" class="ss-project-bar" @click="open_picker()">
		<span class="ss-avatar" :class="`tone-${tone(state.project?.name || 'all')}`">{{
			project_initials
		}}</span>
		<span class="ss-project-bar-text">
			<small>โครงการ</small>
			<b>{{ project_label }}</b>
		</span>
		<Icon name="chevron-down" :size="16" />
	</button>
</div></Teleport>
</template>

<script setup>
import { computed, inject, ref } from "vue";
import Icon from "./Icon.vue";
import SectionTabs from "./SectionTabs.vue";
import NotificationBell from "./NotificationBell.vue";
import { app } from "../app.js";
import { back, boot, initials, project_abbr, state, tone } from "../api.js";
import { is_company_section, module_list } from "../modules.js";
import { lab_on } from "../mobile/lab.js";
import { APP_ICON, STAFF } from "../staff.js";

const props = defineProps({
	title: String,
	breadcrumb: String,
	subtitle: String,
	back_to: [String, Boolean],
	back_params: { type: Object, default: () => ({}) },
	hero: Boolean,
	// ซ่อนปุ่มโครงการ (หน้าที่ไม่ขึ้นกับโครงการ)
	no_project: Boolean,
});

const open_picker = inject("open_project_picker", null);
const open_company = inject("open_company_picker", null);
const open_launcher = inject("open_launcher", null);
const open_drawer = inject("open_drawer", null);
const user_menu = inject("user_menu", null);
const open_global_search = inject("open_global_search", null);
// ป้ายคีย์ลัดเป็น ⌘K ทุกเครื่อง (ตกลง 2026-11-16) Windows/Linux ไม่มีปุ่ม ⌘ กด Ctrl+K ได้เหมือนกัน (AppShell)
const search_key = "⌘K";
const header_user_button = ref(null);
const section = computed(() => app.sections[state.section]);
const show_header_user = computed(() => !boot.guest && user_menu);
const user_initials = computed(() => initials(boot.full_name || boot.user || ""));
const project_name = computed(() => state.project?.project_name || state.project?.name || "");
const project_initials = computed(() =>
	state.project ? project_abbr(state.project) : app.project_filter ? "ทั้ง" : "?"
);
const project_label = computed(() =>
	state.project ? project_name.value : app.project_filter ? "ทุกโครงการ" : "เลือกโครงการ"
);
const company_section = computed(() => is_company_section(state.section));
const show_project = computed(
	() =>
		!props.no_project &&
		!app.no_project &&
		!props.back_to &&
		open_picker &&
		!company_section.value &&
		// อ่าน Project ไม่ได้ = ไม่มีโครงการให้เลือก (site_app.add_apps → boot.can.project)
		boot.can?.project !== false
);
const phone_project = computed(() => lab_on.value && show_project.value);
// กลุ่มออฟฟิศ: ปุ่มบริษัท (มีบริษัทเดียว = ไม่ต้องเลือก) หน้าเมนูหลักเท่านั้น
const show_company = computed(
	() =>
		company_section.value &&
		!props.back_to &&
		open_company &&
		(boot.companies || []).length > 1
);
const company = computed(() => (boot.companies || []).find((c) => c.name === state.company));
const company_label = computed(() => state.company || "ทุกบริษัท");
// ปุ่มเปลี่ยนหมวด (ซ่อนที่จอ ≥768 เพราะมี Dock): หน้าเมนูหลัก มีหมวดอื่นหรือระบบเต็มให้ไป
const show_launcher = computed(
	() =>
		!props.back_to &&
		open_launcher &&
		state.section !== "desktop" &&
		(module_list().length > 1 || boot.desk)
);
// แท็บเมนูของหมวด: เฉพาะหน้าเมนูหลัก (หน้าดู/ฟอร์มไม่ให้กดออกกลางคัน) และหมวดมีเมนูมากกว่า 1 (เงื่อนไขเดียวกับ SectionTabs)
// ไม่มีแท็บ (เช่น หน้าแรก) = แสดงชื่อหน้าแทน ชื่อหน้าดันปุ่มขวาไปชิดขวา
const section_nav = inject("section_nav", null);
const show_tabs = computed(() => !props.back_to && (section_nav?.tabs.value.length || 0) > 1);
// คำอธิบาย = ชื่อโครงการ: จอ ≥768 ซ่อน (ปุ่มโครงการบอกแล้ว)
const sub_is_project = computed(() => show_project.value && props.subtitle === project_name.value);

function go_back() {
	back(typeof props.back_to === "string" ? props.back_to : "home", props.back_params);
}

</script>

<style scoped>
.ss-topbar-crumb {
	color: var(--ss-muted);
	font-weight: 600;
}
.ss-topbar-crumb > span { margin-inline: 4px; }
@media (max-width: 767px) {
	.ss-topbar.has-breadcrumb { gap: 4px; }
	.ss-topbar-crumb { display: none; }
}
</style>
