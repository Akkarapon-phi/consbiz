<template>
	<div class="ss-split-button" :class="{ 'is-on': pressed }" role="group" :aria-label="action_label" @keydown.esc="on_escape">
		<button
			type="button"
			class="pl-tool ss-split-button__toggle"
			:aria-label="action_label"
			:aria-pressed="pressed"
			:title="detail ? `${action_label} · ${detail}` : action_label"
			@click="emit('toggle')"
			@keydown.alt.down.prevent.stop="open_menu"
		>
			<Icon :name="icon" :size="18" />
			<span class="pl-tool-label ss-split-button__label">
				{{ label }}
				<small v-if="detail">{{ detail }}</small>
			</span>
		</button>
		<button
			ref="arrow"
			type="button"
			class="pl-tool ss-split-button__arrow"
			:aria-label="menu_label"
			:title="menu_label"
			:disabled="!items.length"
			aria-haspopup="menu"
			:aria-expanded="open"
			@click="open ? (open = false) : open_menu()"
			@keydown.down.prevent.stop="open_menu"
		>
			<Icon name="chevron-down" :size="12" />
		</button>
		<Teleport to="#ss-layer">
			<DockMenu :open="open" :anchor="arrow" :groups="groups" placement="below-start" @close="open = false" />
		</Teleport>
	</div>
</template>

<script setup>
import { computed, onBeforeUnmount, ref, watch } from "vue";
import DockMenu from "./DockMenu.vue";
import Icon from "./Icon.vue";

const props = defineProps({
	label: { type: String, required: true },
	detail: String,
	action_label: { type: String, required: true },
	menu_label: { type: String, required: true },
	icon: { type: String, required: true },
	pressed: Boolean,
	items: { type: Array, required: true },
});
const emit = defineEmits(["toggle"]);
const arrow = ref(null);
const open = ref(false);
const groups = computed(() => [{ items: props.items }]);

function open_menu() {
	if (!props.items.length) return;
	arrow.value.focus({ preventScroll: true });
	open.value = true;
}

function on_escape(event) {
	if (!open.value) return;
	event.stopPropagation();
	open.value = false;
	arrow.value.focus({ preventScroll: true });
}

function on_scroll(event) {
	if (event.target.contains?.(arrow.value)) open.value = false;
}

watch(open, (value) => {
	if (value) window.addEventListener("scroll", on_scroll, true);
	else window.removeEventListener("scroll", on_scroll, true);
});
onBeforeUnmount(() => window.removeEventListener("scroll", on_scroll, true));
</script>
