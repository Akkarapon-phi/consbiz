<!-- ดูรูปถ่ายเต็มจอในแอป (ไม่เปิดแท็บใหม่) ใช้โครง .ss-pdf ร่วมกับ PdfViewer/HtmlViewer
     ปัดซ้าย-ขวา = รูปเลื่อนตามนิ้วแล้วค่อยเลื่อนต่อ/เด้งกลับ (ที่รูปแรก/สุดท้ายลากได้เฉพาะแรงต้าน) แถบรูปย่อด้านล่างแตะเพื่อข้ามไปรูปนั้น
     แตะรูป = ขยาย/พอดีจอ (ตอนขยายใช้เลื่อนดูรูป ไม่เปลี่ยนรูป) ปุ่มลูกศรบนจอ/คีย์บอร์ด Esc ปิด
     images = [{ image, caption, label }] label = ชื่อกลุ่ม (งาน/ช่วง) แสดงที่แถบบน index เปลี่ยนด้วย v-model:index -->
<template>
	<Teleport to="body">
		<Transition name="ss-pdf">
			<div v-if="open && current" class="ss-pdf ss-imgv" role="dialog" aria-modal="true" aria-label="รูปถ่าย">
				<header class="ss-pdf-bar">
					<button type="button" class="ss-icon-btn" aria-label="ปิด" @click="$emit('close')">
						<Icon name="x" :size="22" />
					</button>
					<div class="ss-pdf-title">
						<b>{{ current.label || "รูปถ่าย" }}</b>
						<small>{{ index + 1 }} / {{ images.length }}</small>
					</div>
					<a class="ss-icon-btn" :href="current.image" :download="file_name" aria-label="ดาวน์โหลดรูป" title="ดาวน์โหลดรูป">
						<Icon name="download" :size="19" />
					</a>
				</header>
				<div
					ref="stage"
					class="ss-imgv-stage"
					@pointerdown="down"
					@pointermove="move"
					@pointerup="up"
					@pointercancel="up"
				>
					<div class="ss-imgv-track" :class="{ 'is-settle': !dragging }" :style="{ transform: track_transform }">
						<div v-for="(img, i) in images" :key="img.image" class="ss-imgv-slide" :class="{ 'is-zoom': zoom && i === index }">
							<img
								v-if="Math.abs(i - index) <= 1"
								:src="img.image"
								:alt="img.caption || 'รูปถ่าย'"
								draggable="false"
								@click="tap(i)"
							/>
						</div>
					</div>
					<button v-if="index > 0" type="button" class="ss-imgv-nav is-prev" aria-label="รูปก่อนหน้า" @click="go(-1)">
						<Icon name="chevron-left" :size="24" />
					</button>
					<button v-if="index < images.length - 1" type="button" class="ss-imgv-nav is-next" aria-label="รูปถัดไป" @click="go(1)">
						<Icon name="chevron-right" :size="24" />
					</button>
				</div>
				<p v-if="current.caption" class="ss-imgv-caption">{{ current.caption }}</p>
				<div v-if="images.length > 1" ref="strip" class="ss-imgv-strip" role="tablist">
					<button
						v-for="(img, i) in images"
						:key="img.image"
						type="button"
						role="tab"
						class="ss-imgv-thumb"
						:class="{ 'is-active': i === index }"
						:aria-label="`รูปที่ ${i + 1}`"
						:aria-selected="i === index"
						@click="jump(i)"
					>
						<img :src="img.image" alt="" loading="lazy" />
					</button>
				</div>
			</div>
		</Transition>
	</Teleport>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from "vue";
import Icon from "./Icon.vue";

const props = defineProps({
	open: Boolean,
	images: { type: Array, default: () => [] },
	index: { type: Number, default: 0 },
});
const emit = defineEmits(["close", "update:index"]);

const zoom = ref(false);
const stage = ref(null);
const strip = ref(null);
const dx = ref(0); // ระยะที่นิ้วลากอยู่ (px)
const dragging = ref(false);
const current = computed(() => props.images[props.index]);
const file_name = computed(() => (current.value?.image || "").split("/").pop());
const track_transform = computed(() => `translateX(calc(${-props.index * 100}% + ${dx.value}px))`);

function jump(i) {
	if (i < 0 || i >= props.images.length || i === props.index) return;
	zoom.value = false;
	emit("update:index", i);
}
const go = (step) => jump(props.index + step);

// ลากรูปตามนิ้ว (pointer events ใช้ได้ทั้งนิ้วและเมาส์) ปล่อยเมื่อลากเกิน 1/5 ของความกว้างหรือปัดเร็ว = ไปรูปถัดไป ไม่งั้นเด้งกลับ
let drag = null;
function down(event) {
	if (zoom.value || (event.pointerType === "mouse" && event.button !== 0)) return;
	if (event.target.closest(".ss-imgv-nav")) return;
	drag = { id: event.pointerId, x: event.clientX, t: performance.now(), moved: false };
}
function move(event) {
	if (!drag || event.pointerId !== drag.id) return;
	let delta = event.clientX - drag.x;
	if (!drag.moved) {
		if (Math.abs(delta) < 6) return;
		drag.moved = true;
		dragging.value = true;
		stage.value?.setPointerCapture(event.pointerId);
	}
	// รูปแรก/สุดท้ายลากต่อไม่ได้ = แรงต้าน
	const edge = (props.index === 0 && delta > 0) || (props.index === props.images.length - 1 && delta < 0);
	dx.value = edge ? delta / 3 : delta;
}
function up(event) {
	if (!drag || event.pointerId !== drag.id) return;
	const { moved, t } = drag;
	const delta = dx.value;
	drag = null;
	if (!moved) return;
	dragging.value = false;
	dx.value = 0;
	const width = stage.value?.clientWidth || 1;
	const fast = Math.abs(delta) / Math.max(performance.now() - t, 1) > 0.5;
	if (Math.abs(delta) > width / 5 || (fast && Math.abs(delta) > 24)) go(delta < 0 ? 1 : -1);
	// ลากแล้วปล่อยไม่นับเป็นการแตะ (ไม่ขยายรูป)
	suppress = true;
	setTimeout(() => (suppress = false), 0);
}
let suppress = false;
function tap(i) {
	if (suppress || i !== props.index) return;
	zoom.value = !zoom.value;
}

function on_key(event) {
	if (event.key === "Escape") emit("close");
	else if (event.key === "ArrowLeft") go(-1);
	else if (event.key === "ArrowRight") go(1);
}

// แถบรูปย่อเลื่อนให้รูปปัจจุบันอยู่กลาง
watch(
	() => [props.open, props.index],
	async () => {
		if (!props.open) return;
		await nextTick();
		strip.value?.children[props.index]?.scrollIntoView({ inline: "center", block: "nearest", behavior: "smooth" });
	}
);
watch(
	() => props.open,
	(open) => {
		zoom.value = false;
		dx.value = 0;
		dragging.value = false;
		window[open ? "addEventListener" : "removeEventListener"]("keydown", on_key);
	},
	{ immediate: true }
);
onBeforeUnmount(() => window.removeEventListener("keydown", on_key));
</script>
