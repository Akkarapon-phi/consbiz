<template>
	<Teleport to="body" :disabled="inline">
		<Transition name="ss-backdrop">
			<div v-if="open && !inline" class="ss-backdrop" :class="{ 'ss-backdrop--top': top }" @click="close"></div>
		</Transition>
		<Transition name="ss-sheet">
			<div
				v-if="open"
				ref="panel"
				class="ss-sheet"
				:class="{ 'ss-sheet--full': full, 'ss-sheet--half': half, 'ss-sheet--wide': wide, 'ss-sheet--side': side, 'ss-sheet--inline': inline, 'ss-sheet--top': top }"
				:style="drag ? { transform: `translate(-50%, ${drag}px)`, transition: 'none' } : null"
				role="dialog"
				:aria-modal="!inline"
				:aria-label="title || 'หน้าต่าง'"
				tabindex="-1"
				@keydown="on_key"
			>
				<div
					v-if="!inline"
					class="ss-sheet-grip"
					@pointerdown="start_drag"
					@pointermove="move_drag"
					@pointerup="end_drag"
					@lostpointercapture="cancel_drag"
				>
					<span></span>
				</div>
				<div v-if="title || $slots.header" class="ss-sheet-head">
					<slot name="header">
						<div class="ss-sheet-title">{{ title }}</div>
						<div v-if="subtitle" class="ss-sheet-sub">{{ subtitle }}</div>
					</slot>
					<button type="button" class="ss-icon-btn ss-sheet-close" aria-label="ปิด" @click="close">
						<Icon name="x" />
					</button>
				</div>
				<div class="ss-sheet-body" :class="{ 'is-form': form }">
					<slot />
				</div>
				<div v-if="$slots.footer" class="ss-sheet-foot">
					<slot name="footer" />
				</div>
			</div>
		</Transition>
	</Teleport>
</template>

<script setup>
// Bottom sheet: ลากแถบด้านบนลงเพื่อปิด
import { nextTick, ref, watch } from "vue";
import Icon from "./Icon.vue";

const props = defineProps({
	open: Boolean,
	title: String,
	subtitle: String,
	full: Boolean,
	half: Boolean,
	wide: Boolean,
	side: Boolean,
	inline: Boolean,
	// ซ้อนเหนือ sheet อื่น (เปิดจากในอีก sheet)
	top: Boolean,
	// ฟอร์มกรอก: เว้นระยะช่อง/กล่องในตัวเท่ากัน (.ss-sheet-body.is-form) sheet ดูข้อมูลไม่ต้องใส่
	form: Boolean,
});
const emit = defineEmits(["close"]);
const drag = ref(0);
const panel = ref(null);
let gesture;

function close() {
	emit("close");
}

function start_drag(event) {
	if (gesture || event.button !== 0) return;
	event.currentTarget.setPointerCapture(event.pointerId);
	gesture = { id: event.pointerId, start: event.clientY };
}

function move_drag(event) {
	if (gesture?.id === event.pointerId) drag.value = Math.max(0, event.clientY - gesture.start);
}

function end_drag(event) {
	if (gesture?.id !== event.pointerId) return;
	if (event.clientY - gesture.start > 90) close();
	cancel_drag(event);
}

function cancel_drag(event) {
	if (gesture?.id !== event.pointerId) return;
	gesture = null;
	drag.value = 0;
}

function on_key(event) {
	if (event.defaultPrevented) return;
	if (event.key === "Escape") {
		event.stopPropagation();
		close();
		return;
	}
	if (props.inline || event.key !== "Tab") return;
	const controls = [...panel.value.querySelectorAll(
		"button, a[href], input, select, textarea, [tabindex], [contenteditable='true']"
	)].filter((el) => !el.disabled && el.tabIndex >= 0 && el.getClientRects().length);
	const first = controls[0];
	const last = controls.at(-1);
	const active = document.activeElement;
	if (!first || (event.shiftKey ? active === first || active === panel.value : active === last)) {
		event.preventDefault();
		((event.shiftKey ? last : first) || panel.value).focus();
	}
}

watch(
	() => props.open,
	async (open, _old, on_cleanup) => {
		if (!open) return;
		const opener = document.activeElement;
		on_cleanup(() => {
			if (panel.value?.contains(document.activeElement)) opener?.focus({ preventScroll: true });
		});
		await nextTick();
		if (props.open && document.activeElement === opener)
			panel.value?.focus({ preventScroll: true });
	},
	{ immediate: true }
);
</script>

<style scoped>
.ss-sheet.ss-sheet--inline {
	position: relative;
	inset: auto;
	z-index: auto;
	width: 100%;
	flex: 0 1 52%;
	min-height: 0;
	transform: none;
	border-radius: var(--ss-radius) var(--ss-radius) 0 0;
}
.ss-sheet--inline .ss-sheet-head {
	padding-top: 12px;
}
.ss-sheet--inline .ss-sheet-close {
	top: 8px;
}
.ss-sheet--inline:is(.ss-sheet-enter-active, .ss-sheet-leave-active) {
	transition: opacity 0.2s var(--ss-ease);
}
.ss-sheet--inline:is(.ss-sheet-enter-from, .ss-sheet-leave-to) {
	opacity: 0;
}
@media (min-width: 768px) {
	.ss-sheet.ss-sheet--side {
		inset: calc(var(--ss-head-h) + 12px) 12px 12px auto;
		width: min(360px, calc(100vw - 24px));
		max-height: none;
		transform: none;
	}
	.ss-sheet--side:is(.ss-sheet-enter-from, .ss-sheet-leave-to) {
		transform: translateX(calc(100% + 12px));
		opacity: 1;
	}
	.ss-sheet--side:is(.ss-sheet-enter-active, .ss-sheet-leave-active) {
		transition: transform 0.25s var(--ss-ease);
	}
}
@media (prefers-reduced-motion: reduce) {
	.ss-sheet--side:is(.ss-sheet-enter-active, .ss-sheet-leave-active) {
		transition: none;
	}
}
</style>
