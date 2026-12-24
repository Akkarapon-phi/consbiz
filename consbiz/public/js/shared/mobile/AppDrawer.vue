<!-- เมนู ☰ ของมือถือแบบใหม่: ผู้ใช้ → ค้นหาทั้งระบบ → บริษัท → Home → โมดูลตามสิทธิ์ → บัญชี/ออกจากระบบ
     ปิดด้วยการกดฉากหลัง Esc หรือปัดซ้าย -->
<template>
	<Teleport to="body">
		<Transition name="m-veil"><div v-if="open" class="m-veil" @click="$emit('close')"></div></Transition>
		<Transition name="m-drawer">
			<aside
				v-if="open"
				ref="panel"
				class="m-drawer"
				role="dialog"
				aria-modal="true"
				aria-label="เมนู"
				tabindex="-1"
				@keydown.esc.stop="$emit('close')"
				@keydown.tab="trap"
				@pointerdown="swipe = $event.clientX"
				@pointerup="$event.clientX - swipe < -60 && $emit('close')"
			>
				<div class="m-drawer-head">
					<button type="button" class="m-who" @click="run(profile.onclick)">
						<span class="ss-avatar m-who-pic">
							<img v-if="boot.user_image" :src="boot.user_image" alt="" width="44" height="44" />
							<template v-else>{{ initials(boot.full_name || boot.user || "") }}</template>
						</span>
						<span class="m-who-name"><b>{{ boot.full_name }}</b><small>บัญชีของฉัน</small></span>
					</button>
					<button type="button" class="m-find is-button" @click="run(search)">
						<Icon name="search" :size="18" /> ค้นหาทั้งระบบ
					</button>
				</div>
				<nav class="m-drawer-body" aria-label="โมดูล">
					<button v-if="(boot.companies || []).length > 1" type="button" class="m-option m-company" @click="run(company)">
						<Icon name="layers" :size="20" />
						<span><small>บริษัท</small>{{ state.company || "ทุกบริษัท" }}</span>
						<Icon name="chevron-down" :size="16" />
					</button>
					<button type="button" class="m-option" @click="run(() => go('desktop'))"><Icon name="home" :size="22" /><span>Home</span></button>
					<template v-for="g in groups" :key="g.key">
						<h2>{{ g.label }}</h2>
						<component
							:is="m.local ? 'button' : 'a'"
							v-for="m in g.modules"
							:key="m.key"
							:type="m.local ? 'button' : undefined"
							:href="m.local ? undefined : m.url"
							class="m-option"
							:class="{ 'is-active': m.local && m.section === state.section }"
							:aria-current="m.local && m.section === state.section ? 'page' : undefined"
							@click="m.local && run(() => open_module(m.section))"
						>
							<Icon :name="m.icon" :size="22" />
							<span>{{ m.label }}</span>
							<em v-if="module_badge(m, state)">{{ module_badge(m, state) }}</em>
						</component>
					</template>
					<h2>อื่นๆ</h2>
					<component
						:is="item.href ? 'a' : 'button'"
						v-for="item in extras"
						:key="item.key"
						:type="item.href ? undefined : 'button'"
						:href="item.href"
						class="m-option"
						@click="item.onclick && run(item.onclick)"
					>
						<Icon :name="item.icon" :size="22" /><span>{{ item.label }}</span>
					</component>
				</nav>
			</aside>
		</Transition>
	</Teleport>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from "vue";
import Icon from "../components/Icon.vue";
import { module_badge } from "../modules.js";
import { boot, go, initials, state } from "../api.js";
import { open_module } from "./home.js";

const props = defineProps({
	open: Boolean,
	groups: { type: Array, default: () => [] },
	// เมนูผู้ใช้ชุดเดียวกับ avatar (user_groups ของ AppShell)
	user_items: { type: Array, default: () => [] },
	search: Function,
	company: Function,
});
const emit = defineEmits(["close"]);
const panel = ref(null);
const swipe = ref(0);
const profile = computed(() => props.user_items.find((i) => i.key === "profile") || {});
const extras = computed(() => props.user_items.filter((i) => !["profile", "settings", "keys"].includes(i.key)));

function run(action) {
	emit("close");
	action?.();
}
let opener = null;
watch(
	() => props.open,
	async (open) => {
		document.body.classList.toggle("ss-locked", open);
		if (open) {
			opener = document.activeElement;
			await nextTick();
			panel.value?.focus();
		} else if (opener?.isConnected) opener.focus({ preventScroll: true });
	}
);
onBeforeUnmount(() => document.body.classList.remove("ss-locked"));

function trap(event) {
	const items = [...panel.value.querySelectorAll("button, a[href]")];
	const edge = event.shiftKey ? items[0] : items.at(-1);
	if (document.activeElement !== edge && document.activeElement !== panel.value) return;
	if (document.activeElement === panel.value && !event.shiftKey) return;
	event.preventDefault();
	(event.shiftKey ? items.at(-1) : items[0]).focus();
}
</script>
