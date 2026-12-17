<!-- เมนูหน้าแผนงานและเมนูคลิกขวา menu = { x, y, anchor?, items } หรือ null
     items: { label, icon, hint, disabled, danger, action } หรือ { label, icon, href } หรือ { sep: true }
     ปิดเมื่อคลิกนอกเมนู, Esc, เลื่อนจอ หรือเปลี่ยนขนาดจอ -->
<template>
	<Teleport to="#ss-layer">
		<Transition name="ss-pop-menu">
			<ul v-if="menu" ref="list" class="ss-select-menu pl-menu" role="menu" :style="position" @contextmenu.prevent>
				<template v-for="(item, i) in menu.items" :key="i">
					<li v-if="item.sep" class="pl-menu-sep" role="separator"></li>
					<li v-else-if="item.href" class="pl-menu-link" role="none">
						<a :href="item.href" target="_blank" rel="noopener" role="menuitem" @click="close">
							<Icon :name="item.icon" :size="15" />
							<span class="pl-menu-label">{{ item.label }}</span>
						</a>
					</li>
					<li
						v-else
						role="menuitem"
						:aria-disabled="Boolean(item.disabled)"
						:class="{ 'is-disabled': item.disabled, 'is-danger': item.danger }"
						@click="run(item)"
					>
						<Icon :name="item.icon" :size="15" />
						<span class="pl-menu-label">{{ item.label }}</span>
						<small v-if="item.hint">{{ item.hint }}</small>
					</li>
				</template>
			</ul>
		</Transition>
	</Teleport>
</template>

<script setup>
import { nextTick, onBeforeUnmount, ref, watch } from "vue";
import Icon from "../../../../shared/components/Icon.vue";

const props = defineProps({ menu: { type: Object, default: null } });
const emit = defineEmits(["close"]);

const list = ref(null);
const position = ref({});
const MARGIN = 8;

function run(item) {
	if (item.disabled) return;
	emit("close");
	item.action();
}

const close = () => emit("close");
function outside(event) {
	if (!list.value?.contains(event.target) && !props.menu?.anchor?.contains(event.target)) close();
}
function on_key(event) {
	if (event.key !== "Escape") return;
	props.menu?.anchor?.focus({ preventScroll: true });
	close();
}
function listen(on) {
	const method = on ? "addEventListener" : "removeEventListener";
	document[method]("pointerdown", outside, true);
	document[method]("keydown", on_key);
	window[method]("scroll", close, true);
	window[method]("resize", close);
}

// เปิดที่ตำแหน่งเมาส์หรือชิดขวาของปุ่ม แล้วขยับเข้าจอถ้าล้นขอบ
watch(
	() => props.menu,
	async (menu, previous) => {
		if (Boolean(menu) !== Boolean(previous)) listen(Boolean(menu));
		if (!menu) return;
		position.value = { left: `${menu.x}px`, top: `${menu.y}px` };
		await nextTick();
		if (props.menu !== menu) return;
		const box = list.value?.getBoundingClientRect();
		if (!box) return;
		const x = menu.anchor ? menu.x - list.value.offsetWidth : menu.x;
		position.value = {
			left: `${Math.max(MARGIN, Math.min(x, window.innerWidth - list.value.offsetWidth - MARGIN))}px`,
			top: `${Math.max(MARGIN, Math.min(menu.y, window.innerHeight - box.height - MARGIN))}px`,
		};
		if (menu.anchor && document.activeElement === menu.anchor)
			list.value.querySelector("a")?.focus({ preventScroll: true });
	}
);
onBeforeUnmount(() => {
	if (props.menu) listen(false);
});
</script>
