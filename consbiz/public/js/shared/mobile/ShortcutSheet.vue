<!-- เลือกทางลัดบน Home (สูงสุด MAX_SHORTCUTS) แตะ = เอาออก ลาก = สลับตำแหน่ง (คีย์บอร์ด: ลูกศรซ้าย/ขวา) กดบันทึกจึงเก็บกับบัญชีผู้ใช้ -->
<template>
	<Sheet :open="open" title="ทางลัดของฉัน" :subtitle="`เลือกได้ ${MAX_SHORTCUTS} ปุ่ม ลากเพื่อสลับตำแหน่ง`" @close="$emit('close')">
		<div class="m-page m-pick">
			<div ref="row" class="m-card m-four is-modules is-edit">
				<button
					v-for="(s, i) in items"
					:key="s.key"
					type="button"
					:class="{ 'is-drag': drag?.key === s.key }"
					:aria-label="`เอา${s.label}ออก (ตำแหน่ง ${i + 1})`"
					@pointerdown="start($event, s.key)"
					@pointermove="move"
					@pointerup="drag = null"
					@pointercancel="drag = null"
					@click="remove(s.key)"
					@keydown.left.prevent="swap(i, i - 1)"
					@keydown.right.prevent="swap(i, i + 1)"
				>
					<i><Icon :name="s.icon" :size="22" /><u><Icon name="x" :size="12" :stroke="3" /></u></i>{{ s.label }}
				</button>
				<span v-for="n in MAX_SHORTCUTS - items.length" :key="n"><i></i>ว่าง</span>
			</div>
			<p v-if="full" class="m-pick-note" role="status">ครบ {{ MAX_SHORTCUTS }} ปุ่มแล้ว แตะปุ่มด้านบนเพื่อเอาออกก่อน</p>
			<section v-for="g in rest" :key="g.key">
				<h3 class="m-home-h">{{ g.label }}</h3>
				<div class="m-rows">
					<button v-for="s in g.items" :key="s.key" type="button" class="m-row m-todo" :disabled="full" @click="keys.push(s.key)">
						<Icon :name="s.icon" :size="20" /><span>{{ s.label }}</span><Icon name="plus" :size="18" />
					</button>
				</div>
			</section>
		</div>
		<template #footer>
			<div class="m-pick-foot">
				<button type="button" class="ss-btn ss-btn--ghost ss-btn--lg" :disabled="busy" @click="save(null)">ค่าเริ่มต้น</button>
				<button type="button" class="ss-btn ss-btn--primary ss-btn--lg" :disabled="busy" @click="save(keys)">บันทึก</button>
			</div>
		</template>
	</Sheet>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import Icon from "../components/Icon.vue";
import Sheet from "../components/Sheet.vue";
import { show_error } from "../api.js";
import { MAX_SHORTCUTS, save_shortcuts } from "./home.js";

const props = defineProps({ open: Boolean, groups: { type: Array, required: true }, picked: { type: Array, required: true } });
const emit = defineEmits(["close"]);
const keys = ref([]);
const busy = ref(false);
const row = ref(null);
const drag = ref(null);
let dragged = false;
watch(() => props.open, (open) => open && (keys.value = [...props.picked]), { immediate: true });

const all = computed(() => new Map(props.groups.flatMap((g) => g.items).map((s) => [s.key, s])));
const items = computed(() => keys.value.map((key) => all.value.get(key)));
const full = computed(() => keys.value.length >= MAX_SHORTCUTS);
const rest = computed(() =>
	props.groups.map((g) => ({ ...g, items: g.items.filter((s) => !keys.value.includes(s.key)) })).filter((g) => g.items.length)
);

function swap(from, to) {
	if (to < 0 || to >= keys.value.length || from === to) return;
	const list = [...keys.value];
	list.splice(to, 0, ...list.splice(from, 1));
	keys.value = list;
}
function start(event, key) {
	dragged = false;
	drag.value = { key, x: event.clientX };
	event.currentTarget.setPointerCapture(event.pointerId);
}
function move(event) {
	if (!drag.value) return;
	if (!dragged && Math.abs(event.clientX - drag.value.x) < 8) return;
	dragged = true;
	const box = row.value.getBoundingClientRect();
	const to = Math.floor(((event.clientX - box.left) / box.width) * MAX_SHORTCUTS);
	swap(keys.value.indexOf(drag.value.key), Math.min(Math.max(to, 0), keys.value.length - 1));
}
// คลิกที่ตามมาหลังลากไม่นับเป็นการเอาออก
function remove(key) {
	if (dragged) dragged = false;
	else keys.value = keys.value.filter((k) => k !== key);
}
async function save(value) {
	busy.value = true;
	try {
		await save_shortcuts(value);
		emit("close");
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
	}
}
</script>
