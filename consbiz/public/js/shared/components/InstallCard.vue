<!-- การ์ดติดตั้งแอปบนหน้าแรก แสดงเมื่อเบราว์เซอร์นี้ติดตั้งได้และยังไม่ได้ติดตั้ง (shared/install.js) ปิดแล้วยังติดตั้งได้จากเมนู avatar
     หน้าพนักงานใน ConsERP (/conserp/self) = ชวนติดตั้งแอพพนักงานซึ่งเป็นอีกแอพ (ไปหน้า /staff/install) -->
<template>
	<section v-if="visible" class="ss-install-card" :aria-label="`ติดตั้ง${name}`">
		<img class="ss-install-logo" :src="icon" alt="" width="44" height="44" />
		<div class="ss-install-text">
			<div class="ss-install-title">ติดตั้ง{{ name }}</div>
			<div class="ss-install-sub">{{ note }}</div>
		</div>
		<div class="ss-install-actions">
			<button type="button" class="ss-btn ss-btn--primary ss-btn--sm" @click="STAFF_CARD ? open_staff_install() : start_install()">ติดตั้ง</button>
			<button type="button" class="ss-icon-btn" aria-label="ไม่ใช่ตอนนี้" @click="STAFF_CARD ? dismiss_staff_card() : dismiss_install()">
				<Icon name="x" :size="16" />
			</button>
		</div>
	</section>
</template>

<script setup>
import { computed } from "vue";
import Icon from "./Icon.vue";
import { app } from "../app.js";
import { dismiss_install, dismiss_staff_card, install, install_mode, start_install } from "../install.js";
import { APP_ICON, APP_NAME, STAFF, STAFF_ICON, STAFF_INSTALL } from "../staff.js";

const STAFF_CARD = !STAFF && app.key === "self";
const icon = STAFF_CARD ? STAFF_ICON : APP_ICON;
const name = STAFF_CARD ? "แอพพนักงาน" : `แอป ${APP_NAME}`;
const open_staff_install = () => (window.location.href = STAFF_INSTALL);
const visible = computed(() => (STAFF_CARD ? !install.staff_dismissed : install_mode.value && !install.dismissed));
const note = computed(() => {
	if (STAFF_CARD) return "แยกจาก ConsERP มีไอคอนของตัวเอง เปิดมาลงเวลาได้เลย";
	return install_mode.value === "ios" ? "เพิ่มไปยังหน้าจอโฮม เปิดได้เหมือนแอป และรับแจ้งเตือนได้" : "เปิดจากไอคอนบนหน้าจอได้เลย ไม่ต้องพิมพ์ลิงก์";
});
</script>
