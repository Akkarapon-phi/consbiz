<script setup>
// รูปถ่ายของรายงานประจำวัน: แถวรูปย่อ + ปุ่มเพิ่ม/ลบ ใช้ทั้งรูปของงานแต่ละรายการ (wbs) และรูปรวมของวัน (wbs ว่าง)
// photos = ตาราง photos ทั้งหมดของรายงาน ({ image, wbs, caption }) แสดงเฉพาะแถวที่ wbs ตรงกัน อัปโหลดแล้วต่อท้าย photos ทันที
import { computed, ref } from "vue";
import Icon from "./Icon.vue";
import ImageViewer from "./ImageViewer.vue";
import { show_error, upload } from "../api.js";

const props = defineProps({
	photos: { type: Array, required: true },
	wbs: { type: String, default: "" },
	// รูปของงานย่อย (SubWorks.vue): detail = key ของงานย่อย ("" = รูปทั่วไปของงาน ไม่ส่ง = ทุกรูปของ wbs)
	detail: { type: String, default: undefined },
	label: { type: String, default: "เพิ่มรูป" },
	max: { type: Number, default: 12 },
});
const mine = computed(() =>
	props.photos.filter(
		(p) => (p.wbs || "") === props.wbs && (props.detail === undefined || (p.detail_key || "") === props.detail)
	)
);
const busy = ref(false);
const viewing = ref(-1); // ลำดับรูปที่เปิดดูเต็มจอ (-1 = ปิด)

async function add(event) {
	const files = [...event.target.files].slice(0, Math.max(props.max - mine.value.length, 0));
	event.target.value = "";
	if (!files.length) return;
	busy.value = true;
	try {
		for (const file of files) {
			const saved = await upload(file);
			props.photos.push({
				image: saved.file_url,
				wbs: props.wbs || null,
				detail_key: props.detail || null,
				caption: "",
			});
		}
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
	}
}
const remove = (photo) => props.photos.splice(props.photos.indexOf(photo), 1);
</script>

<template>
	<div class="ss-photostrip">
		<div v-for="p in mine" :key="p.image" class="ss-photostrip-item">
			<a :href="p.image" @click.prevent="viewing = mine.indexOf(p)"><img :src="p.image" alt="รูปถ่ายหน้างาน" loading="lazy" /></a>
			<button type="button" class="ss-photostrip-del" aria-label="ลบรูป" title="ลบรูป" @click="remove(p)">
				<Icon name="x" :size="12" :stroke="2.6" />
			</button>
		</div>
		<ImageViewer
			:open="viewing >= 0"
			:images="mine"
			v-model:index="viewing"
			@close="viewing = -1"
		/>
		<label v-if="mine.length < max" class="ss-photostrip-add" :class="{ 'is-busy': busy }" :title="label">
			<Icon name="camera" :size="18" />
			<span>{{ busy ? "กำลังอัปโหลด..." : label }}</span>
			<input type="file" accept="image/*" multiple hidden :disabled="busy" @change="add" />
		</label>
	</div>
</template>
