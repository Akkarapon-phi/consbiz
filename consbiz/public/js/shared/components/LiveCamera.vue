<!-- ถ่ายรูปสดจากกล้อง (getUserMedia) เลือกไฟล์จากเครื่องไม่ได้ ใช้กับเซลฟี่ลงเวลา
     ภาพตัวอย่างกลับซ้าย-ขวาแบบกระจก แต่รูปที่ได้ไม่กลับ ย่อเหลือด้านยาว max px เป็น JPEG (quality)
     emit("capture", dataURL) ปิดแล้วหยุดกล้องทันที (ไฟกล้องดับ) ต้องเป็น HTTPS หรือ localhost -->
<template>
	<Teleport to="body">
		<Transition name="ss-backdrop">
			<div v-if="open" class="ss-camera" role="dialog" aria-modal="true" :aria-label="title">
				<div class="ss-camera-head">
					<b>{{ title }}</b>
					<button type="button" class="ss-icon-btn" aria-label="ปิด" @click="$emit('close')">
						<Icon name="x" />
					</button>
				</div>
				<div class="ss-camera-view">
					<video
						v-show="ready"
						ref="video"
						class="ss-camera-video"
						:class="{ 'is-mirror': facing === 'user' }"
						autoplay
						playsinline
						muted
					></video>
					<div v-if="!ready" class="ss-camera-note">
						<template v-if="error">
							<Icon name="camera" :size="32" />
							<span>{{ error }}</span>
							<button type="button" class="ss-btn ss-btn--soft" @click="start">ลองอีกครั้ง</button>
						</template>
						<span v-else class="ss-spinner"></span>
					</div>
				</div>
				<div class="ss-camera-foot">
					<span></span>
					<button
						type="button"
						class="ss-camera-shutter"
						aria-label="ถ่ายรูป"
						:disabled="!ready"
						@click="take"
					></button>
					<button
						v-if="can_switch"
						type="button"
						class="ss-icon-btn ss-camera-switch"
						aria-label="สลับกล้อง"
						@click="switch_camera"
					>
						<Icon name="refresh" :size="22" />
					</button>
					<span v-else></span>
				</div>
			</div>
		</Transition>
	</Teleport>
</template>

<script setup>
import { watch } from "vue";
import Icon from "./Icon.vue";
import { use_camera } from "../camera.js";

const props = defineProps({
	open: Boolean,
	title: { type: String, default: "ถ่ายรูป" },
	// user = กล้องหน้า, environment = กล้องหลัง
	facing_mode: { type: String, default: "user" },
	max: { type: Number, default: 480 },
	quality: { type: Number, default: 0.6 },
});
const emit = defineEmits(["capture", "close"]);

const { video, ready, error, facing, can_switch, start, stop, switch_camera, capture } = use_camera({
	is_open: () => props.open,
	facing_mode: props.facing_mode,
	max: props.max,
	quality: props.quality,
});
function take() {
	const photo = capture();
	if (photo) emit("capture", photo);
}

watch(
	() => props.open,
	(open) => {
		if (open) {
			facing.value = props.facing_mode;
			start();
		} else stop();
	},
	{ immediate: true }
);
</script>
