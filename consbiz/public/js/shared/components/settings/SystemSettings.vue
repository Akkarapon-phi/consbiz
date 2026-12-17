<!-- ตั้งค่าระบบ (/conserp/settings, ปุ่มท้ายสุดของแถบข้าง, ตกลง 2026-12-16) เฉพาะผู้ดูแลระบบ
     หน้าแรก = รายชื่อหมวดจัดกลุ่มแบบแถบข้าง / เลือกหมวดแล้วเป็นหน้าของหมวดนั้นหน้าเดียว (/conserp/settings/<หมวด>/<หัวข้อ>)
     หัวข้อและเนื้อหาชุดเดียวกับเมนู ⋯ ของหมวด (settings_pages.js module_topics) -->
<template>
	<div class="ss-sysset">
		<template v-if="module">
			<TopBar :title="module_settings_title(module.section)" back_to="settings" no_project />
			<div class="ss-content">
				<div class="ss-sysset-panel">
					<div class="ss-settings" :class="{ 'is-single': module.topics.length < 2 }">
						<nav v-if="module.topics.length > 1" class="ss-settings-menu" aria-label="หัวข้อการตั้งค่า">
							<button
								v-for="t in module.topics"
								:key="t.key"
								type="button"
								class="ss-settings-link"
								:class="{ 'is-active': t.key === topic.key }"
								:aria-current="t.key === topic.key ? 'true' : undefined"
								@click="select(t)"
							>
								<Icon :name="t.icon" :size="16" />
								<span>{{ t.label }}</span>
							</button>
						</nav>
						<div class="ss-settings-body">
							<component :is="topic.component" :key="topic.key" v-bind="topic.props || {}" />
						</div>
					</div>
				</div>
			</div>
		</template>
		<template v-else>
			<TopBar title="ตั้งค่าระบบ" no_project />
			<div class="ss-content ss-sysset-groups">
				<section v-for="g in groups" :key="g.key" :aria-label="g.label">
					<h2 class="ss-sysset-title">{{ g.label }}</h2>
					<div class="ss-sysset-list">
						<button
							v-for="m in g.modules"
							:key="m.section"
							type="button"
							class="ss-sysset-row"
							@click="go('settings', { module: m.section })"
						>
							<Icon :name="m.icon" :size="20" />
							<span class="ss-sysset-text">
								<b>{{ m.label }}</b>
								<span>{{ m.topics.map((t) => t.label).join(" · ") }}</span>
							</span>
							<Icon name="chevron-right" :size="16" />
						</button>
					</div>
				</section>
			</div>
		</template>
	</div>
</template>

<script setup>
import { computed, provide, ref } from "vue";
import Icon from "../Icon.vue";
import TopBar from "../TopBar.vue";
import { go, replace_params, state } from "../../api.js";
import { module_settings_title, settings_groups } from "../../settings_pages.js";

// หน้านี้คือหน้าตั้งค่าอยู่แล้ว: หัวรายการข้างในไม่มีเมนูตั้งค่าซ้อน
provide("module_settings", null);

const { params } = state.route;
const groups = settings_groups();
// หมวดใน URL ที่ไม่รู้จัก = หน้ารายชื่อหมวด
const module = groups.flatMap((g) => g.modules).find((m) => m.section === params.module) || null;
const active = ref(params.topic);
const topic = computed(() => module?.topics.find((t) => t.key === active.value) || module?.topics[0]);

function select(t) {
	active.value = t.key;
	replace_params("settings", { module: module.section, topic: t.key });
}
</script>

<style scoped>
/* แต่ละหัวข้อเลื่อนในกรอบของตัวเอง (แบบเดียวกับในหน้าต่างตั้งค่า) กรอบจึงสูงเท่าพื้นที่ที่เหลือของจอ */
.ss-sysset-panel {
	display: flex;
	height: calc(100dvh - var(--ss-head-h) - var(--ss-bottom) - 52px);
	min-height: 360px;
	overflow: hidden;
	border: 1px solid var(--ss-border);
	border-radius: var(--ss-radius);
	background: var(--ss-surface);
	box-shadow: var(--ss-shadow-sm);
}
.ss-sysset-panel > .ss-settings { border-top: 0; }
.ss-sysset-groups {
	display: grid;
	grid-template-columns: repeat(auto-fit, minmax(min(100%, 320px), 1fr));
	align-items: start;
	gap: 24px 16px;
}
.ss-sysset-title {
	margin: 0 0 8px;
	color: var(--ss-text-2);
	font-size: var(--ss-fs);
	font-weight: 600;
}
.ss-sysset-list {
	overflow: hidden;
	border: 1px solid var(--ss-border);
	border-radius: var(--ss-radius);
	background: var(--ss-surface);
	box-shadow: var(--ss-shadow-sm);
}
.ss-sysset-row {
	display: flex;
	align-items: center;
	gap: 12px;
	width: 100%;
	min-height: 56px;
	padding: 8px 16px;
	color: var(--ss-text-2);
	text-align: left;
}
.ss-sysset-row + .ss-sysset-row { border-top: 1px solid var(--ss-border); }
.ss-sysset-row:hover { background: var(--ss-surface-2); }
.ss-sysset-row:focus-visible { outline-offset: -2px; }
.ss-sysset-text {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 2px;
	min-width: 0;
}
.ss-sysset-text b { color: var(--ss-text); font-weight: 600; }
.ss-sysset-text > span { color: var(--ss-muted); font-size: var(--ss-fs-sm); }
</style>
