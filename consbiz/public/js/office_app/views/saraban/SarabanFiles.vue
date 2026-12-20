<!-- ไฟล์แนบของหนังสือเข้า/ออก (ตกลง 2026-12-19): แนบไว้ตรวจสอบระหว่างดำเนินการ แสดงไฟล์ที่เลือกในหน้าเลย (ไม่ต้องกดดู)
     PDF = iframe ของเบราว์เซอร์ (แอปออฟฟิศเป็นจอใหญ่) รูป = img, "เต็มจอ" = PdfViewer / ImageViewer, ชนิดอื่น = ดาวน์โหลด
     บันทึก "เสร็จสิ้น" แล้ว server ลบไฟล์ทั้งหมด (saraban.complete) แนบ/ลบ = ผู้มีสิทธิ์เขียน (upload_file / remove_file) -->
<template>
	<section class="ss-doc-card sb-files" aria-label="ไฟล์แนบสำหรับตรวจสอบ">
		<div class="ss-act-head">
			<h2 class="ss-doc-card-title"><Icon name="link" :size="18" /> ไฟล์แนบสำหรับตรวจสอบ</h2>
			<label v-if="canAttach" class="ss-btn ss-btn--soft ss-btn--sm" :class="{ 'is-disabled': busy }">
				<span v-if="busy" class="ss-spinner"></span>
				<Icon v-else name="plus" :size="14" :stroke="2.6" />
				แนบไฟล์
				<input type="file" multiple class="sb-files-input" :disabled="busy" @change="add" />
			</label>
		</div>

		<p v-if="done" class="ss-act-muted">ดำเนินการเสร็จสิ้นแล้ว ไฟล์แนบถูกลบตามขั้นตอน</p>
		<p v-else-if="!files.length" class="ss-act-muted">
			ยังไม่มีไฟล์ แนบสำเนาไว้ตรวจสอบระหว่างดำเนินการ ไฟล์จะถูกลบเมื่อบันทึกว่าเสร็จสิ้น
		</p>
		<template v-else>
			<div class="sb-files-tabs" role="tablist">
				<div
					v-for="f in files"
					:key="f.name"
					class="sb-files-tab"
					:class="{ 'is-active': f.name === current?.name }"
				>
					<button
						type="button"
						role="tab"
						:aria-selected="f.name === current?.name"
						:title="f.file_name"
						@click="selected = f.name"
					>
						<Icon name="file" :size="14" />
						<span>{{ f.file_name }}</span>
						<small v-if="f.file_size">{{ size(f.file_size) }}</small>
					</button>
					<button
						v-if="canAttach"
						type="button"
						class="ss-icon-btn ss-icon-btn--sm"
						:aria-label="`ลบไฟล์ ${f.file_name}`"
						:disabled="busy"
						@click="remove(f)"
					>
						<Icon name="x" :size="13" :stroke="2.6" />
					</button>
				</div>
			</div>

			<div v-if="current" class="sb-files-preview">
				<iframe v-if="type === 'pdf'" :key="current.name" :src="`${current.file_url}#view=FitH&toolbar=0&navpanes=0`" :title="current.file_name"></iframe>
				<img
					v-else-if="type === 'image'"
					:src="current.file_url"
					:alt="current.file_name"
					class="sb-files-zoom"
					@click="full = true"
				/>
				<div v-else class="sb-files-none">
					<Icon name="file" :size="28" />
					<p>ไฟล์ชนิดนี้แสดงในหน้าไม่ได้</p>
				</div>
				<button v-if="type !== 'other'" type="button" class="ss-btn ss-btn--soft ss-btn--sm sb-files-open" @click="full = true">
					<Icon name="maximize" :size="14" /> เต็มจอ
				</button>
				<a v-else class="ss-btn ss-btn--soft ss-btn--sm sb-files-open" :href="current.file_url" :download="current.file_name">
					<Icon name="download" :size="14" /> ดาวน์โหลด
				</a>
			</div>
		</template>

		<PdfViewer
			:open="full && type === 'pdf'"
			:url="current?.file_url"
			:name="name"
			:title="current?.file_name"
			:file_name="current?.file_name"
			@close="full = false"
		/>
		<ImageViewer
			:open="full && type === 'image'"
			:images="current ? [{ image: current.file_url, caption: current.file_name }] : []"
			@close="full = false"
		/>
	</section>
</template>

<script setup>
import { computed, ref } from "vue";
import Icon from "../../../shared/components/Icon.vue";
import ImageViewer from "../../../shared/components/ImageViewer.vue";
import PdfViewer from "../../../shared/components/PdfViewer.vue";
import { ask, post, show_error, toast, upload } from "../../../shared/api.js";
import { API, SARABAN_KINDS } from "./kinds.js";

const props = defineProps({
	kind: String,
	name: String,
	files: { type: Array, default: () => [] },
	canAttach: Boolean,
	done: Boolean,
});
const emit = defineEmits(["reload", "updated"]);

const busy = ref(false);
const full = ref(false);
const selected = ref(null);
const current = computed(() => props.files.find((f) => f.name === selected.value) || props.files[0]);

const IMAGE = /\.(png|jpe?g|gif|webp|bmp|svg)$/i;
const type = computed(() => {
	const url = current.value?.file_url || "";
	if (/\.pdf$/i.test(url)) return "pdf";
	if (IMAGE.test(url)) return "image";
	return "other";
});

function size(bytes) {
	if (bytes >= 1048576) return `${(bytes / 1048576).toFixed(1)} MB`;
	return `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

async function add(event) {
	const list = [...(event.target.files || [])];
	event.target.value = "";
	if (!list.length) return;
	busy.value = true;
	try {
		let last = null;
		for (const file of list) last = await upload(file, { doctype: SARABAN_KINDS[props.kind].doctype, docname: props.name });
		selected.value = last?.name || null;
		toast(`แนบไฟล์แล้ว ${list.length} ไฟล์`, "success");
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
		emit("reload");
	}
}

async function remove(f) {
	if (!(await ask(f.file_name, { title: "ลบไฟล์แนบ?", ok: "ลบ", danger: true }))) return;
	busy.value = true;
	try {
		emit("updated", await post(`${API}.remove_file`, { kind: props.kind, name: props.name, file: f.name }));
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
	}
}
</script>

<style scoped>
.sb-files-input {
	display: none;
}
.sb-files .is-disabled {
	pointer-events: none;
	opacity: 0.6;
}
.sb-files-tabs {
	display: flex;
	flex-wrap: wrap;
	gap: 6px;
	margin-bottom: 10px;
}
.sb-files-tab {
	display: inline-flex;
	align-items: center;
	max-width: 100%;
	border-radius: var(--ss-radius-sm);
	background: var(--ss-surface-2);
	outline: 1px solid transparent;
}
.sb-files-tab.is-active {
	background: var(--ss-brand-soft, var(--ss-surface-2));
	outline-color: var(--ss-brand);
}
.sb-files-tab > button:first-child {
	display: inline-flex;
	align-items: center;
	gap: 6px;
	min-width: 0;
	padding: 5px 10px;
	border: 0;
	background: none;
	color: var(--ss-text);
	font: inherit;
	font-size: var(--ss-fs-sm);
	cursor: pointer;
}
.sb-files-tab span {
	max-width: 260px;
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}
.sb-files-tab small {
	color: var(--ss-muted);
}
.sb-files-preview {
	position: relative;
	/* กระดาษ A4 แนวตั้ง (210x297 = 1:1.414) กว้างไม่เกิน 794px (A4 ที่ 96 dpi) อยู่กลางการ์ด */
	width: min(100%, 794px);
	aspect-ratio: 210 / 297;
	margin-inline: auto;
	border-radius: var(--ss-radius-sm);
	background: var(--ss-surface-2);
	overflow: hidden;
}
.sb-files-preview iframe {
	display: block;
	width: 100%;
	height: 100%;
	border: 0;
}
.sb-files-preview img {
	display: block;
	width: 100%;
	height: 100%;
	object-fit: contain;
}
.sb-files-zoom {
	cursor: zoom-in;
}
.sb-files-none {
	display: grid;
	place-content: center;
	justify-items: center;
	gap: 8px;
	height: 100%;
	color: var(--ss-muted);
}
.sb-files-none p {
	margin: 0;
}
.sb-files-open {
	position: absolute;
	right: 12px;
	bottom: 12px;
	box-shadow: var(--ss-shadow-md);
}
</style>
