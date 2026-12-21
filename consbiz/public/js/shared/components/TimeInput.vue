<!-- ช่องเวลาของแอป (แทน <input type="time"> ของเบราว์เซอร์ที่ใช้ยาก): แสดง "HH:MM น." เปิดแผงเลือกชั่วโมง (0-23) และนาที (0-59) เป็น 2 คอลัมน์เลื่อนได้ คลิกนาทีแล้วปิดเอง
     ค่า = "HH:MM" (24 ชม.) เลือกนาทีแล้วปิดเอง ปุ่ม "ตอนนี้" / "ล้าง" คีย์บอร์ด: Enter/Space/↓ เปิด, Esc ปิด -->
<template>
	<button
		ref="trigger"
		type="button"
		class="ss-select ss-date ss-time"
		:class="[`ss-select--${variant}`, { 'is-open': open, 'is-empty': !modelValue }]"
		:disabled="disabled"
		aria-haspopup="dialog"
		:aria-expanded="open"
		:aria-label="label"
		@click="toggle"
		@keydown="on_key"
	>
		<Icon name="clock" :size="16" class="ss-date-icon" />
		<span class="ss-select-value">{{ modelValue ? `${modelValue} น.` : placeholder }}</span>
	</button>
	<Teleport to="body">
		<Transition name="ss-pop-menu">
			<div v-if="open" ref="panel" class="ss-cal-pop ss-time-pop" role="dialog" :aria-label="label" :style="pop_style" @keydown.esc="hide()">
				<div class="ss-time-cols">
					<div class="ss-time-col-wrap">
						<div class="ss-time-col-title">ชั่วโมง</div>
						<div ref="hour_col" class="ss-time-col" role="listbox" aria-label="ชั่วโมง">
							<button v-for="h in HOURS" :key="h" type="button" class="ss-time-opt" :class="{ 'is-selected': h === current_hour }" role="option" :aria-selected="h === current_hour" @mousedown.prevent="choose_hour(h)">{{ two(h) }}</button>
						</div>
					</div>
					<div class="ss-time-col-wrap">
						<div class="ss-time-col-title">นาที</div>
						<div ref="minute_col" class="ss-time-col" role="listbox" aria-label="นาที">
							<button v-for="m in MINUTES" :key="m" type="button" class="ss-time-opt" :class="{ 'is-selected': m === current_minute }" role="option" :aria-selected="m === current_minute" @mousedown.prevent="choose_minute(m)">{{ two(m) }}</button>
						</div>
					</div>
				</div>
				<div class="ss-cal-pop-foot">
					<button type="button" class="ss-link" @mousedown.prevent="choose_now">ตอนนี้</button>
					<button v-if="clearable" type="button" class="ss-link is-muted" @mousedown.prevent="clear">ล้าง</button>
				</div>
			</div>
		</Transition>
	</Teleport>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, ref } from "vue";
import Icon from "./Icon.vue";

const props = defineProps({
	modelValue: { type: String, default: "" },
	placeholder: { type: String, default: "เลือกเวลา" },
	variant: { type: String, default: "field" },
	label: { type: String, default: "เวลา" },
	disabled: Boolean,
	clearable: Boolean,
});
const emit = defineEmits(["update:modelValue", "change"]);

const HOURS = Array.from({ length: 24 }, (_, h) => h);
const MINUTES = Array.from({ length: 60 }, (_, i) => i);
const two = (n) => String(n).padStart(2, "0");

const trigger = ref(null);
const panel = ref(null);
const open = ref(false);
const pop_style = ref({});
const hour_col = ref(null);
const minute_col = ref(null);

const parts = computed(() => {
	const m = /^(\d{1,2}):(\d{2})/.exec(props.modelValue || "");
	return m ? [Number(m[1]), Number(m[2])] : [null, null];
});
const current_hour = computed(() => parts.value[0]);
const current_minute = computed(() => parts.value[1]);

function place() {
	const box = trigger.value?.getBoundingClientRect();
	if (!box) return;
	const height = 290;
	const width = 210;
	const vh = window.visualViewport?.height || window.innerHeight;
	const below = vh - box.bottom;
	const up = below < height + 12 && box.top > below;
	const room = Math.max(160, (up ? box.top : below) - 16);
	pop_style.value = {
		width: `${width}px`,
		left: `${Math.max(8, Math.min(box.left, window.innerWidth - width - 8))}px`,
		maxHeight: `${Math.min(height, room)}px`,
		overflowY: "auto",
		...(up ? { bottom: `${window.innerHeight - box.top + 4}px` } : { top: `${box.bottom + 4}px` }),
	};
}

function show() {
	if (props.disabled) return;
	place();
	open.value = true;
	nextTick(scroll_to_selected);
	window.addEventListener("pointerdown", outside, true);
	window.addEventListener("scroll", place, true);
	window.addEventListener("resize", place);
}
function hide(focus = true) {
	open.value = false;
	window.removeEventListener("pointerdown", outside, true);
	window.removeEventListener("scroll", place, true);
	window.removeEventListener("resize", place);
	if (focus) trigger.value?.focus();
}
const toggle = () => (open.value ? hide() : show());
function outside(event) {
	if (!panel.value?.contains(event.target) && !trigger.value?.contains(event.target)) hide(false);
}

function set(value) {
	if (value !== props.modelValue) {
		emit("update:modelValue", value);
		emit("change", value);
	}
}
function scroll_to_selected() {
	for (const col of [hour_col.value, minute_col.value]) {
		const sel = col?.querySelector(".is-selected");
		if (col) col.scrollTop = sel ? sel.offsetTop - col.clientHeight / 2 + sel.offsetHeight / 2 : 0;
	}
}
function choose_hour(h) {
	set(`${two(h)}:${two(current_minute.value ?? 0)}`);
}
function choose_minute(m) {
	set(`${two(current_hour.value ?? new Date().getHours())}:${two(m)}`);
	hide();
}
function choose_now() {
	const now = new Date();
	set(`${two(now.getHours())}:${two(now.getMinutes())}`);
	hide();
}
function clear() {
	set("");
	hide();
}
function on_key(event) {
	if (["Enter", " ", "ArrowDown"].includes(event.key)) {
		event.preventDefault();
		if (!open.value) show();
	} else if (event.key === "Escape" && open.value) {
		event.preventDefault();
		hide();
	}
}
onBeforeUnmount(() => hide(false));
</script>
