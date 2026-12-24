<!-- มอบหมายงาน / แก้งาน: ชื่อ โครงการ ผู้รับผิดชอบ (หลายคน คนแรก = หลัก) บังคับ ที่เหลือไม่บังคับ -->
<template>
	<div>
		<TopBar :title="is_new ? 'มอบหมายงาน' : 'แก้งาน'" :back_to="'todo'" />
		<div class="ss-content td-page">
			<FormHead model-value="main" :tabs="[{ value: 'main', label: 'งาน' }]" :actions="actions" :busy="busy" />
			<Skeleton v-if="!ready" :rows="4" />
			<div v-else class="td-cols">
				<div class="td-col">
					<section class="td-card ss-form">
						<label class="ss-field"><span class="ss-field-label">ต้องทำอะไร<em>*</em></span><input v-model="form.title" class="ss-input" maxlength="140" autocomplete="off" /></label>
						<Picker v-model="form.project" label="โครงการ" :options="projects" :display_value="project_name" required />
						<div class="ss-field">
							<Picker :key="form.assignees.length" :model-value="null" label="ผู้รับผิดชอบ" required :placeholder="form.project ? '+ เลือกคน' : 'เลือกโครงการก่อน'" :options="choices" @select="add_person" />
							<div v-if="form.assignees.length" class="td-chosen">
								<span v-for="(u, i) in form.assignees" :key="u" :class="{ 'is-main': !i }">
									<button type="button" :title="i ? 'ตั้งเป็นคนหลัก' : 'คนหลัก'" :disabled="!i" @click="make_main(u)">{{ label_of(u) }}<small v-if="!i && form.assignees.length > 1">หลัก</small></button>
									<button type="button" :aria-label="`เอา ${label_of(u)} ออก`" @click="form.assignees = form.assignees.filter((x) => x !== u)"><Icon name="x" :size="14" /></button>
								</span>
							</div>
							<small v-if="form.assignees.length > 1" class="td-note">ช่วยกันทำงานเดียว แตะชื่อเพื่อตั้งเป็นคนหลัก</small>
						</div>
						<div class="ss-field">
							<span class="ss-field-label">เสร็จภายใน</span>
							<div class="ss-quick ss-quick--left">
								<button v-for="d in DUE" :key="d.days" type="button" class="ss-reason" :class="{ 'is-active': form.due_date === add_days(d.days) }" @click="form.due_date = form.due_date === add_days(d.days) ? null : add_days(d.days)">{{ d.label }}</button>
							</div>
							<DateInput v-model="form.due_date" label="กำหนดเสร็จ" :min="form.start_date || undefined" clearable />
						</div>
						<div class="ss-field"><span class="ss-field-label">วันเริ่ม (ไม่บังคับ)</span><DateInput v-model="form.start_date" label="วันเริ่ม" placeholder="นับจากวันที่สั่ง" clearable /></div>
					</section>
				</div>
				<div class="td-col">
					<section class="td-card">
						<h2>รายการย่อย <small>ติ๊กแล้วคิดเป็น % ของงาน</small></h2>
						<div v-for="(i, n) in form.items" :key="i.key" class="td-add">
							<input v-model="i.title" class="ss-input" maxlength="140" :aria-label="`รายการย่อย ${n + 1}`" />
							<button type="button" class="ss-icon-btn" :aria-label="`ลบรายการย่อย ${n + 1}`" @click="form.items.splice(n, 1)"><Icon name="x" :size="16" /></button>
						</div>
						<form class="td-add" @submit.prevent="add_item">
							<input v-model="item" class="ss-input" maxlength="140" placeholder="พิมพ์แล้วกด Enter" aria-label="เพิ่มรายการย่อย" enterkeyhint="done" />
							<button v-if="item.trim()" type="submit" class="ss-btn ss-btn--soft">เพิ่ม</button>
						</form>
					</section>
					<section class="td-card ss-form">
						<label class="ss-field"><span class="ss-field-label">รายละเอียด</span><textarea v-model="form.description" class="ss-input" rows="3"></textarea></label>
						<Picker v-model="form.reference" label="เอกสารที่เกี่ยวข้อง" placeholder="ค้นหาเลขที่หรือชื่อเอกสาร" :display_value="form.reference ? form.reference.split('::')[1] : ''" :remote_fn="search_docs" empty_text="พิมพ์อย่างน้อย 2 ตัวอักษร" clearable />
					</section>
				</div>
			</div>
		</div>
	</div>
</template>

<script setup>
import { computed, inject, onMounted, reactive, ref, watch } from "vue";
import DateInput from "../../../shared/components/DateInput.vue";
import FormHead from "../../../shared/components/FormHead.vue";
import Icon from "../../../shared/components/Icon.vue";
import Picker from "../../../shared/components/Picker.vue";
import Skeleton from "../../../shared/components/Skeleton.vue";
import TopBar from "../../../shared/components/TopBar.vue";
import { back, call, go, iso_date, set_leave_guard, show_error, state, toast, use_leave_guard } from "../../../shared/api.js";
import { act, API } from "./todo.js";

const DUE = [
	{ days: 0, label: "วันนี้" },
	{ days: 1, label: "พรุ่งนี้" },
	{ days: 3, label: "3 วัน" },
	{ days: 7, label: "1 สัปดาห์" },
];
const reload_summary = inject("reload_summary");
const name = state.route.params.name === "new" ? null : state.route.params.name;
const is_new = !name;
const form = reactive({ title: "", project: null, assignees: [], start_date: null, due_date: null, description: "", items: [], reference: null });
const projects = ref([]);
const people = ref([]);
const known = reactive({});
const project_name = ref("");
const item = ref("");
const ready = ref(false);
const busy = ref(false);
let key = 0;
let clean = "";

const add_days = (days) => {
	const d = new Date();
	d.setDate(d.getDate() + days);
	return iso_date(d);
};
const label_of = (u) => known[u] || people.value.find((p) => p.value === u)?.label || u;
const choices = computed(() => people.value.filter((p) => !form.assignees.includes(p.value)).map((p) => ({ ...p, description: p.member ? "คนในโครงการ" : "" })));

onMounted(async () => {
	try {
		projects.value = (await call("get_projects")).map((p) => ({ value: p.name, label: p.project_name || p.name, description: p.name }));
		if (is_new) form.project = state.route.params.project || state.project?.name || (projects.value.length === 1 ? projects.value[0].value : null);
		else {
			const doc = await call(`${API}get_todo`, { name });
			for (const a of doc.assignees) known[a.user] = a.name;
			project_name.value = doc.project_name;
			Object.assign(form, {
				title: doc.title,
				project: doc.project,
				assignees: doc.assignees.map((a) => a.user),
				start_date: doc.start_date,
				due_date: doc.due_date,
				description: doc.description || "",
				items: doc.items.map((i) => ({ key: ++key, name: i.name, title: i.title })),
				reference: doc.reference ? `${doc.reference.doctype}::${doc.reference.name}` : null,
			});
		}
		ready.value = true;
		clean = JSON.stringify(form);
	} catch (error) {
		show_error(error);
	}
});
watch(
	() => form.project,
	async (project, old) => {
		if (old) project_name.value = "";
		people.value = [];
		if (!project) return;
		try {
			const rows = await call(`${API}get_people`, { project });
			if (project === form.project) people.value = rows;
		} catch (error) {
			show_error(error);
		}
	}
);
use_leave_guard(() => ready.value && !busy.value && JSON.stringify(form) !== clean);

function add_person(option) {
	if (option?.value && !form.assignees.includes(option.value)) form.assignees.push(option.value);
}
const make_main = (u) => (form.assignees = [u, ...form.assignees.filter((x) => x !== u)]);
function add_item() {
	if (item.value.trim()) form.items.push({ key: ++key, title: item.value.trim() });
	item.value = "";
}
async function search_docs(txt) {
	const groups = await call("consbiz.site_app.global_search", { txt });
	return groups
		.filter((g) => g.doctype !== "Project Todo")
		.flatMap((g) => g.rows.map((r) => ({ value: `${g.doctype}::${r.name}`, label: r.title || r.name, description: `${g.label} · ${r.name}` })));
}
async function save() {
	add_item();
	busy.value = true;
	const [reference_doctype, reference_name] = (form.reference || "::").split("::");
	try {
		const { reference, items, ...rest } = form;
		const data = { ...rest, reference_doctype, reference_name, items: items.map(({ name, title }) => ({ name, title })) };
		const doc = await act("save_todo", { name, data: JSON.stringify(data) });
		set_leave_guard(null);
		toast(is_new ? "มอบหมายงานแล้ว" : "บันทึกแล้ว", "success");
		reload_summary("todo");
		if (is_new) go("todo-item", { name: doc.name }, { replace: true });
		else back("todo-item", { name });
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
	}
}
const actions = computed(() => [
	{ key: "save", label: is_new ? "มอบหมายงาน" : "บันทึก", icon: is_new ? "send" : "save", tone: "primary", disabled: !form.title.trim() || !form.project || !form.assignees.length, onClick: save },
]);
</script>
