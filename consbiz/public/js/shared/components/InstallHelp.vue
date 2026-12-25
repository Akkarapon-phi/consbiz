<!-- แผ่นวิธีติดตั้งบน iPhone / iPad (เว็บเรียกหน้าต่างติดตั้งเองไม่ได้) เปิดจาก start_install() ใน shared/install.js
     วางครั้งเดียวที่ AppShell.vue -->
<template>
	<Sheet :open="install.help" :title="`ติดตั้งแอป ${APP_NAME}`" subtitle="เพิ่มไปยังหน้าจอโฮม 3 ขั้นตอน" half @close="install.help = false">
		<ol class="ss-install-steps">
			<li>
				<span class="ss-install-num">1</span>
				<span>
					แตะปุ่ม <b>แชร์</b>
					<svg class="ss-install-share" viewBox="0 0 24 24" aria-hidden="true">
						<path d="M12 3v12M8 7l4-4 4 4M6 11H5a1 1 0 0 0-1 1v8a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-8a1 1 0 0 0-1-1h-1" />
					</svg>
					{{ install.ios_other ? "บนแถบที่อยู่ (มุมขวาบน)" : "ที่แถบล่างของ Safari" }}
				</span>
			</li>
			<li>
				<span class="ss-install-num">2</span>
				<span>เลื่อนลงแล้วเลือก <b>เพิ่มไปยังหน้าจอโฮม</b></span>
			</li>
			<li>
				<span class="ss-install-num">3</span>
				<span>แตะ <b>เพิ่ม</b> มุมขวาบน แล้วเปิดจากไอคอนบนหน้าจอ</span>
			</li>
		</ol>
		<p class="ss-install-note">ถ้าไม่เห็นเมนูนี้ ให้เปิดลิงก์นี้ใน Safari แล้วลองใหม่</p>
		<button type="button" class="ss-btn ss-btn--soft ss-btn--block" @click="install.help = false">เข้าใจแล้ว</button>
	</Sheet>
</template>

<script setup>
import { APP_NAME } from "../staff.js";
import Sheet from "./Sheet.vue";
import { install } from "../install.js";
</script>
