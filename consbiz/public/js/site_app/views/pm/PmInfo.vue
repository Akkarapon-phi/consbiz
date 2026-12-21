<template>
	<div class="ss-purchase-page ss-pm-info">
		<TopBar title="ข้อมูลโครงการ" />
		<div class="ss-content ss-purchase-content">
			<div v-if="info" class="ss-doc-frame">
				<div ref="doc_stick" class="ss-doc-stick" :class="{ 'is-stuck': purchase_stuck }">
					<FormHead
						:model-value="active"
						:tabs="tabs"
						:actions="actions"
						:busy="busy"
						@update:model-value="select_tab"
					/>
				</div>

				<div class="ss-purchase-paper">
					<div class="ss-pm-info-cards" role="tabpanel" :aria-label="current_tab.label">
						<ProjectAttachments
							v-show="active === 'attachments'"
							:project="project"
							:files="info.files"
							:can-edit="info.can_edit.attachments"
							@changed="info.files = $event"
						/>
						<section
							v-for="group in current_tab.groups"
							:key="group"
							class="ss-doc-card"
							:aria-label="cards[group].label"
						>
							<h2 class="ss-doc-card-title">
								<Icon :name="cards[group].icon" :size="17" />
								{{ cards[group].label }}
							</h2>
							<p v-if="group === 'users'" class="ss-pm-users">
								{{
									info.groups.users[0]?.value.join(", ") ||
									"ยังไม่มีผู้ใช้ในโครงการ"
								}}
							</p>
							<p v-else-if="!info.groups[group].length" class="ss-act-muted">
								{{ cards[group].empty }}
							</p>
							<dl
								v-else
								class="ss-doc-fields"
								:class="{ 'is-edit': editing }"
								:inert="busy || undefined"
							>
								<template v-for="field in info.groups[group]" :key="key_of(field)">
									<div
										v-if="editing && field.editable"
										class="ss-pm-edit-field"
										:class="{ 'is-wide': is_wide(field) }"
									>
										<dt>{{ field.label }}</dt>
										<dd>
											<ComboBox
												v-if="field.type === 'Link'"
												v-model="draft[key_of(field)]"
												:input_label="field.label"
												:remote_fn="(txt) => search_link(field, txt)"
												clearable
											/>
											<DateInput
												v-else-if="field.type === 'Date'"
												v-model="draft[key_of(field)]"
												:label="field.label"
												clearable
											/>
											<SelectBox
												v-else-if="
													['Select', 'Check'].includes(field.type)
												"
												v-model="draft[key_of(field)]"
												:options="options(field)"
												:label="field.label"
											/>
											<RichEditor
												v-else-if="field.type === 'Text Editor'"
												v-model="draft[key_of(field)]"
												:label="field.label"
											/>
											<MoneyInput
												v-else-if="field.type === 'Currency'"
												v-model="draft[key_of(field)]"
												class="ss-input"
												:aria-label="field.label"
											/>
											<input
												v-else
												v-model="draft[key_of(field)]"
												class="ss-input"
												:aria-label="field.label"
												:placeholder="
													field.fieldname === 'custom_map'
														? 'URL หรือ ละติจูด, ลองจิจูด'
														: field.fallback
												"
												:type="is_numeric(field) ? 'number' : 'text'"
												:step="is_numeric(field) ? 'any' : undefined"
											/>
										</dd>
									</div>
									<PurchaseField
										v-else
										:class="{ 'is-wide': is_wide(field) }"
										:label="field.label"
										:value="display_value(field)"
										:fieldtype="field.type"
									>
										<template
											v-if="
												field.type === 'Text Editor' &&
												html_text(field.value)
											"
											#default
										>
											<RichText :html="field.value" />
										</template>
										<template
											v-else-if="
												field.fieldname === 'custom_map' &&
												map_url(field.value)
											"
											#default
										>
											<a
												class="ss-link ss-pm-map"
												:href="map_url(field.value)"
												target="_blank"
												rel="noopener"
											>
												เปิดแผนที่ <Icon name="external" :size="14" />
											</a>
										</template>
									</PurchaseField>
								</template>
							</dl>
						</section>
					</div>
				</div>
			</div>
			<Empty v-else-if="failed" icon="info" title="เปิดข้อมูลโครงการไม่ได้">
				<button type="button" class="ss-btn ss-btn--soft" @click="load()">ลองใหม่</button>
			</Empty>
			<Skeleton v-else :rows="4" />
		</div>
	</div>
</template>

<script setup>
import { computed, inject, onMounted, ref } from "vue";
import ComboBox from "../../../shared/components/ComboBox.vue";
import DateInput from "../../../shared/components/DateInput.vue";
import Empty from "../../../shared/components/Empty.vue";
import FormHead from "../../../shared/components/FormHead.vue";
import Icon from "../../../shared/components/Icon.vue";
import MoneyInput from "../../../shared/components/MoneyInput.vue";
import RichEditor from "../../../shared/components/RichEditor.vue";
import RichText from "../../../shared/components/RichText.vue";
import SelectBox from "../../../shared/components/SelectBox.vue";
import Skeleton from "../../../shared/components/Skeleton.vue";
import TopBar from "../../../shared/components/TopBar.vue";
import PurchaseField from "../../../shared/docs/PurchaseField.vue";
import { use_purchase_sticky } from "../../../shared/docs/purchase_view.js";
import ProjectAttachments from "./ProjectAttachments.vue";
import {
	call,
	html_text,
	money,
	num,
	post,
	sanitize_html,
	show_error,
	state,
	toast,
} from "../../../shared/api.js";

const tabs = [
	{ value: "details", label: "รายละเอียด", groups: ["general", "contract", "team", "location"] },
	{ value: "attachments", label: "เอกสารแนบ", groups: [] },
	{ value: "settings", label: "ตั้งค่า", groups: ["settings", "users"] },
];
const cards = {
	general: { label: "ข้อมูลทั่วไป", icon: "building" },
	contract: { label: "สัญญา", icon: "file", empty: "ยังไม่มีข้อมูลสัญญาที่แสดงได้" },
	location: { label: "สถานที่", icon: "pin", empty: "ยังไม่มีข้อมูลสถานที่ที่แสดงได้" },
	team: { label: "ทีมงาน", icon: "users", empty: "ยังไม่มีข้อมูลทีมงานที่แสดงได้" },
	settings: { label: "ตั้งค่า", icon: "sliders" },
	users: { label: "ผู้ใช้ในโครงการ", icon: "users" },
};
const labels = {
	status: {
		Open: "ดำเนินการ",
		"On hold": "พักไว้",
		Completed: "เสร็จสิ้น",
		Cancelled: "ยกเลิก",
	},
	custom_issue_priority: {
		"Employer First": "ของผู้ว่าจ้างก่อน",
		"Company First": "ของบริษัทก่อน",
	},
};
const wide_fields = [
	"project_name",
	"notes",
	"custom_map",
	"revised_finish_date",
	"address_line_1",
];
const endpoint = "consbiz.project_info.";
const project = state.project?.name;
const info = ref(null);
const failed = ref(false);
const active = ref(tabs[0].value);
const current_tab = computed(() => tabs.find((tab) => tab.value === active.value));
const editing = ref(false);
const draft = ref({});
const busy = ref(false);
const reload_summary = inject("reload_summary");
const { doc_stick, purchase_stuck } = use_purchase_sticky(true);

const key_of = (field) => `${field.doctype || ""}.${field.fieldname}`;
const is_wide = (field) => wide_fields.includes(field.fieldname);
const is_numeric = (field) => ["Percent", "Int", "Float"].includes(field.type);
const field_label = (field, value) => labels[field.fieldname]?.[value] ?? value;
const editable_fields = computed(() =>
	Object.values(info.value.groups)
		.flat()
		.filter((field) => field.editable)
);
const changes = computed(() => {
	const by_doctype = {};
	for (const field of editable_fields.value) {
		const value = draft.value[key_of(field)];
		const previous = field.type === "Text Editor" ? sanitize_html(field.value) : field.value;
		if (String(value ?? "") === String(previous ?? "")) continue;
		(by_doctype[field.doctype] ??= {})[field.fieldname] = value === "" ? null : value;
	}
	return by_doctype;
});
const actions = computed(() => {
	if (active.value === "attachments") return [];
	if (editing.value) {
		return [
			{
				key: "cancel",
				label: "ยกเลิก",
				icon: "ban",
				tone: "soft",
				disabled: busy.value,
				onClick: cancel,
			},
			{
				key: "save",
				label: "บันทึก",
				icon: "save",
				tone: "primary",
				disabled: !Object.keys(changes.value).length,
				onClick: save,
			},
		];
	}
	return current_tab.value.groups.some((group) => info.value.can_edit[group])
		? [{ key: "edit", label: "แก้ไข", icon: "pen", tone: "primary", onClick: edit }]
		: [];
});

function select_tab(value) {
	if (value === active.value) return;
	active.value = value;
	window.scrollTo(0, 0);
}

function options(field) {
	if (field.type === "Check")
		return [
			{ value: 1, label: "ใช่" },
			{ value: 0, label: "ไม่ใช่" },
		];
	return field.options.map((value) => ({
		value,
		label: value ? field_label(field, value) : "—",
	}));
}

function display_value(field) {
	const value = field.value;
	if (field.fallback && !value) return field.fallback;
	if (field.type === "Check") return value ? "ใช่" : "ไม่ใช่";
	if (value == null || value === "") return "";
	if (field.type === "Currency")
		return [money(value), info.value.currency].filter(Boolean).join(" ");
	if (field.type === "Percent") return `${num(value)}%`;
	if (field.fieldname === "duration") return `${num(value)} วัน`;
	if (field.type === "Text Editor") return html_text(value);
	return field_label(field, value);
}

function map_url(value) {
	const text = value?.trim() || "";
	if (/^-?\d+(\.\d+)?\s*,\s*-?\d+(\.\d+)?$/.test(text)) {
		return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(text)}`;
	}
	return /^https?:\/\//i.test(text) ? text : "";
}

async function search_link(field, txt) {
	const filters =
		field.fieldname === "cost_center"
			? { company: state.project.company, is_group: 0, disabled: 0 }
			: undefined;
	try {
		const rows = await call("frappe.desk.search.search_link", {
			doctype: field.target,
			txt,
			filters,
			reference_doctype: field.doctype,
			link_fieldname: field.fieldname,
		});
		return rows.map((row) => ({ ...row, label: row.label || row.value }));
	} catch (error) {
		show_error(error);
		return [];
	}
}

async function load() {
	try {
		failed.value = false;
		info.value = await call(endpoint + "get_project_info", { project });
	} catch (error) {
		failed.value = true;
		show_error(error);
	}
}

function edit() {
	draft.value = Object.fromEntries(
		editable_fields.value.map((field) => [
			key_of(field),
			field.type === "Text Editor" ? sanitize_html(field.value) : field.value,
		])
	);
	editing.value = true;
}

function cancel() {
	editing.value = false;
	draft.value = {};
}

async function save() {
	if (busy.value || !Object.keys(changes.value).length) return;
	busy.value = true;
	try {
		const saved = await post(endpoint + "save_project_info", {
			project,
			changes: changes.value,
			modified: info.value.modified,
		});
		info.value = saved;
		cancel();
		toast("บันทึกข้อมูลโครงการแล้ว", "success");
		if (state.project?.name === project) {
			state.project.project_name = saved.groups.general.find(
				(field) => field.fieldname === "project_name"
			).value;
			reload_summary?.("pm");
		}
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
	}
}

onMounted(load);
</script>

<style scoped>
.ss-pm-info {
	min-height: calc(100dvh - var(--ss-head-h));
}
.ss-pm-info-cards {
	display: grid;
	align-items: start;
	grid-template-columns: minmax(0, 1fr);
	gap: 12px;
}
/* จอกว้าง: การ์ดเรียง 2 คอลัมน์ (ข้อมูลทั่วไป | สัญญา, ทีมงาน | สถานที่) เอกสารแนบเต็มแถว */
@media (min-width: 1024px) {
	.ss-pm-info-cards {
		grid-template-columns: repeat(2, minmax(0, 1fr));
	}
	.ss-pm-info-cards > .pm-documents {
		grid-column: 1 / -1;
	}
}
.ss-pm-info .ss-doc-card {
	padding: 16px;
}
.ss-pm-info .ss-doc-fields.is-edit {
	align-items: start;
}
.ss-pm-info .ss-doc-fields > div {
	min-width: 0;
}
.ss-pm-edit-field dd :is(.ss-input, .ss-select--field, .ss-date) {
	width: 100%;
}
.ss-pm-map {
	display: inline-flex;
	align-items: center;
	gap: 4px;
}
.ss-pm-users {
	margin: 0;
	overflow-wrap: anywhere;
}
@media (max-width: 359px) {
	.ss-pm-info .ss-doc-fields {
		grid-template-columns: minmax(0, 1fr);
	}
}
</style>
