<!-- การ์ด "ติดตั้งแอป ConsERP" บนหน้าแรก (Desktop.vue) แสดงเมื่อเบราว์เซอร์นี้ติดตั้งได้และยังไม่ได้ติดตั้ง (shared/install.js)
     ปิดการ์ดแล้วยังติดตั้งได้จากเมนู avatar -->
<template>
	<section v-if="install_mode && !install.dismissed" class="ss-install-card" aria-label="ติดตั้งแอป">
		<img class="ss-install-logo" :src="APP_ICON" alt="" width="44" height="44" />
		<div class="ss-install-text">
			<div class="ss-install-title">ติดตั้งแอป {{ APP_NAME }}</div>
			<div class="ss-install-sub">
				{{ install_mode === "ios" ? "เพิ่มไปยังหน้าจอโฮม เปิดได้เหมือนแอป และรับแจ้งเตือนได้" : "เปิดจากไอคอนบนหน้าจอได้เลย ไม่ต้องพิมพ์ลิงก์" }}
			</div>
		</div>
		<div class="ss-install-actions">
			<button type="button" class="ss-btn ss-btn--primary ss-btn--sm" @click="start_install">ติดตั้ง</button>
			<button type="button" class="ss-icon-btn" aria-label="ไม่ใช่ตอนนี้" @click="dismiss_install">
				<Icon name="x" :size="16" />
			</button>
		</div>
	</section>
</template>

<script setup>
import Icon from "./Icon.vue";
import { dismiss_install, install, install_mode, start_install } from "../install.js";
import { APP_ICON, APP_NAME } from "../staff.js";
</script>
