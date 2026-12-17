<!-- เลือกหมวดงาน (มือถือ): ทุกหมวดที่มีสิทธิ์ แบ่งตามกลุ่ม เหมือนแถบข้าง เปิดจากปุ่มบนแถบบน (TopBar) -->
<template>
	<Sheet :open="open" title="หมวดงาน" subtitle="เลือกงานที่จะทำ" @close="$emit('close')">
		<ModuleGrid @choose="choose" />
		<button type="button" class="ss-btn ss-btn--ghost ss-btn--block ss-launcher-home" @click="choose('desktop')">
			<Icon name="grid" :size="18" />
			หน้าแรก
		</button>
		<!-- มือถือไม่มีแถบข้าง: ตั้งค่าระบบอยู่ท้ายสุดของหน้าเลือกหมวด เฉพาะผู้ดูแลระบบ -->
		<component
			:is="app.sections.settings ? 'button' : 'a'"
			v-if="is_admin()"
			:type="app.sections.settings ? 'button' : undefined"
			:href="app.sections.settings ? undefined : '/conserp/settings'"
			class="ss-btn ss-btn--ghost ss-btn--block ss-launcher-home"
			@click="app.sections.settings && choose('settings')"
		>
			<Icon name="settings" :size="18" />
			ตั้งค่าระบบ
		</component>
	</Sheet>
</template>

<script setup>
import Icon from "./Icon.vue";
import Sheet from "./Sheet.vue";
import ModuleGrid from "./ModuleGrid.vue";
import { app } from "../app.js";
import { go, switch_section } from "../api.js";
import { is_admin } from "../settings_pages.js";

defineProps({ open: Boolean });
const emit = defineEmits(["close"]);

function choose(key) {
	emit("close");
	// ปิด sheet ก่อนแล้วค่อยเปลี่ยนหน้า (ไม่ให้ 2 animation ชนกัน)
	setTimeout(() => (key === "settings" ? go("settings") : switch_section(key)), 160);
}
</script>
