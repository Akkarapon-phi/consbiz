<template>
	<section class="ss-act-block">
		<div class="ss-act-head">
			<h3>
				<Icon v-if="icon" :name="icon" :size="17" />
				{{ title }} <span v-if="files.length" class="ss-count">{{ files.length }}</span>
			</h3>
			<label
				v-if="can_attach"
				class="ss-link ss-act-upload"
				:class="{ 'is-busy': uploading }"
			>
				<input
					type="file"
					multiple
					:disabled="uploading"
					aria-label="แนบไฟล์"
					@change="attach"
				/>
				<span v-if="uploading" class="ss-spinner ss-spinner--sm"></span>
				<template v-else>+ แนบไฟล์</template>
			</label>
		</div>
		<ul v-if="files.length" class="ss-act-files">
			<li v-for="f in files" :key="f.name">
				<Icon
					:name="
						/\.(png|jpe?g|gif|webp|heic)$/i.test(f.file_name || '') ? 'camera' : 'file'
					"
					:size="16"
				/>
				<a :href="f.file_url" target="_blank" rel="noopener" :title="f.file_name">{{
					f.file_name
				}}</a>
				<small>{{ size(f.file_size) }}</small>
				<button
					v-if="remove"
					type="button"
					class="ss-icon-btn ss-icon-btn--sm"
					:aria-label="`เอา ${f.file_name} ออก`"
					title="เอาออก"
					:disabled="removing"
					@click="remove_file(f)"
				>
					<Icon name="x" :size="14" />
				</button>
			</li>
		</ul>
		<p v-else class="ss-act-muted">ยังไม่มีไฟล์แนบ</p>
	</section>
</template>

<script setup>
import { ref } from "vue";
import Icon from "../components/Icon.vue";
import { ask, show_error, toast, upload } from "../api.js";

const props = defineProps({
	title: { type: String, default: "ไฟล์แนบ" },
	icon: String,
	doctype: String,
	name: String,
	files: Array,
	can_attach: Boolean,
	remove: Function,
});
const emit = defineEmits(["changed"]);
const uploading = ref(false);
const removing = ref(false);

async function attach(event) {
	const files = [...event.target.files];
	event.target.value = "";
	if (!files.length) return;
	const target = { doctype: props.doctype, docname: props.name };
	let uploaded = 0;
	uploading.value = true;
	try {
		for (const file of files) {
			await upload(file, target);
			uploaded++;
		}
		toast(`แนบ ${uploaded} ไฟล์แล้ว`, "success");
	} catch (error) {
		show_error(error);
	} finally {
		uploading.value = false;
		if (uploaded) emit("changed");
	}
}

async function remove_file(file) {
	if (!(await ask(file.file_name, { title: "เอาไฟล์ออกจากเอกสาร?", ok: "เอาออก", danger: true }))) return;
	removing.value = true;
	try {
		await props.remove(file.name);
		emit("changed");
	} catch (error) {
		show_error(error);
	} finally {
		removing.value = false;
	}
}

function size(bytes) {
	const n = Number(bytes) || 0;
	if (n >= 1048576) return `${(n / 1048576).toFixed(1)} MB`;
	if (n >= 1024) return `${Math.round(n / 1024)} KB`;
	return n ? `${n} B` : "";
}
</script>
