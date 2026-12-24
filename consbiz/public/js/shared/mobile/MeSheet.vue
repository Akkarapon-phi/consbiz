<!-- เมนูล่าง "ฉัน" ของ Home: งานส่วนตัว (Self Service) + เมนูผู้ใช้ชุดเดียวกับ avatar -->
<template>
	<Sheet :open="open" :title="boot.full_name" :subtitle="boot.user" @close="$emit('close')">
		<div class="m-options">
			<a v-for="s in self_pages" :key="s.key" class="m-option" :href="s.href"><Icon :name="s.icon" :size="21" /><span>{{ s.label }}</span></a>
			<component :is="i.href ? 'a' : 'button'" v-for="i in items.filter((x) => x.key !== 'profile')" :key="i.key" :type="i.href ? undefined : 'button'" :href="i.href" class="m-option" @click="run(i)">
				<Icon :name="i.icon" :size="21" /><span>{{ i.label }}</span>
			</component>
		</div>
	</Sheet>
</template>

<script setup>
import Icon from "../components/Icon.vue";
import Sheet from "../components/Sheet.vue";
import { boot } from "../api.js";
import { has_module, SELF_PAGES } from "./home.js";

defineProps({ open: Boolean, items: { type: Array, default: () => [] } });
const emit = defineEmits(["close"]);
const self_pages = has_module("self") ? SELF_PAGES.map(([key, label, icon, path]) => ({ key, label, icon, href: `/conserp/self${path}` })) : [];
function run(item) {
	emit("close");
	item.onclick?.();
}
</script>
