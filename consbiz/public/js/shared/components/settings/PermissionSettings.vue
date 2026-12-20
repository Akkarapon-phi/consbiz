<!-- ตั้งค่าสิทธิ์ต่อหมวดในแอป (API consbiz/app_settings.py): ของหมวดเดียว (module = "แอป:หมวด") เพิ่ม Role และกำหนดว่าแต่ละ Role ทำอะไรได้
     ค่าเดียวกับ Role Permission Manager ของระบบเต็ม สวิตช์เปลี่ยนบนจอทันที (เดาสิทธิ์ที่ต้องไปด้วยกันแบบเดียวกับ server)
     แล้วบันทึกเบื้องหลังเรียงคิวต่อ Role+DocType เมื่อคิวว่างใช้ค่าจริงจาก server บันทึกไม่สำเร็จ = โหลดกฎของ Role ใหม่
     Role ที่เพิ่มใหม่ยังไม่บันทึกอะไรจนกว่าจะเปิดสวิตช์ -->
<template>
	<div class="ss-perm">
		<Skeleton v-if="!setup || !rules" :rows="6" />
		<template v-else>
			<header class="ss-perm-head">
				<h2 class="ss-perm-title">สิทธิ์การใช้งาน</h2>
				<span class="ss-muted ss-perm-status" role="status">{{ pending ? "กำลังบันทึก…" : "" }}</span>
				<div ref="adder" class="ss-perm-add">
					<button type="button" class="ss-btn ss-btn--primary" :aria-expanded="picking" @click="open_picker">
						<Icon name="plus" :size="16" :stroke="2.6" />
						<span>เพิ่ม Role</span>
					</button>
					<div v-if="picking" class="ss-perm-picker">
						<input
							ref="search"
							v-model="txt"
							class="ss-input"
							type="search"
							placeholder="ค้นหา Role"
							aria-label="ค้นหา Role"
							@keydown.esc.stop="picking = false"
						/>
						<div class="ss-perm-options">
							<button v-for="r in choices" :key="r.value" type="button" @click="add_role(r.value)">
								{{ r.label }}
							</button>
							<p v-if="!choices.length" class="ss-muted">ไม่พบ Role</p>
						</div>
					</div>
				</div>
			</header>

			<p class="ss-muted ss-perm-note">มีผลทันทีทั้งแอปและระบบเต็ม ผู้ใช้ต้องโหลดหน้าใหม่จึงจะเห็นเมนูและปุ่มที่เปลี่ยน</p>

			<Empty v-if="!current_roles.length" icon="shield" title="ยังไม่มี Role ในหมวดนี้" text="กดเพิ่ม Role เพื่อกำหนดสิทธิ์" />
			<div v-else class="ss-perm-scroll">
				<table class="ss-perm-table">
					<thead>
						<tr>
							<th class="ss-perm-name">Role / เอกสาร</th>
							<th v-for="ptype in setup.columns" :key="ptype">{{ PTYPES[ptype] }}</th>
						</tr>
					</thead>
					<tbody v-for="role in current_roles" :key="role">
						<tr class="ss-perm-module">
							<th class="ss-perm-name" :colspan="setup.columns.length + 1">
								<div class="ss-perm-role-head">
									<span>{{ role_label(role) }}</span>
									<button
										type="button"
										class="ss-icon-btn"
										:aria-label="`เอา ${role_label(role)} ออกจากหมวดนี้`"
										:title="`เอา ${role_label(role)} ออกจากหมวดนี้`"
										:disabled="saving"
										@click="remove_role(role)"
									>
										<Icon name="trash" :size="15" />
									</button>
								</div>
							</th>
						</tr>
						<tr v-for="row in module.rows" :key="row.key">
							<td class="ss-perm-name">
								<span>{{ row.label }}</span>
								<small v-if="rules[role]?.[row.key]?.if_owner">มีกฎเฉพาะเอกสารที่ตนสร้างด้วย แก้ในระบบเต็ม</small>
							</td>
							<td v-for="ptype in setup.columns" :key="ptype" class="ss-perm-cell">
								<label
									v-if="row.columns.includes(ptype)"
									class="ss-toggle"
									:class="{ 'is-on': is_on(role, row, ptype) }"
								>
									<input
										type="checkbox"
										:checked="is_on(role, row, ptype)"
										:aria-label="`${role_label(role)} ${row.label}: ${PTYPES[ptype]}`"
										@change="toggle(role, row, ptype, $event)"
									/>
									<span class="ss-toggle-track"><span></span></span>
								</label>
							</td>
						</tr>
					</tbody>
				</table>
			</div>
		</template>
	</div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, reactive, ref } from "vue";
import Icon from "../Icon.vue";
import Empty from "../Empty.vue";
import Skeleton from "../Skeleton.vue";
import { ask, call, post, show_error } from "../../api.js";

const props = defineProps({ module: { type: String, required: true } });
const API = "consbiz.app_settings";
const PTYPES = {
	read: "อ่าน",
	create: "สร้าง",
	write: "แก้ไข",
	delete: "ลบ",
	submit: "ส่ง",
	cancel: "ยกเลิก",
	amend: "แก้ฉบับใหม่",
	export: "ส่งออก",
};

const setup = ref(null);
const rules = ref(null);
const active = computed(() => props.module);
const saving = ref(false);
// Role ของแต่ละหมวด คงแถวไว้ระหว่างเปิดหน้านี้ ปิดสวิตช์หมดแล้วแถวไม่หายไปกลางคัน
const members = reactive({});

const module_key = (m) => `${m.app}:${m.section}`;
const module = computed(() => setup.value.modules.find((m) => module_key(m) === active.value));
const current_roles = computed(() => members[active.value] || []);
const role_label = (role) => setup.value.roles.find((r) => r.value === role)?.label || role;
const is_on = (role, row, ptype) => !!rules.value[role]?.[row.key]?.[ptype];

async function load() {
	try {
		const [s, r] = await Promise.all([call(`${API}.get_permission_setup`), call(`${API}.get_all_rules`)]);
		for (const m of s.modules) {
			members[module_key(m)] = s.roles
				.filter((role) => m.rows.some((row) => r[role.value]?.[row.key]))
				.map((role) => role.value);
		}
		rules.value = r;
		setup.value = s;
	} catch (error) {
		show_error(error);
	}
}

// เงื่อนไขเดียวกับ REQUIRES / DEPENDENTS ใน app_settings.py (ใช้เดาผลบนจอ ค่าจริงมาจาก server)
const REQUIRES = { submit: ["write"], cancel: ["submit", "write"], amend: ["write"] };
const DEPENDENTS = { read: Object.keys(PTYPES), write: ["submit", "cancel", "amend"], submit: ["cancel"] };
const blank = () => Object.fromEntries(Object.keys(PTYPES).map((p) => [p, 0]));
const of_doctype = (key, doctype) => key.startsWith(`${doctype}:`);

function predict(role, row, ptype, value) {
	const all = (rules.value[role] ||= {});
	if (value) {
		if (row.permlevel) all[`${row.doctype}:0`] ||= { ...blank(), read: 1 };
		const rule = (all[row.key] ||= blank());
		for (const p of ["read", ptype, ...(REQUIRES[ptype] || [])]) rule[p] = 1;
		return;
	}
	const rule = all[row.key];
	if (!rule) return;
	if (ptype === "read") {
		// ปิดอ่าน = ลบกฎ (ระดับ 0 ลบทุกระดับของเอกสารด้วย)
		for (const key of Object.keys(all)) {
			if (key === row.key || (!row.permlevel && of_doctype(key, row.doctype))) delete all[key];
		}
		return;
	}
	for (const p of [ptype, ...(DEPENDENTS[ptype] || [])]) rule[p] = 0;
}

// แทนที่กฎของ DocType เดียวด้วยค่าจาก server (set_role_permission คืนเฉพาะ DocType ที่เปลี่ยน)
function apply_doctype(role, doctype, fresh) {
	const all = (rules.value[role] ||= {});
	for (const key of Object.keys(all)) if (of_doctype(key, doctype)) delete all[key];
	Object.assign(all, fresh);
}

// คิวบันทึกต่อ Role+DocType: ส่งทีละคำขอตามลำดับที่กด ใช้คำตอบเมื่อเป็นคำขอสุดท้ายในคิว (ไม่ให้สวิตช์ที่กดตามมาเด้งกลับ)
const queues = {};
const pending = ref(0);

function toggle(role, row, ptype, event) {
	const value = event.target.checked ? 1 : 0;
	predict(role, row, ptype, value);
	const q = (queues[`${role}|${row.doctype}`] ||= { chain: Promise.resolve(), waiting: 0, failed: false });
	q.waiting++;
	pending.value++;
	q.chain = q.chain.then(async () => {
		try {
			const fresh = await post(`${API}.set_role_permission`, {
				role,
				doctype: row.doctype,
				permlevel: row.permlevel,
				ptype,
				value,
			});
			if (q.waiting === 1 && !q.failed) apply_doctype(role, row.doctype, fresh);
		} catch (error) {
			q.failed = true;
			show_error(error);
		} finally {
			q.waiting--;
			pending.value--;
			if (!q.waiting && q.failed) {
				q.failed = false;
				await resync(role);
			}
		}
	});
}

async function resync(role) {
	try {
		rules.value[role] = await call(`${API}.get_role_rules`, { role });
	} catch (error) {
		show_error(error);
	}
}

// รอคำขอที่ค้างของ Role ก่อนทำอย่างอื่นกับ Role นั้น
const settle = (role) =>
	Promise.all(Object.entries(queues).filter(([key]) => key.startsWith(`${role}|`)).map(([, q]) => q.chain));

// ปิดแท็บระหว่างบันทึก = เตือนก่อน
function guard_unload(event) {
	if (!pending.value) return;
	event.preventDefault();
	event.returnValue = "";
}
window.addEventListener("beforeunload", guard_unload);
onBeforeUnmount(() => window.removeEventListener("beforeunload", guard_unload));

async function remove_role(role) {
	const has_rules = module.value.rows.some((row) => rules.value[role]?.[row.key]);
	if (has_rules && !(await ask("สิทธิ์ของเอกสารในหมวดนี้จะถูกลบ มีผลทันที", { title: `เอา ${role_label(role)} ออกจากหมวดนี้?`, ok: "เอาออก", danger: true }))) return;
	saving.value = true;
	try {
		await settle(role);
		if (has_rules) {
			const { app, section } = module.value;
			rules.value[role] = await post(`${API}.remove_role_from_module`, { role, app, section });
		}
		members[active.value] = current_roles.value.filter((r) => r !== role);
	} catch (error) {
		show_error(error);
	} finally {
		saving.value = false;
	}
}

// ---------------------------------------------------------------- เพิ่ม Role
const picking = ref(false);
const txt = ref("");
const adder = ref(null);
const search = ref(null);
const choices = computed(() => {
	const q = txt.value.trim().toLowerCase();
	return setup.value.roles
		.filter((r) => !current_roles.value.includes(r.value))
		.filter((r) => !q || `${r.label} ${r.value}`.toLowerCase().includes(q));
});

function close_picker(event) {
	if (!adder.value?.contains(event.target)) picking.value = false;
}
document.addEventListener("pointerdown", close_picker);
onBeforeUnmount(() => document.removeEventListener("pointerdown", close_picker));

async function open_picker() {
	picking.value = !picking.value;
	txt.value = "";
	await nextTick();
	search.value?.focus();
}

function add_role(role) {
	members[active.value] = [role, ...current_roles.value];
	picking.value = false;
}

load();
</script>
