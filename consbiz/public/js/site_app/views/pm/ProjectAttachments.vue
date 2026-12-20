<template>
	<section class="ss-doc-card pm-documents" aria-label="เอกสารแนบ">
		<header class="pm-documents-head">
			<h2 class="ss-doc-card-title"><Icon name="file" :size="17" /> เอกสารแนบ</h2>
			<button
				v-if="canEdit"
				type="button"
				class="ss-btn ss-btn--primary"
				:disabled="busy || !!editor"
				@click="open_editor()"
			>
				<Icon name="plus" :size="16" /> เพิ่มเอกสาร
			</button>
		</header>

		<form v-if="editor" class="pm-document-form" @submit.prevent="save">
			<label>
				<span>ชื่อเอกสาร</span>
				<input
					ref="title_input"
					v-model.trim="editor.title"
					class="ss-input"
					maxlength="140"
					required
				/>
			</label>
			<label v-if="!editor.name">
				<span>ไฟล์แนบ</span>
				<input ref="file_input" class="ss-input" type="file" required />
			</label>
			<div class="pm-document-actions">
				<button
					type="button"
					class="ss-btn ss-btn--soft"
					:disabled="busy"
					@click="editor = null"
				>
					ยกเลิก
				</button>
				<button
					type="submit"
					class="ss-btn ss-btn--primary"
					:disabled="busy || !editor.title"
				>
					{{ busy ? "กำลังบันทึก…" : "บันทึกเอกสาร" }}
				</button>
			</div>
		</form>

		<ul v-if="files.length" class="pm-document-list">
			<li v-for="file in files" :key="file.name" class="pm-document-row">
				<dl class="ss-doc-fields pm-document-fields">
					<div>
						<dt>ชื่อเอกสาร</dt>
						<dd>{{ file.title }}</dd>
					</div>
					<div>
						<dt>ไฟล์</dt>
						<dd>
							<a
								v-if="file_link(file)"
								class="ss-link"
								:href="file_link(file)"
								target="_blank"
								rel="noopener"
							>
								{{ file.file_name }}
							</a>
							<span v-else>{{ file.file_name }}</span>
							<a
								v-if="
									file.file_url?.startsWith('/private/files/') ||
									file.file_url?.startsWith('/files/')
								"
								class="ss-link pm-document-download"
								:href="file_link(file)"
								:download="file.file_name"
								:aria-label="`ดาวน์โหลด ${file.file_name}`"
								>ดาวน์โหลด</a
							>
						</dd>
					</div>
					<div>
						<dt>ผู้แนบ</dt>
						<dd>{{ file.uploaded_by || "—" }}</dd>
					</div>
					<div>
						<dt>วันที่</dt>
						<dd>
							{{ thai_date(file.creation?.slice(0, 10), { year: "full" }) || "—" }}
						</dd>
					</div>
				</dl>
				<div v-if="canEdit" class="pm-document-actions">
					<button
						type="button"
						class="ss-btn ss-btn--soft"
						:aria-label="`แก้ชื่อ ${file.title}`"
						:disabled="busy || !!editor"
						@click="open_editor(file)"
					>
						แก้ชื่อ
					</button>
					<button
						type="button"
						class="ss-btn ss-btn--ghost-danger"
						:aria-label="`ลบ ${file.title}`"
						:disabled="busy || !!editor"
						@click="remove(file)"
					>
						ลบ
					</button>
				</div>
			</li>
		</ul>
		<p v-else-if="!editor" class="ss-act-muted">ยังไม่มีเอกสารแนบ</p>
	</section>
</template>

<script setup>
import { nextTick, ref } from "vue";
import Icon from "../../../shared/components/Icon.vue";
import { ask, post, show_error, thai_date, toast } from "../../../shared/api.js";

const props = defineProps({ project: String, files: Array, canEdit: Boolean });
const emit = defineEmits(["changed"]);
const endpoint = "consbiz.project_info.";
const busy = ref(false);
const editor = ref(null);
const title_input = ref(null);
const file_input = ref(null);

function file_link(file) {
	const url = file.file_url || "";
	if (/^\/(?!\/)/.test(url)) {
		const link = new URL(url, window.location.origin);
		if (link.origin !== window.location.origin) return "";
		link.searchParams.set("fid", file.name);
		return link.href;
	}
	return /^https?:\/\//i.test(url) ? url : "";
}

async function open_editor(file) {
	editor.value = { name: file?.name, title: file?.title || "" };
	await nextTick();
	title_input.value?.focus();
}

async function save() {
	if (busy.value || !editor.value?.title) return;
	busy.value = true;
	try {
		const { name, title } = editor.value;
		let files;
		if (name) {
			files = await post(endpoint + "rename_project_attachment", {
				project: props.project,
				file: name,
				title,
			});
		} else {
			const file = file_input.value?.files[0];
			if (!file) return;
			const form = new FormData();
			form.append("file", file);
			form.append("is_private", "1");
			form.append("doctype", "Project");
			form.append("docname", props.project);
			form.append("method", endpoint + "upload_project_attachment");
			form.append("title", title);
			files = await post("frappe.handler.upload_file", form);
		}
		emit("changed", files);
		editor.value = null;
		toast("บันทึกเอกสารแล้ว", "success");
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
	}
}

async function remove(file) {
	if (busy.value || !(await ask(file.title, { title: "ลบเอกสาร?", ok: "ลบ", danger: true }))) return;
	busy.value = true;
	try {
		const files = await post(endpoint + "remove_project_attachment", {
			project: props.project,
			file: file.name,
		});
		emit("changed", files);
		toast("ลบเอกสารแล้ว", "success");
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
	}
}
</script>

<style scoped>
.pm-documents-head,
.pm-document-actions {
	display: flex;
	flex-wrap: wrap;
	align-items: center;
	gap: 8px;
}
.pm-documents-head {
	justify-content: space-between;
	margin-bottom: 12px;
}
.pm-documents-head .ss-doc-card-title {
	margin: 0;
}
.pm-document-form,
.pm-document-list {
	border-top: 1px solid var(--ss-border);
}
.pm-document-form {
	display: grid;
	gap: 12px;
	padding: 12px 0;
}
.pm-document-form label {
	display: grid;
	min-width: 0;
	gap: 3px;
	font-size: var(--ss-fs-sm);
	color: var(--ss-muted);
}
.pm-document-form .ss-input {
	min-width: 0;
	width: 100%;
}
.pm-document-list {
	list-style: none;
	margin: 0;
	padding: 0;
}
.pm-document-row {
	display: grid;
	align-items: center;
	gap: 12px;
	padding: 12px 0;
}
.pm-document-row + .pm-document-row {
	border-top: 1px solid var(--ss-border);
}
.pm-document-row:last-child {
	padding-bottom: 0;
}
.pm-document-download {
	display: block;
	width: fit-content;
	font-size: var(--ss-fs-sm);
}
@container (min-width: 680px) {
	.pm-document-form {
		grid-template-columns: repeat(2, minmax(0, 1fr));
	}
	.pm-document-form .pm-document-actions {
		grid-column: 1 / -1;
	}
	.pm-document-row {
		grid-template-columns: minmax(0, 1fr) auto;
	}
	.pm-documents .pm-document-fields {
		grid-template-columns: minmax(0, 1.3fr) minmax(0, 1.3fr) repeat(2, minmax(0, 1fr));
	}
}
@media (max-width: 767px) {
	.pm-documents .ss-btn {
		min-height: 44px;
	}
}
</style>
