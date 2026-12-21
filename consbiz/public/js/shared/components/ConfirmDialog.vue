<!-- กล่องยืนยันของแอป แทน window.confirm (2026-12-19: กล่องของเบราว์เซอร์ไม่มีสไตล์แอป มีชื่อโดเมนบนหัว)
     เรียกผ่าน ask() ใน api.js (คืน Promise<boolean>) mount ครั้งเดียวใน AppShell อยู่เหนือ Sheet ใต้ celebrate
     Enter = ตกลง, Esc / แตะพื้นหลัง = ยกเลิก, danger = ปุ่มยืนยันสีแดง (ลบ / ยกเลิก / ทิ้งข้อมูล) -->
<template>
	<Teleport to="body">
		<Transition name="ss-ask">
			<div v-if="item" class="ss-ask-layer" @click.self="answer(false)" @keydown="on_key">
				<div
					ref="dialog"
					class="ss-ask"
					role="alertdialog"
					aria-modal="true"
					:aria-labelledby="item.title ? 'ss-ask-title' : undefined"
					aria-describedby="ss-ask-message"
					tabindex="-1"
				>
					<span class="ss-ask-icon" :class="{ 'is-danger': item.danger }">
						<Icon :name="item.danger ? 'alert' : 'info'" :size="22" />
					</span>
					<div v-if="item.title" id="ss-ask-title" class="ss-ask-title">{{ item.title }}</div>
					<p id="ss-ask-message" class="ss-ask-message">{{ item.message }}</p>
					<p v-if="item.note" class="ss-ask-note">{{ item.note }}</p>
					<div class="ss-ask-actions">
						<button type="button" class="ss-btn ss-btn--ghost ss-btn--lg" @click="answer(false)">{{ item.cancel }}</button>
						<button
							ref="ok_btn"
							type="button"
							class="ss-btn ss-btn--lg ss-grow"
							:class="item.danger ? 'ss-btn--danger' : 'ss-btn--primary'"
							@click="answer(true)"
						>
							{{ item.ok }}
						</button>
					</div>
				</div>
			</div>
		</Transition>
	</Teleport>
</template>

<script setup>
import { computed, nextTick, ref, watch } from "vue";
import Icon from "./Icon.vue";
import { state } from "../api.js";

const item = computed(() => state.asks[0] || null);
const dialog = ref(null);
const ok_btn = ref(null);
let last_focus = null;

watch(item, async (now, before) => {
	if (now && !before) last_focus = document.activeElement;
	if (now) {
		await nextTick();
		ok_btn.value?.focus();
	} else {
		last_focus?.focus?.();
		last_focus = null;
	}
});

function answer(value) {
	const current = state.asks.shift();
	current?.resolve(value);
}
function on_key(event) {
	if (event.key === "Escape") {
		event.preventDefault();
		event.stopPropagation();
		answer(false);
		return;
	}
	if (event.key !== "Tab" || !dialog.value) return;
	const controls = [
		...dialog.value.querySelectorAll(
			"button, a[href], input, select, textarea, [tabindex], [contenteditable='true']"
		),
	].filter((el) => !el.disabled && el.tabIndex >= 0 && el.getClientRects().length);
	const first = controls[0];
	const last = controls.at(-1);
	const active = document.activeElement;
	if (!first || (event.shiftKey ? active === first || active === dialog.value : active === last)) {
		event.preventDefault();
		((event.shiftKey ? last : first) || dialog.value).focus();
	}
}
</script>

<style>
.ss-ask-layer {
	position: fixed;
	inset: 0;
	z-index: 85;
	display: grid;
	place-items: center;
	padding: 20px;
	background: var(--ss-backdrop);
}
.ss-ask {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 8px;
	width: min(400px, 100%);
	padding: 22px 20px 18px;
	border-radius: var(--ss-radius);
	background: var(--ss-surface);
	color: var(--ss-text);
	box-shadow: var(--ss-shadow-lg);
	text-align: center;
	outline: none;
}
.ss-ask-icon {
	display: grid;
	place-items: center;
	width: 44px;
	height: 44px;
	margin-bottom: 4px;
	border-radius: 999px;
	background: var(--ss-brand-soft);
	color: var(--ss-brand);
}
.ss-ask-icon.is-danger {
	background: var(--ss-danger-soft);
	color: var(--ss-danger);
}
.ss-ask-title {
	font-size: var(--ss-fs-title);
	font-weight: 700;
	line-height: 1.3;
}
.ss-ask-message {
	margin: 0;
	white-space: pre-line;
	line-height: 1.55;
}
.ss-ask-note {
	margin: 4px 0 0;
	padding: 8px 12px;
	border-radius: var(--ss-radius-sm);
	background: var(--ss-warning-soft);
	color: var(--ss-warning);
	font-size: var(--ss-fs-sm);
	white-space: pre-line;
}
.ss-ask-actions {
	display: flex;
	gap: 10px;
	width: 100%;
	margin-top: 10px;
}
.ss-ask-enter-active,
.ss-ask-leave-active {
	transition: opacity 0.16s ease;
}
.ss-ask-enter-active .ss-ask,
.ss-ask-leave-active .ss-ask {
	transition: transform 0.16s ease;
}
.ss-ask-enter-from,
.ss-ask-leave-to {
	opacity: 0;
}
.ss-ask-enter-from .ss-ask,
.ss-ask-leave-to .ss-ask {
	transform: scale(0.96);
}
@media (prefers-reduced-motion: reduce) {
	.ss-ask-enter-active .ss-ask,
	.ss-ask-leave-active .ss-ask {
		transition: none;
	}
}
</style>
