<!-- หน้าแรกของ ConsERP (/<base>/desktop, start_url ของ PWA): ไอคอนแอป (หมวดงาน) ของทุกแอปที่มีสิทธิ์ เรียงกลางจอ
     ไม่ต้องเลือกโครงการ (หมวดของหน้างานถามโครงการเมื่อเปิดหมวด) ตกลง 2026-12-11: แอปอย่างเดียว จัดกลุ่มตาม GROUPS ไม่มีคำทักทาย/งานรอคุณ
     มีงานรอ = จุดตัวเลขแดงบนไอคอน (ModuleGrid) -->
<template>
	<HomeMobile v-if="lab_on" />
	<div v-else class="ss-desktop">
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
import HomeMobile from "../mobile/HomeMobile.vue";
import { lab_on, lab_phone } from "../mobile/lab.js";
import { app } from "../app.js";
import { STAFF } from "../staff.js";
import { switch_section } from "../api.js";

// Home แบบใหม่ต้องใช้ข้อมูลของ bundle หลัก: เปิดจาก Self Service = โหลดหน้า Home จริง
if (app.key === "self" && lab_phone()) window.location.replace(STAFF ? "/staff/self" : "/conserp/desktop");
</script>
