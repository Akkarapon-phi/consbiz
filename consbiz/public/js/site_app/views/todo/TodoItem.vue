<!-- รายละเอียดงาน: ขั้นตอน → เรื่องที่ต้องแก้ → รายการย่อย (% จากที่ติ๊ก) → ข้อมูล (สั่งเมื่อ เวลาที่ใช้) → ไฟล์ → การติดตามงาน
     สิทธิ์ปุ่มทั้งหมดมาจาก doc.can (project_todo.get_todo) ทุกคำสั่งคืนเอกสารล่าสุด -->
<template>
	<div>
		<TopBar title="รายละเอียดงาน" :subtitle="doc?.project_name" :back_to="'todo'" />
		<div class="ss-content td-page">
			<FormHead v-if="doc" model-value="main" :tabs="[{ value: 'main', label: 'งาน' }]" :actions="actions" :menu="menu" :busy="busy" />
			<Skeleton v-if="!doc && !failed" :rows="4" />
			<LoadError v-else-if="failed" title="เปิดงานนี้ไม่ได้" @retry="load" />
			<div v-else class="td-cols">
				<div class="td-col">
					<section class="td-head">
						<h1>{{ doc.title }}</h1>
						<p>{{ doc.project_name }}</p>
						<ol class="td-steps" aria-label="ขั้นตอน">
							<li v-for="(s, i) in STEPS" :key="s.key" :class="{ 'is-on': i <= at, 'is-now': i === at }" :aria-current="i === at ? 'step' : undefined">{{ s.label }}</li>
						</ol>
					</section>
					<div v-if="doc.rework_note && doc.status === 'Working'" class="td-alert">
						<Icon name="undo" :size="19" /><span><b>ต้องแก้{{ doc.rework_count > 1 ? ` (ครั้งที่ ${doc.rework_count})` : "" }}</b>{{ doc.rework_note }}</span>
					</div>
					<div v-else-if="doc.can.review" class="td-alert is-blue">
						<Icon name="search-check" :size="19" /><span><b>รอคุณตรวจ</b>{{ doc.submitted_by?.name }} ส่งเมื่อ {{ date_time(doc.submitted_on) }}</span>
					</div>
					<p v-if="doc.description" class="td-card td-text">{{ doc.description }}</p>

					<section v-if="doc.items.length || doc.can.tick" class="td-card">
						<h2>รายการย่อย <small v-if="doc.items.length">{{ doc.items.filter((i) => i.done).length }} จาก {{ doc.items.length }}</small><b v-if="doc.items.length">{{ Math.round(doc.progress) }}%</b></h2>
						<span v-if="doc.items.length" class="td-track" role="img" :aria-label="`เสร็จ ${Math.round(doc.progress)}%`"><BarFill tag="i" :value="doc.progress" /></span>
						<ul class="td-checks">
							<li v-for="i in doc.items" :key="i.name">
								<label :class="{ 'is-done': i.done }">
									<input type="checkbox" :checked="!!i.done" :disabled="!doc.can.tick || busy" @change="run('tick', { item: i.name, done: $event.target.checked ? 1 : 0 })" />
									<span class="td-box"><Icon name="check" :size="14" :stroke="3" /></span>
									<span>{{ i.title }}<small v-if="i.done && i.done_by">{{ i.done_by.name }} · {{ date_time(i.done_on) }}</small></span>
								</label>
							</li>
						</ul>
						<form v-if="doc.can.tick" class="td-add" @submit.prevent="add_item">
							<input v-model="item" class="ss-input" placeholder="เพิ่มรายการย่อย" aria-label="เพิ่มรายการย่อย" maxlength="140" enterkeyhint="done" />
							<button v-if="item.trim()" type="submit" class="ss-btn ss-btn--soft" :disabled="busy">เพิ่ม</button>
						</form>
					</section>
				</div>
				<div class="td-col">
					<section class="td-card">
						<h2>ข้อมูลงาน</h2>
						<dl class="td-facts">
							<div><dt>ผู้รับผิดชอบ</dt><dd><span v-for="(a, i) in doc.assignees" :key="a.user" class="td-person">{{ a.name }}<small v-if="!i && doc.assignees.length > 1">หลัก</small></span></dd></div>
							<div v-if="doc.start_date"><dt>วันเริ่ม</dt><dd>{{ thai_date(doc.start_date, { year: true }) }}</dd></div>
							<div><dt>กำหนดเสร็จ</dt><dd :class="{ 'is-late': doc.late_days }">{{ doc.due_date ? thai_date(doc.due_date, { year: true }) : "ไม่กำหนด" }}<template v-if="doc.late_days"> (ช้า {{ doc.late_days }} วัน)</template></dd></div>
							<div><dt>สั่งโดย</dt><dd>{{ doc.assigned_by?.name }}</dd></div>
							<div><dt>สั่งเมื่อ</dt><dd>{{ date_time(doc.assigned_on) }}</dd></div>
							<div><dt>{{ doc.status === "Done" ? "ใช้เวลาทั้งหมด" : "ผ่านมาแล้ว" }}</dt><dd>{{ duration(doc.elapsed) }}</dd></div>
							<div v-if="doc.status === 'Done'"><dt>ตรวจผ่าน</dt><dd>{{ doc.reviewed_by?.name }} · {{ date_time(doc.done_on) }}</dd></div>
							<div v-if="doc.reference"><dt>เอกสาร</dt><dd><button type="button" class="ss-link" @click="open_document(doc.reference.doctype, doc.reference.name)">{{ doc.reference.name }}</button></dd></div>
						</dl>
					</section>
					<DocAttachments doctype="Project Todo" title="รูปและไฟล์" :name="doc.name" :files="doc.files" :can_attach="doc.can.attach" :remove="doc.can.attach ? remove_file : undefined" @changed="load" />
					<section class="td-card">
						<h2>การติดตามงาน</h2>
						<ol class="td-log">
							<li v-for="t in doc.timeline" :key="t.name" :class="`is-${t.type}`">
								<span class="ss-avatar" :class="`tone-${tone(t.by?.user || '')}`">{{ initials(t.by?.name || "?") }}</span>
								<div><small><b>{{ t.by?.name }}</b> {{ date_time(t.at) }}<button v-if="t.type === 'comment' && t.mine" type="button" class="ss-link is-muted" @click="remove_comment(t)">ลบ</button></small><p>{{ t.text }}</p></div>
							</li>
						</ol>
						<form class="td-say" @submit.prevent="say">
							<textarea v-model="text" class="ss-input" rows="2" placeholder="พิมพ์ความคืบหน้าหรือความเห็น" aria-label="ความเห็น" @keydown.ctrl.enter.prevent="say" @keydown.meta.enter.prevent="say"></textarea>
							<button v-if="text.trim()" type="submit" class="ss-btn ss-btn--primary" :disabled="busy">ส่ง</button>
						</form>
					</section>
				</div>
			</div>
		</div>
		<Sheet :open="reworking" title="ส่งกลับแก้" subtitle="ผู้รับผิดชอบจะเห็นข้อความนี้บนหน้างาน" form @close="reworking = false">
			<label class="ss-field"><span class="ss-field-label">ต้องแก้อะไร<em>*</em></span><textarea v-model="reason" class="ss-input" rows="4"></textarea></label>
			<template #footer><button type="button" class="ss-btn ss-btn--primary ss-btn--block ss-btn--lg" :disabled="!reason.trim() || busy" @click="rework">ส่งกลับแก้</button></template>
		</Sheet>
	</div>
</template>

<script setup>
import { computed, inject, ref } from "vue";
import BarFill from "../../../shared/components/BarFill.vue";
import FormHead from "../../../shared/components/FormHead.vue";
import Icon from "../../../shared/components/Icon.vue";
import LoadError from "../../../shared/components/LoadError.vue";
import Sheet from "../../../shared/components/Sheet.vue";
import Skeleton from "../../../shared/components/Skeleton.vue";
import TopBar from "../../../shared/components/TopBar.vue";
import DocAttachments from "../../../shared/docs/DocAttachments.vue";
import { ask, call, go, initials, show_error, state, thai_date, toast, tone } from "../../../shared/api.js";
import { open_document } from "../../../shared/notifications.js";
import { act, API, close_note, date_time, duration, STEPS } from "./todo.js";

const reload_summary = inject("reload_summary");
const name = state.route.params.name;
const doc = ref(null);
const failed = ref(false);
const busy = ref(false);
const item = ref("");
const text = ref("");
const reason = ref("");
const reworking = ref(false);
const at = computed(() => STEPS.findIndex((s) => s.key === doc.value.status));

async function load() {
	failed.value = false;
	try {
		doc.value = await call(`${API}get_todo`, { name });
	} catch (error) {
		failed.value = !doc.value;
		show_error(error);
	}
}
load();

// ทุกคำสั่งคืนเอกสารล่าสุด ไม่สำเร็จ = โหลดใหม่ (ช่องติ๊กกลับเป็นค่าจริง)
async function run(method, args = {}, message = "") {
	if (busy.value) return false;
	busy.value = true;
	try {
		doc.value = await act(method, { name, ...args });
		if (message) toast(message, "success");
		reload_summary("todo");
		return true;
	} catch (error) {
		show_error(error);
		load();
		return false;
	} finally {
		busy.value = false;
	}
}
const step = (action, message, note) => run("set_status", { action, note }, message);
async function submit() {
	const left = doc.value.items.filter((i) => !i.done).length;
	const self = doc.value.can.finish_now;
	const others = self && doc.value.assignees.some((a) => a.user !== doc.value.assigned_by.user);
	const note = close_note(left, others);
	if (note && !(await ask(note, { title: self ? "ปิดงานเลยไหม?" : "ส่งตรวจเลยไหม?", ok: self ? "ปิดงาน" : "ส่งตรวจ" }))) return;
	step("submit", self ? "ปิดงานแล้ว" : `ส่งให้ ${doc.value.assigned_by.name} ตรวจแล้ว`);
}
async function rework() {
	if (await step("rework", "ส่งกลับแก้แล้ว", reason.value)) {
		reworking.value = false;
		reason.value = "";
	}
}
async function add_item() {
	if (item.value.trim() && (await run("add_item", { title: item.value }))) item.value = "";
}
async function say() {
	if (text.value.trim() && (await run("add_comment", { text: text.value }))) text.value = "";
}
async function remove_comment(t) {
	if (await ask("ลบแล้วกู้คืนไม่ได้", { title: "ลบความเห็น?", ok: "ลบ", danger: true })) run("delete_comment", { comment: t.name });
}
const remove_file = (file) => act("remove_file", { name, file });
async function remove() {
	if (!(await ask("รายการย่อยและความเห็นจะหายไปด้วย", { title: "ลบงานนี้?", ok: "ลบ", danger: true }))) return;
	try {
		await act("delete_todo", { name });
		reload_summary("todo");
		go("todo", {}, { replace: true });
	} catch (error) {
		show_error(error);
	}
}

const actions = computed(() => {
	const can = doc.value.can;
	return [
		can.withdraw && !can.review && { key: "withdraw", label: "ดึงกลับมาทำต่อ", icon: "undo", tone: "soft", onClick: () => step("withdraw", "ดึงงานกลับแล้ว") },
		can.review && { key: "send_back", label: "ต้องแก้", icon: "undo", tone: "soft", onClick: () => (reworking.value = true) },
		can.review && { key: "approve", label: "ผ่าน จบงาน", icon: "check", tone: "primary", onClick: () => step("approve", "จบงานแล้ว") },
		can.start && { key: "start", label: "เริ่มทำ", icon: "clock", tone: "soft", onClick: () => step("start", "เริ่มทำแล้ว") },
		can.submit && { key: "send", label: can.finish_now ? "เสร็จแล้ว ปิดงาน" : "ทำเสร็จ ส่งตรวจ", icon: can.finish_now ? "check" : "send", tone: "primary", onClick: submit },
		can.reopen && { key: "reopen", label: "เปิดงานอีกครั้ง", icon: "undo", tone: "soft", onClick: () => step("reopen", "เปิดงานอีกครั้งแล้ว") },
	];
});
const menu = computed(() =>
	doc.value.can.manage
		? [doc.value.status !== "Done" && { key: "edit", label: "แก้ไข / มอบหมายใหม่", icon: "pen", onClick: () => go("todo-form", { name }) }, { key: "remove", label: "ลบ", icon: "trash", danger: true, onClick: remove }]
		: []
);
</script>
