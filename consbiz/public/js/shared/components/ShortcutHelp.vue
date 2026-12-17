<!-- แผ่นรวมคีย์ลัด (shortcut_help ใน shared/shortcuts.js) เปิดด้วย "?" หรือเมนู avatar วางครั้งเดียวที่ AppShell.vue -->
<template>
	<Sheet :open="shortcut_help.open" title="คีย์ลัด" subtitle="ใช้ได้เมื่อไม่ได้พิมพ์ในช่องกรอก" half @close="shortcut_help.open = false">
		<section v-for="group in SHORTCUT_GROUPS" :key="group.label" class="ss-keys">
			<h3 class="ss-keys-title">{{ group.label }}</h3>
			<dl>
				<div v-for="[key, label] in group.keys" :key="key" class="ss-keys-row">
					<dt><kbd v-for="part in key.split(' / ')" :key="part">{{ part }}</kbd></dt>
					<dd>{{ label }}</dd>
				</div>
			</dl>
		</section>
	</Sheet>
</template>

<script setup>
import Sheet from "./Sheet.vue";
import { SHORTCUT_GROUPS, shortcut_help } from "../shortcuts.js";
</script>
