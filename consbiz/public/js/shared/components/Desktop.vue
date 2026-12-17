<!-- หน้าแรกของ ConsERP (/<base>/desktop, start_url ของ PWA): ไอคอนแอป (หมวดงาน) ของทุกแอปที่มีสิทธิ์ เรียงกลางจอ
     ไม่ต้องเลือกโครงการ (หมวดของหน้างานถามโครงการเมื่อเปิดหมวด) ตกลง 2026-12-11: แอปอย่างเดียว จัดกลุ่มตาม GROUPS ไม่มีคำทักทาย/งานรอคุณ
     มีงานรอ = จุดตัวเลขแดงบนไอคอน (ModuleGrid) -->
<template>
	<div class="ss-desktop">
		<TopBar title="หน้าแรก" no_project />
		<div class="ss-content">
			<InstallCard class="ss-home-install" />
			<ModuleGrid home class="ss-home-apps" @choose="switch_section" />
		</div>
	</div>
</template>

<script setup>
import InstallCard from "./InstallCard.vue";
import ModuleGrid from "./ModuleGrid.vue";
import TopBar from "./TopBar.vue";
import { switch_section } from "../api.js";
</script>
