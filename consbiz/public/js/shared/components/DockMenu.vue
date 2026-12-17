<!--
	เมนูลอยข้าง Dock หน้าตาและตำแหน่งตาม frappe.ui.Dropdown (es-menu, side: right, align: end)
	หน้าแอปไม่โหลด desk จึงใช้ของ Frappe ตรงๆ ไม่ได้
	groups = [{ label?, items: [{ key, label, sub?, avatar?: { image?, text, tone }, icon?, image?, href?, selected?, choice?: "checkbox" | "radio", danger?, onclick? }] }]
-->
<template>
	<Transition name="ss-menu">
		<div
			v-if="open && anchor"
			ref="panel"
			class="ss-menu"
			role="menu"
			:aria-label="menu_label"
			:style="position"
			@keydown.esc.stop="on_keydown"
		>
			<div v-for="(group, g) in groups" :key="g" class="ss-menu-group" role="group">
				<div v-if="group.label" class="ss-menu-label">{{ group.label }}</div>
				<component
					:is="item.href ? 'a' : 'button'"
					v-for="item in group.items"
					:key="item.key"
					:type="item.href ? undefined : 'button'"
					:href="item.href"
					class="ss-menu-item"
					:class="{ 'is-selected': item.selected, 'is-danger': item.danger }"
					:role="item.choice ? `menuitem${item.choice}` : 'menuitem'"
					:aria-checked="item.choice ? Boolean(item.selected) : undefined"
					:tabindex="item.choice ? -1 : undefined"
					@click="activate(item)"
				>
					<span
						v-if="item.avatar"
						class="ss-avatar ss-user-avatar ss-menu-avatar"
						:class="`tone-${item.avatar.tone}`"
					>
						<img
							v-if="item.avatar.image && !broken.has(item.key)"
							:src="item.avatar.image"
							alt=""
							width="30"
							height="30"
							@error="broken.add(item.key)"
						/>
						<template v-else>{{ item.avatar.text }}</template>
					</span>
					<img
						v-else-if="item.image && !broken.has(item.key)"
						class="ss-menu-image"
						:src="item.image"
						alt=""
						width="16"
						height="16"
						@error="broken.add(item.key)"
					/>
					<Icon v-else-if="item.icon" :name="item.icon" :size="16" />
					<span v-if="item.sub" class="ss-menu-text ss-menu-text--two">
						<span>{{ item.label }}</span>
						<small>{{ item.sub }}</small>
					</span>
					<span v-else class="ss-menu-text">{{ item.label }}</span>
					<Icon v-if="item.choice" name="check" :size="15" :style="{ visibility: item.selected ? 'visible' : 'hidden' }" />
				</component>
			</div>
		</div>
	</Transition>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, reactive, ref, watch } from "vue";
import Icon from "./Icon.vue";

const props = defineProps({
	open: Boolean,
	anchor: { type: Object, default: null },
	groups: { type: Array, required: true },
	// "side" = ข้าง Dock ชิดล่างของปุ่ม (ค่าเดิม), "below" = ใต้ปุ่มบนแถบบน ชิดขวาของปุ่ม
	// "above" = เหนือปุ่ม ชิดขวา (ปุ่มในแถบล่างของมือถือ), "below-start" = ใต้ปุ่ม ชิดซ้ายของปุ่ม (dropdown ของแท็บ)
	placement: { type: String, default: "side" },
});
const emit = defineEmits(["close"]);

// ระยะจากขอบขวาของปุ่มถึงเมนู = ระยะขอบใน Dock (8px) + ระยะห่าง Dropdown ของ Frappe (4px)
const OFFSET = 12;

const panel = ref(null);
const position = ref({});
const broken = reactive(new Set());
const menu_label = computed(() =>
	props.anchor?.getAttribute("aria-label") || props.anchor?.title || props.anchor?.textContent.trim()
);

function activate(item) {
	item.onclick?.();
	if (item.choice === "checkbox") return;
	if (item.choice === "radio") props.anchor?.focus({ preventScroll: true });
	emit("close");
}

function on_pointerdown(event) {
	// ปุ่มที่เปิดเมนูสลับเปิด-ปิดเองตอนคลิก
	if (panel.value?.contains(event.target) || props.anchor?.contains(event.target)) return;
	emit("close");
}

function on_keydown(event) {
	if (event.key === "Escape") {
		event.stopPropagation();
		emit("close");
		props.anchor?.focus({ preventScroll: true });
		return;
	}
	if (event.key === "Tab") {
		props.anchor?.focus({ preventScroll: true });
		emit("close");
		return;
	}
	if (!["ArrowDown", "ArrowUp", "Home", "End"].includes(event.key) || !panel.value) return;
	event.preventDefault();
	const rows = [...panel.value.querySelectorAll(".ss-menu-item")];
	const current = rows.indexOf(document.activeElement);
	const next = {
		ArrowDown: current + 1 >= rows.length ? 0 : current + 1,
		ArrowUp: current <= 0 ? rows.length - 1 : current - 1,
		Home: 0,
		End: rows.length - 1,
	}[event.key];
	rows[next]?.focus();
}

function on_resize() {
	emit("close");
}

function unbind() {
	document.removeEventListener("pointerdown", on_pointerdown);
	document.removeEventListener("keydown", on_keydown);
	window.removeEventListener("resize", on_resize);
}

watch(
	() => props.open,
	async (open) => {
		unbind();
		if (!open || !props.anchor) return;
		const anchor = props.anchor;
		const rect = anchor.getBoundingClientRect();
		const viewport = document.documentElement.clientWidth;
		position.value =
			props.placement === "above"
				? {
						bottom: `${window.innerHeight - rect.top + 8}px`,
						// ปุ่มอยู่ซ้ายของจอ = เมนูชิดซ้ายของปุ่ม ไม่งั้นชิดขวา
						...(rect.left < window.innerWidth / 2
							? { left: `${Math.max(rect.left, 8)}px`, transformOrigin: "bottom left" }
							: {
								right: `${Math.max(viewport - rect.right, 8)}px`,
									transformOrigin: "bottom right",
							  }),
						maxHeight: `${rect.top - 16}px`,
				  }
				: props.placement === "below-start"
				? {
						top: `${rect.bottom + 8}px`,
						left: "8px",
						maxHeight: `${window.innerHeight - rect.bottom - 16}px`,
						transformOrigin: "top left",
				  }
				: props.placement === "below"
				? {
						top: `${rect.bottom + 8}px`,
						right: `${Math.max(viewport - rect.right, 8)}px`,
						maxHeight: `${window.innerHeight - rect.bottom - 16}px`,
						transformOrigin: "top right",
				  }
				: {
						left: `${rect.right + OFFSET}px`,
						bottom: `${window.innerHeight - rect.bottom}px`,
						// เมนูชิดล่างของปุ่ม รายการยาวเลื่อนในเมนู ไม่ล้นขอบจอบน
						maxHeight: `${rect.bottom - 8}px`,
				  };
		document.addEventListener("pointerdown", on_pointerdown);
		document.addEventListener("keydown", on_keydown);
		window.addEventListener("resize", on_resize);
		await nextTick();
		if (!props.open || props.anchor !== anchor || !panel.value) return;
		if (props.placement === "below-start")
			position.value.left = `${Math.max(8, Math.min(rect.left, viewport - panel.value.offsetWidth - 8))}px`;
		if (document.activeElement === anchor)
			panel.value.querySelector(".ss-menu-item")?.focus({ preventScroll: true });
	}
);
onBeforeUnmount(unbind);
</script>
