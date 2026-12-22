<!-- ปุ่มสร้างลอยขวาล่าง: อยู่ตลอด เลื่อนลง = หุบเหลือ + เลื่อนขึ้น = กางออก
     options มีมากกว่า 1 = เปิดแผ่นให้เลือกวิธีสร้าง [{ key, label, note, icon, onclick }] -->
<template>
	<Teleport to="#ss-layer">
		<button type="button" class="m-fab" :class="{ 'is-small': small }" :aria-label="label" @click="tap">
			<Icon name="plus" :size="20" :stroke="2.6" /><span><span>{{ label }}</span></span>
		</button>
	</Teleport>
	<Sheet :open="open" :title="title" @close="open = false">
		<div class="m-options">
			<button v-for="o in options" :key="o.key" type="button" class="m-option" @click="pick(o)">
				<Icon :name="o.icon" :size="22" />
				<span>{{ o.label }}<small v-if="o.note">{{ o.note }}</small></span>
			</button>
		</div>
	</Sheet>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref } from "vue";
import Icon from "../components/Icon.vue";
import Sheet from "../components/Sheet.vue";

const props = defineProps({ label: String, title: String, options: { type: Array, required: true } });
const open = ref(false);
const small = ref(false);
let last = 0;

function on_scroll() {
	// ตัดช่วงที่ iPhone เด้งเกินท้ายหน้า ไม่ให้นับเป็นการเลื่อนขึ้น
	const y = Math.min(window.scrollY, document.documentElement.scrollHeight - window.innerHeight);
	if (Math.abs(y - last) < 6) return;
	small.value = y > last && y > 24;
	last = y;
}
onMounted(() => window.addEventListener("scroll", on_scroll, { passive: true }));
onBeforeUnmount(() => window.removeEventListener("scroll", on_scroll));

function tap() {
	if (props.options.length === 1) props.options[0].onclick();
	else open.value = true;
}
function pick(option) {
	open.value = false;
	option.onclick();
}
</script>
