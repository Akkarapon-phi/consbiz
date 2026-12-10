<!-- หน้าแรกของ ConsERP (/<base>/desktop, start_url ของ PWA): เลือกหมวดงานของทุกแอปที่มีสิทธิ์
     ไม่ต้องเลือกโครงการ (หมวดของหน้างานถามโครงการเมื่อเปิดหมวด)
     หัว = วันที่ + คำทักทาย (ข้อความบนพื้นหน้า ไม่มีแถบสี), เนื้อหา = หมวดงาน (ซ้าย) + งานรอคุณ (ขวา จอ ≥1180, มือถืออยู่บนสุด)
     งานรอคุณ = ตัวเลขชุดเดียวกับเมนูของหมวด (tab.badge) แยกเป็นเมนู แตะ = เปิดเมนูนั้น -->
<template>
	<div class="ss-desktop">
		<TopBar title="หน้าแรก" no_project />
		<div class="ss-content">
			<header class="ss-home-head">
				<p class="ss-home-date">{{ today }}</p>
				<h1 class="ss-home-hello">{{ greeting }} {{ boot.full_name }}</h1>
			</header>
			<InstallCard />
			<div class="ss-home-body">
				<aside class="ss-home-todo" aria-labelledby="ss-home-todo-title">
					<h2 id="ss-home-todo-title" class="ss-home-todo-title">
						งานรอคุณ
						<span v-if="!loading && total" class="ss-home-todo-total">{{ total }}</span>
					</h2>
					<div v-if="loading" class="ss-home-todo-list" aria-busy="true">
						<div v-for="i in 3" :key="i" class="ss-home-todo-row">
							<span class="ss-sk ss-home-todo-icon"></span>
							<span class="ss-sk ss-sk-line" style="width: 55%"></span>
						</div>
					</div>
					<p v-else-if="!todo.length" class="ss-home-todo-empty">
						<Icon name="check" :size="18" :stroke="2.2" />
						ไม่มีงานค้าง
					</p>
					<ul v-else class="ss-home-todo-list">
						<li v-for="m in todo" :key="m.key" class="ss-home-todo-row">
							<span class="ss-home-todo-icon"><Icon :name="m.icon" :size="18" :stroke="2" /></span>
							<div class="ss-home-todo-main">
								<button type="button" class="ss-home-todo-name" @click="open(m)">{{ m.label }}</button>
								<div v-if="m.items.length" class="ss-home-todo-items">
									<button
										v-for="t in m.items"
										:key="t.view"
										type="button"
										class="ss-home-todo-item"
										:class="{ 'is-danger': t.alert }"
										@click="open(m, t.view)"
									>
										{{ t.label }} <b>{{ t.count }}</b>
									</button>
								</div>
							</div>
							<span class="ss-home-todo-count">{{ m.count > 99 ? "99+" : m.count }}</span>
						</li>
					</ul>
				</aside>
				<ModuleGrid class="ss-home-apps" @choose="switch_section" />
			</div>
		</div>
	</div>
</template>

<script setup>
import { computed } from "vue";
import Icon from "./Icon.vue";
import InstallCard from "./InstallCard.vue";
import ModuleGrid from "./ModuleGrid.vue";
import TopBar from "./TopBar.vue";
import { app, is_filter_section } from "../app.js";
import { boot, go, state, switch_section } from "../api.js";
import { module_badge, module_list } from "../modules.js";

const now = new Date();
const h = now.getHours();
const greeting = h < 11 ? "อรุณสวัสดิ์" : h < 16 ? "สวัสดีตอนบ่าย" : "สวัสดีตอนเย็น";
const today = now.toLocaleDateString("th-TH", { weekday: "long", day: "numeric", month: "long", year: "numeric" });

// เมนูของหมวดที่มีตัวเลข (ตามสิทธิ์ เหมือนแถบเมนูของหมวด)
function items_of(m) {
	const section = m.local && app.sections[m.section];
	if (!section) return [];
	return section.tabs
		.filter((tab) => !tab.sub && tab.badge && (!tab.when || tab.when(boot)))
		.map((tab) => {
			const summary = state.summaries[tab.summary || m.section];
			return { view: tab.view, label: tab.label, count: tab.badge(summary) || 0, alert: !!tab.alert?.(summary) };
		})
		.filter((t) => t.count);
}
const todo = computed(() =>
	module_list()
		.map((m) => ({ ...m, count: module_badge(m, state) }))
		.filter((m) => m.count)
		.map((m) => ({ ...m, items: items_of(m) }))
);
const total = computed(() => todo.value.reduce((sum, m) => sum + m.count, 0));

// ยังไม่มีตัวเลขของหมวดใดเลย (หมวดที่โหลดได้ตอนนี้ = ออฟฟิศ หรือหน้างานเมื่อมีโครงการ)
const loading = computed(() => {
	const loadable = module_list().filter(
		(m) => m.local && app.summary_api?.[m.section] && (state.project || is_filter_section(m.section))
	);
	return loadable.length > 0 && loadable.every((m) => !state.summaries[m.section]);
});

function open(m, view) {
	if (!m.local) {
		window.location.href = m.url;
		return;
	}
	if (view) go(view, {}, { section: m.section });
	else switch_section(m.section);
}
</script>
