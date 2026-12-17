<!-- ตารางหมวดงาน: ไอคอน + ชื่อ จัดกลุ่มตาม GROUPS (modules.js)
     หน้าแรก (Desktop.vue) = home: ทุกกลุ่มกลางจอ ไอคอนใหญ่, ตารางหมวดของมือถือ (SectionLauncher.vue) = ทุกกลุ่มเหมือนกัน (local_only ยังใช้กรองเฉพาะกลุ่มปัจจุบันได้)
     หมวดของแอปนี้สลับในแอป หมวดของแอปอื่นเป็นลิงก์ (โหลด bundle ของแอปนั้น) -->
<template>
	<div class="ss-modules" :class="{ 'ss-modules--home': home }">
		<section v-for="g in groups" :key="g.key" class="ss-module-group">
			<h2 v-if="groups.length > 1" class="ss-module-group-title">{{ g.label }}</h2>
			<div class="ss-module-grid">
				<component
					:is="m.local ? 'button' : 'a'"
					v-for="m in g.modules"
					:key="m.key"
					:type="m.local ? 'button' : undefined"
					:href="m.local ? undefined : m.url"
					class="ss-module"
					:class="{ 'is-active': m.local && m.section === state.section }"
					:title="m.note"
					@click="m.local && choose(m.section)"
				>
					<span class="ss-module-icon">
						<Icon :name="m.icon" :size="24" :stroke="2" />
						<span v-if="badge(m)" class="ss-module-badge">{{ badge(m) }}</span>
					</span>
					<span class="ss-module-label">{{ m.label }}</span>
				</component>
			</div>
		</section>
		<section v-if="boot.desk && !local_only" class="ss-module-group">
			<h2 v-if="groups.length > 1" class="ss-module-group-title">อื่นๆ</h2>
			<div class="ss-module-grid">
				<a
					class="ss-module"
					href="/app"
					title="เอกสารและรายงานทั้งหมด"
				>
					<span class="ss-module-icon"><Icon name="monitor" :size="24" :stroke="2" /></span>
					<span class="ss-module-label">ระบบเต็ม</span>
				</a>
			</div>
		</section>
	</div>
</template>

<script setup>
import Icon from "./Icon.vue";
import { boot, state, vibrate } from "../api.js";
import { group_of, module_badge, module_groups } from "../modules.js";

const props = defineProps({ local_only: Boolean, home: Boolean });
const emit = defineEmits(["choose"]);
const groups = module_groups().filter((g) => !props.local_only || g.key === group_of(state.section));
const badge = (m) => module_badge(m, state);

function choose(section) {
	vibrate(10);
	emit("choose", section);
}
</script>
