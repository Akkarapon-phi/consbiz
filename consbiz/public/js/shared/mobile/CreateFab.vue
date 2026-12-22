<!-- ปุ่มสร้างลอยขวาล่าง: เลื่อนลง = หลบ เลื่อนขึ้นหรือถึงท้ายหน้า = กลับมา
     options มีมากกว่า 1 = เปิดแผ่นให้เลือกวิธีสร้าง [{ key, label, note, icon, onclick }] -->
<template>
	<Teleport to="#ss-layer">
		<button type="button" class="m-fab" :class="{ 'is-away': away }" @click="tap">
			<Icon name="plus" :size="20" :stroke="2.6" /> {{ label }}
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
const away = ref(false);
let last = 0;

function on_scroll() {
	const y = window.scrollY;
	const end = y + window.innerHeight >= document.documentElement.scrollHeight - 8;
	if (Math.abs(y - last) < 6 && !end) return;
	away.value = y > last && y > 24 && !end;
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
