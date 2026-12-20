<!-- ติดตามเรื่อง (หนังสือเข้า/ออก): งานที่มอบหมาย + ติ๊กรับทราบ + ความเห็น + ประวัติ (API consbiz/saraban.py get_activity)
     การเสนออนุมัติ = งานมอบหมายชนิดพิเศษ: แถวแรกของรายการ (data.approval) ไม่มีติ๊กรับทราบ ตัดสินที่ปุ่ม "พิจารณาอนุมัติ"
     ขั้นอนุมัติ (เสนอ/อนุมัติ/ไม่อนุมัติ/ดึงกลับ/เปลี่ยนผู้อนุมัติ/เสร็จสิ้น) ลงประวัติเป็นข้อความเต็ม (approval_text)
     ไฟล์แนบของหนังสือเข้า/ออกอยู่ในคอลัมน์หลัก (SarabanFiles.vue) -->
<template>
	<div class="ss-activity">
		<Skeleton v-if="!data" :rows="3" />
		<template v-else>
			<section class="ss-doc-card ss-follow">
				<div class="ss-act-head">
					<h2 class="ss-doc-card-title"><Icon name="user" :size="18" /> งานที่มอบหมาย</h2>
					<button v-if="data.can.assign" type="button" class="ss-btn ss-btn--soft ss-btn--sm" @click="open_assign">
						<Icon name="plus" :size="14" :stroke="2.6" /> มอบหมาย
					</button>
				</div>
				<p v-if="!data.assignments.length && !data.approval" class="ss-act-muted">ยังไม่ได้มอบหมายใคร</p>
				<ul v-else class="ss-follow-list">
					<li v-if="data.approval" :class="{ 'is-wait': data.approval.mine }">
						<span class="ss-follow-mark is-approval"><Icon name="shield" :size="13" :stroke="2.6" /></span>
						<div class="ss-follow-main">
							<b>{{ data.approval.user_name }}</b>
							<span v-if="data.approval.mine" class="ss-tag tone-amber">รอคุณพิจารณา</span>
							<small v-else>รอพิจารณาอนุมัติ</small>
							<p>พิจารณาอนุมัติหนังสือ</p>
							<small v-if="data.approval.by">เสนอโดย {{ data.approval.by.name }} · {{ time_ago(data.approval.at) }}</small>
						</div>
					</li>
					<li
						v-for="a in data.assignments"
						:key="a.name"
						:class="{ 'is-done': a.done, 'is-wait': a.mine && !a.done }"
					>
						<input
							v-if="a.mine && !a.done"
							type="checkbox"
							class="ss-check"
							:disabled="busy"
							:aria-label="`รับทราบ: ${a.note}`"
							@change="acknowledge"
						/>
						<span v-else class="ss-follow-mark" :class="{ 'is-done': a.done }">
							<Icon :name="a.done ? 'check' : 'clock'" :size="13" :stroke="3" />
						</span>
						<div class="ss-follow-main">
							<b>{{ a.user_name }}</b>
							<span v-if="a.mine && !a.done" class="ss-tag tone-amber">รอคุณรับทราบ</span>
							<small v-else-if="a.done">รับทราบแล้ว {{ time_ago(a.done_at) }}</small>
							<small v-else>ยังไม่รับทราบ</small>
							<p v-if="a.note">{{ a.note }}</p>
							<small>
								มอบโดย {{ a.by?.name || "–" }} · {{ time_ago(a.at) }}
								<template v-if="a.due && !a.done"> · กำหนด {{ thai_date(a.due, { year: true }) }}</template>
							</small>
						</div>
						<button
							v-if="a.can_remove && !a.done"
							type="button"
							class="ss-icon-btn ss-icon-btn--sm"
							:aria-label="`ยกเลิกมอบหมาย ${a.user_name}`"
							@click="remove(a)"
						>
							<Icon name="x" :size="14" :stroke="2.6" />
						</button>
					</li>
				</ul>
			</section>

			<section class="ss-doc-card ss-follow">
				<h2 class="ss-doc-card-title"><Icon name="clock" :size="18" /> ความเห็นและประวัติ</h2>
				<div class="ss-act-compose">
					<textarea
						v-model="text"
						class="ss-input"
						rows="2"
						placeholder="เขียนความเห็น… (Ctrl+Enter ส่ง)"
						aria-label="ความเห็น"
						@keydown.ctrl.enter.prevent="comment"
						@keydown.meta.enter.prevent="comment"
					></textarea>
					<button v-if="text.trim()" type="button" class="ss-btn ss-btn--primary ss-btn--sm" :disabled="busy" @click="comment">
						ส่งความเห็น
					</button>
				</div>
				<ol class="ss-act-timeline">
					<li v-for="(t, i) in data.timeline" :key="i" :class="`is-${t.type}`">
						<span class="ss-avatar ss-avatar--xs" :class="`tone-${tone(t.by?.user || '')}`">{{
							initials(t.by?.name || "?")
						}}</span>
						<div class="ss-act-item">
							<div class="ss-act-meta">
								<b>{{ t.by?.name || "ระบบ" }}</b>
								<small :title="t.at">{{ time_ago(t.at) }}</small>
								<button v-if="t.type === 'comment' && t.mine" type="button" class="ss-link is-muted ss-act-del" @click="remove_comment(t)">
									ลบ
								</button>
							</div>
							<RichText v-if="t.type === 'comment'" :html="t.html" class="ss-act-comment" />
							<span v-else class="ss-act-text">{{ t.text }}</span>
						</div>
					</li>
				</ol>
			</section>
		</template>

		<!-- มอบหมาย: ผู้รับได้แจ้งเตือน (Assign To) และเห็นงานบนเมนู -->
		<Sheet :open="assigning" title="มอบหมายงาน" :subtitle="name" @close="assigning = false">
			<div class="ss-form">
				<Picker
					v-model="form.user"
					label="มอบหมายให้"
					:display_value="form.user_name"
					:remote_fn="search_users"
					required
					@select="(o) => (form.user_name = o?.label)"
				/>
				<label class="ss-field">
					<span class="ss-field-label">ให้ทำอะไร <small>(ไม่กรอก = ให้ดำเนินการ)</small></span>
					<textarea v-model="form.note" class="ss-input" rows="3"></textarea>
				</label>
				<label class="ss-field">
					<span class="ss-field-label">กำหนดแล้วเสร็จ</span>
					<DateInput v-model="form.due" label="กำหนดแล้วเสร็จ" clearable />
				</label>
			</div>
			<template #footer>
				<div class="ss-sheet-actions">
					<button type="button" class="ss-btn ss-btn--primary ss-btn--block ss-btn--lg" :disabled="busy || !form.user" @click="assign">
						มอบหมาย
					</button>
				</div>
			</template>
		</Sheet>
	</div>
</template>

<script setup>
import { inject, ref, watch } from "vue";
import DateInput from "../../../shared/components/DateInput.vue";
import Icon from "../../../shared/components/Icon.vue";
import Picker from "../../../shared/components/Picker.vue";
import RichText from "../../../shared/components/RichText.vue";
import Sheet from "../../../shared/components/Sheet.vue";
import Skeleton from "../../../shared/components/Skeleton.vue";
import { ask, call, initials, post, show_error, thai_date, time_ago, toast, tone } from "../../../shared/api.js";
import { API } from "./kinds.js";

const props = defineProps({ kind: String, name: String, due_date: String });
const reload_summary = inject("reload_summary", () => {});

const data = ref(null);
const busy = ref(false);
const text = ref("");
const assigning = ref(false);
const form = ref({});

const search_users = (txt) => call("consbiz.site_docs.search_users", { txt });
const args = () => ({ kind: props.kind, name: props.name });

async function run(method, extra = {}) {
	busy.value = true;
	try {
		data.value = await post(`${API}.${method}`, { ...args(), ...extra });
		reload_summary();
		return true;
	} catch (error) {
		show_error(error);
		await load();
		return false;
	} finally {
		busy.value = false;
	}
}

async function load() {
	try {
		data.value = await call(`${API}.get_activity`, args());
	} catch (error) {
		show_error(error);
	}
}

function open_assign() {
	form.value = { user: null, user_name: "", note: "", due: props.due_date || null };
	assigning.value = true;
}
async function assign() {
	const { user, note, due } = form.value;
	if (await run("assign_doc", { user, note, due })) {
		assigning.value = false;
		toast(`มอบหมายให้ ${form.value.user_name || user} แล้ว`, "success");
	}
}
async function acknowledge() {
	if (await run("acknowledge")) toast("รับทราบแล้ว", "success");
}
async function remove(a) {
	if (!(await ask(`ยกเลิกงานที่มอบหมายให้ ${a.user_name}`, { title: "ยกเลิกมอบหมาย?", ok: "ยกเลิกมอบหมาย", danger: true }))) return;
	await run("remove_assignment", { todo: a.name });
}
async function comment() {
	if (!text.value.trim() || busy.value) return;
	const div = document.createElement("div");
	div.textContent = text.value.trim();
	if (await run("add_comment", { text: `<p>${div.innerHTML.replace(/\n/g, "<br>")}</p>` })) text.value = "";
}
async function remove_comment(t) {
	if (!(await ask("ลบแล้วกู้คืนไม่ได้", { title: "ลบความเห็น?", ok: "ลบ", danger: true }))) return;
	await run("delete_comment", { comment: t.name });
}

watch(() => props.name, load, { immediate: true });
defineExpose({ reload: load });
</script>

<style scoped>
.ss-follow-list {
	display: flex;
	flex-direction: column;
	gap: 8px;
	margin: 0;
	padding: 0;
	list-style: none;
}
.ss-follow-list li {
	display: grid;
	grid-template-columns: 22px minmax(0, 1fr) auto;
	gap: 10px;
	align-items: start;
	padding: 8px 10px;
	border-radius: var(--ss-radius-sm);
	background: var(--ss-surface-2);
}
.ss-follow-list li.is-wait {
	background: var(--ss-warning-soft);
	outline: 1px solid var(--ss-warning);
}
.ss-follow-main {
	display: flex;
	flex-direction: column;
	gap: 2px;
	min-width: 0;
}
.ss-follow-main p {
	margin: 0;
	overflow-wrap: anywhere;
}
.ss-follow-main small {
	color: var(--ss-muted);
}
.ss-follow-mark {
	display: grid;
	place-items: center;
	width: 20px;
	height: 20px;
	border-radius: 50%;
	color: var(--ss-muted);
	border: 1.5px solid var(--ss-border);
}
.ss-follow-mark.is-approval {
	color: var(--ss-warning);
	border-color: var(--ss-warning);
}
.ss-follow-mark.is-done {
	color: var(--ss-on-brand);
	background: var(--ss-brand-fill);
	border-color: var(--ss-brand);
}
.ss-follow-list li.is-done .ss-follow-main b {
	color: var(--ss-muted);
}
</style>
