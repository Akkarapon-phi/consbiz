<template>
	<div>
		<TopBar
			:title="doc.name ? doc.task_name || doc.wbs || doc.name : 'เทคอนกรีต'"
			:subtitle="doc.name || 'บันทึกใหม่'"
			back_to="concrete"
		>
			<template #status>
				<span v-if="readonly" class="ss-tag tone-green">ยืนยันแล้ว</span>
				<span v-else-if="doc.name" class="ss-tag tone-amber">ร่าง</span>
			</template>
		</TopBar>

		<div class="ss-content">
			<FormHead
				v-if="setup"
				model-value="main"
				:tabs="[{ value: 'main', label: 'เทคอนกรีต' }]"
				:actions="actions"
				:menu="menu"
				:busy="saving"
			>
				<template #summary><b>{{ num(total) }}</b> คิว</template>
			</FormHead>
			<Skeleton v-if="!setup" :rows="3" />
			<!-- มือถือแบบใหม่ (แผ่นตั๋ว ผู้ขายใหม่ และยืนยัน ใช้ร่วมกัน) -->
			<WorkPour v-else-if="lab_on" :m="mobile" />
			<template v-else>
				<div class="ss-split">
					<div class="ss-split-main">
						<button
							v-if="compact"
							type="button"
							class="ss-card ss-card--row ss-concrete-head"
							:aria-label="readonly ? 'ดูข้อมูลใบ' : 'แก้ข้อมูลใบ'"
							@click="head_open = true"
						>
							<span class="ss-card-main">
								<span class="ss-card-title"
									>{{ thai_date(doc.date, { year: "full" })
									}}<template v-if="doc.location"> · {{ doc.location }}</template></span
								>
								<span class="ss-card-meta"
									>{{ doc.concrete_item_name
									}}<template v-if="doc.supplier_name"> · {{ doc.supplier_name }}</template
									><template v-if="doc.planned_qty">
										· แผน {{ num(doc.planned_qty) }} คิว</template
									></span
								>
							</span>
							<Icon :name="readonly ? 'chevron-down' : 'pen'" :size="18" />
						</button>
						<!-- จอกว้าง: กริดตามความยาวข้อมูล (วันที่/คิวช่องแคบ งาน/คอนกรีต/ผู้ขายช่องกว้าง) -->
						<div v-else class="ss-concrete-fields"><div class="ss-form">
							<Picker
								v-if="!readonly"
								v-model="doc.wbs"
								class="cf-wbs"
								label="งาน (WBS)"
								:options="setup.wbs"
								required
								@select="(o) => (doc.task_name = o.label)"
							/>
							<!-- ใบที่แก้ไม่ได้: แสดงเป็นช่องแบบเดียวกับช่องอื่น (ป้ายบน ค่าในช่อง) ไม่ใช้ ss-facts -->
							<label v-else class="ss-field cf-wbs">
								<span class="ss-field-label">งาน (WBS)</span>
								<input
									class="ss-input"
									:value="[doc.wbs, doc.task_name].filter(Boolean).join(' ')"
									disabled
								/>
							</label>
							<div class="ss-form-row">
								<label class="ss-field cf-loc">
									<span class="ss-field-label">ตำแหน่ง</span>
									<input
										v-model="doc.location"
										class="ss-input"
										:placeholder="readonly ? '—' : 'เช่น ฐานราก F3'"
										:disabled="readonly"
									/>
								</label>
								<label class="ss-field cf-date">
									<span class="ss-field-label">วันที่เท<em>*</em></span>
									<DateInput v-model="doc.date" label="วันที่เท" :disabled="readonly" />
								</label>
							</div>
							<Picker
								v-model="doc.concrete_item"
								label="ชนิดคอนกรีต"
								:options="setup.items"
								:remote_fn="search_concrete"
								empty_text="ไม่พบคอนกรีตในกลุ่ม Item “คอนกรีตผสมเสร็จ”"
								:display_value="doc.concrete_item_name"
								required
								:class="['cf-item', { 'is-readonly': readonly }]"
								@select="(o) => (doc.concrete_item_name = o.label)"
							/>
							<label class="ss-field cf-plan">
								<span class="ss-field-label">ตามแผน (คิว)</span>
								<input
									v-model.number="doc.planned_qty"
									class="ss-input ss-input--num"
									type="number"
									inputmode="decimal"
									:placeholder="readonly ? '—' : ''"
									:disabled="readonly"
								/>
							</label>
							<Picker
								v-model="doc.supplier"
								label="ผู้ขาย / แพลนท์"
								:options="setup.suppliers"
								remote="Supplier"
								:display_value="doc.supplier_name"
								clearable
								:create_label="readonly ? '' : 'ผู้ขาย'"
								:class="['cf-sup', { 'is-readonly': readonly }]"
								@select="(o) => (doc.supplier_name = o.label)"
								@create="open_new_supplier"
							/>
							<label
								class="ss-toggle cf-emp"
								:class="{ 'is-on': doc.employer_supplied, 'is-readonly': readonly }"
							>
								<input
									v-model="doc.employer_supplied"
									type="checkbox"
									:true-value="1"
									:false-value="0"
									:disabled="readonly"
								/>
								<span class="ss-toggle-track"><span></span></span>
								<span>
									<b>ผู้ว่าจ้างจัดหา</b>
									<small
										>ค่าตั้งต้นของตั๋วที่เพิ่มใหม่ (หักงวดผู้ว่าจ้างตามปริมาณจริง)</small
									>
								</span>
							</label>
						</div></div>
					</div>
					<aside class="ss-split-side">
						<h2 class="ss-section-title">
							ตั๋วรถ ({{ doc.tickets.length }})
							<span class="ss-section-total">{{ num(total) }} คิว</span>
						</h2>
						<!-- เทียบแผน: แถบบาง (ss-meter) + ตัวเลขเล็กข้างแถบ -->
						<div v-if="doc.planned_qty" class="ss-concrete-plan">
							<span
								class="ss-meter"
								:class="{ 'tone-rose': total > doc.planned_qty }"
								role="img"
								:aria-label="`${plan_pct}% ของแผน`"
								><i :style="{ width: `${Math.min(plan_pct, 100)}%` }"></i
							></span>
							<small :class="{ 'ss-text-danger': total > doc.planned_qty }"
								>{{ plan_pct }}% ของแผน {{ num(doc.planned_qty) }} คิว</small
							>
						</div>
						<TransitionGroup tag="div" class="ss-list" name="ss-list">
							<button
								v-for="(t, i) in doc.tickets"
								:key="t._key"
								type="button"
								class="ss-card ss-card--row ss-ticket"
								:style="{ '--i': i }"
								@click="edit_ticket(t)"
							>
								<span class="ss-ticket-no">#{{ i + 1 }}</span>
								<span class="ss-card-main">
									<span class="ss-card-title">ตั๋ว {{ t.ticket_no }}</span>
									<span class="ss-card-meta">
										{{
											[t.vehicle_no, short_time(t.arrive_time), t.slump && `slump ${t.slump}`]
												.filter(Boolean)
												.join(" · ")
										}}
										<span v-if="t.employer_supplied" class="ss-tag tone-violet"
											>ผู้ว่าจ้าง</span
										>
									</span>
								</span>
								<span class="ss-qty"
									><b>{{ num(t.qty) }}</b
									><small>คิว</small></span
								>
							</button>
						</TransitionGroup>
						<button v-if="!readonly" type="button" class="ss-add-row" @click="new_ticket">
							<Icon name="plus" :size="20" :stroke="2.6" /> เพิ่มตั๋วรถ
						</button>

						<label v-if="!readonly || doc.remarks" class="ss-field" style="margin-top: 16px">
							<span class="ss-field-label">หมายเหตุ</span>
							<textarea
								v-model="doc.remarks"
								class="ss-input"
								rows="2"
								:disabled="readonly"
							></textarea>
						</label>
					</aside>
				</div>
			</template>
		</div>


		<DeleteSheet
			:open="deleting"
			label="ใบเทคอนกรีต"
			:name="doc.name"
			method="consbiz.store_app.delete_concrete"
			:args="{ name: doc.name }"
			@close="deleting = false"
			@deleted="back('concrete')"
		/>

		<Sheet :open="!!ticket" :title="ticket?._new ? 'เพิ่มตั๋วรถ' : 'ตั๋วรถ'" @close="ticket = null">
			<div v-if="ticket" class="ss-form">
				<div class="ss-form-row">
					<label class="ss-field">
						<span class="ss-field-label">เลขตั๋ว<em>*</em></span>
						<input
							ref="ticket_input"
							v-model="ticket.ticket_no"
							class="ss-input"
							inputmode="numeric"
							:disabled="readonly"
						/>
					</label>
					<label class="ss-field">
						<span class="ss-field-label">ทะเบียนรถ</span>
						<input v-model="ticket.vehicle_no" class="ss-input" :disabled="readonly" />
					</label>
				</div>
				<div class="ss-field">
					<span class="ss-field-label">ปริมาณ (คิว)<em>*</em></span>
					<Stepper v-model="ticket.qty" :step="0.5" class="ss-stepper--xl" />
					<div class="ss-quick">
						<button
							v-for="q in [3, 4, 5, 5.5, 6]"
							:key="q"
							type="button"
							class="ss-reason"
							:class="{ 'is-active': ticket.qty === q }"
							@click="ticket.qty = q"
						>
							{{ q }}
						</button>
					</div>
				</div>
				<div class="ss-form-row">
					<div class="ss-field">
						<span class="ss-field-label">มาถึง</span>
						<TimeInput v-model="ticket.arrive_time" label="มาถึง" clearable :disabled="readonly" />
					</div>
					<div class="ss-field">
						<span class="ss-field-label">เทเสร็จ</span>
						<TimeInput v-model="ticket.finish_time" label="เทเสร็จ" clearable :disabled="readonly" />
					</div>
				</div>
				<div class="ss-form-row">
					<label class="ss-field">
						<span class="ss-field-label">Slump (ซม.)</span>
						<input
							v-model.number="ticket.slump"
							class="ss-input"
							type="number"
							inputmode="decimal"
							:disabled="readonly"
						/>
					</label>
					<label class="ss-field">
						<span class="ss-field-label">เก็บตัวอย่าง (ก้อน)</span>
						<input
							v-model.number="ticket.samples"
							class="ss-input"
							type="number"
							inputmode="numeric"
							:disabled="readonly"
						/>
					</label>
				</div>
				<label class="ss-toggle" :class="{ 'is-on': ticket.employer_supplied }">
					<input
						v-model="ticket.employer_supplied"
						type="checkbox"
						:true-value="1"
						:false-value="0"
						:disabled="readonly"
					/>
					<span class="ss-toggle-track"><span></span></span>
					<span><b>ผู้ว่าจ้างจัดหา</b></span>
				</label>
				<label class="ss-field">
					<span class="ss-field-label">หมายเหตุ</span>
					<input
						v-model="ticket.remarks"
						class="ss-input"
						placeholder="เช่น เศษนำไปเทที่ ..."
						:disabled="readonly"
					/>
				</label>
			</div>
			<template v-if="!readonly" #footer>
				<div class="ss-sheet-actions">
					<button
						v-if="!ticket?._new"
						type="button"
						class="ss-btn ss-btn--danger"
						@click="remove_ticket"
					>
						<Icon name="trash" :size="18" />
					</button>
					<button
						v-if="ticket?._new"
						type="button"
						class="ss-btn ss-btn--ghost ss-btn--block ss-btn--lg"
						:disabled="!ticket?.ticket_no || !ticket?.qty"
						@click="save_ticket(true)"
					>
						เพิ่มแล้วคันต่อไป
					</button>
					<button
						type="button"
						class="ss-btn ss-btn--primary ss-btn--block ss-btn--lg"
						:disabled="!ticket?.ticket_no || !ticket?.qty"
						@click="save_ticket(false)"
					>
						{{ ticket?._new ? "เพิ่มตั๋ว" : "บันทึก" }}
					</button>
				</div>
			</template>
		</Sheet>

		<Sheet :open="!!new_supplier" title="สร้างผู้ขาย / แพลนท์" @close="new_supplier = null">
			<div v-if="new_supplier" class="ss-form">
				<label class="ss-field">
					<span class="ss-field-label">ชื่อผู้ขาย<em>*</em></span>
					<input
						ref="supplier_input"
						v-model="new_supplier.supplier_name"
						class="ss-input"
						placeholder="เช่น ซีแพค แพลนท์บางนา"
					/>
				</label>
				<div class="ss-field">
					<span class="ss-field-label">ประเภท</span>
					<Segmented v-model="new_supplier.supplier_type" :options="SUPPLIER_TYPES" />
				</div>
				<div class="ss-form-row">
					<label class="ss-field">
						<span class="ss-field-label">เลขประจำตัวผู้เสียภาษี</span>
						<input
							v-model="new_supplier.tax_id"
							class="ss-input"
							inputmode="numeric"
							maxlength="13"
							placeholder="ไม่บังคับ"
						/>
					</label>
					<label class="ss-field">
						<span class="ss-field-label">รหัสสาขา</span>
						<input
							v-model="new_supplier.branch_code"
							class="ss-input"
							inputmode="numeric"
							maxlength="5"
							placeholder="สำนักงานใหญ่ = 00000"
						/>
					</label>
				</div>
				<p class="ss-note-line is-muted">บัญชีจะตรวจข้อมูลและเติมที่อยู่ภายหลัง</p>
			</div>
			<template #footer>
				<button
					type="button"
					class="ss-btn ss-btn--primary ss-btn--block ss-btn--lg"
					:disabled="!new_supplier?.supplier_name?.trim() || creating_supplier"
					@click="create_supplier"
				>
					สร้างและเลือก
				</button>
			</template>
		</Sheet>

		<!-- ยืนยันการเท: ยืนยันแล้วแก้ในแอปไม่ได้ ให้ตรวจสรุปอีกครั้งกันกดพลาด -->
		<Sheet :open="confirming" title="ยืนยันการเทคอนกรีต" @close="confirming = false">
			<div class="ss-facts">
				<div class="ss-fact">
					<span>งาน</span><b>{{ [doc.wbs, doc.task_name].filter(Boolean).join(" ") }}</b>
				</div>
				<div v-if="doc.location" class="ss-fact"><span>ตำแหน่ง</span><b>{{ doc.location }}</b></div>
				<div class="ss-fact"><span>วันที่เท</span><b>{{ thai_date(doc.date, { year: "full" }) }}</b></div>
				<div class="ss-fact">
					<span>คอนกรีต</span
					><b
						>{{ doc.concrete_item_name
						}}<template v-if="doc.supplier_name"> · {{ doc.supplier_name }}</template></b
					>
				</div>
				<div class="ss-fact">
					<span>ปริมาณรวม</span><b>{{ num(total) }} คิว · {{ doc.tickets.length }} คัน</b>
				</div>
				<div v-if="employer_total" class="ss-fact">
					<span>ผู้ว่าจ้างจัดหา</span><b>{{ num(employer_total) }} คิว</b>
				</div>
				<div v-if="Number(doc.planned_qty)" class="ss-fact">
					<span>ตามแบบ</span><b>{{ num(doc.planned_qty) }} คิว</b>
				</div>
			</div>
			<p class="ss-note-line">ยืนยันแล้วแก้ไขหรือเพิ่มตั๋วรถในแอปไม่ได้ ตรวจจำนวนให้ถูกต้องก่อนกดยืนยัน</p>
			<template #footer>
				<div class="ss-sheet-actions">
					<button
						type="button"
						class="ss-btn ss-btn--primary ss-btn--block ss-btn--lg"
						:disabled="saving"
						@click="confirm_submit"
					>
						<span v-if="saving" class="ss-spinner"></span>
						ยืนยัน
					</button>
					<button
						type="button"
						class="ss-btn ss-btn--ghost ss-btn--block"
						:disabled="saving"
						@click="confirming = false"
					>
						กลับไปตรวจ
					</button>
				</div>
			</template>
		</Sheet>
	</div>
</template>

<script setup>
import FormHead from "../../../shared/components/FormHead.vue";
import { LABELS, can_duplicate, doc_menu, duplicate_doc, step_actions } from "../../../shared/form_actions.js";
import { computed, inject, nextTick, reactive, ref } from "vue";
import DateInput from "../../../shared/components/DateInput.vue";
import Icon from "../../../shared/components/Icon.vue";
import TopBar from "../../../shared/components/TopBar.vue";
import Skeleton from "../../../shared/components/Skeleton.vue";
import Sheet from "../../../shared/components/Sheet.vue";
import DeleteSheet from "../../../shared/components/DeleteSheet.vue";
import Stepper from "../../../shared/components/Stepper.vue";
import Picker from "../../../shared/components/Picker.vue";
import { use_wide } from "../../../shared/table.js";
import { lab_on } from "../../../shared/mobile/lab.js";
import WorkPour from "../../mobile/WorkPour.vue";
import TimeInput from "../../../shared/components/TimeInput.vue";
import Segmented from "../../../shared/components/Segmented.vue";
import {
	back,
	call,
	celebrate,
	go,
	now_time,
	num,
	post,
	short_time,
	show_error,
	state,
	thai_date,
	toast,
	today,
	vibrate,
	boot,
} from "../../../shared/api.js";

const reload_summary = inject("reload_summary");
const params = state.route.params;
let key = 0;

const setup = ref(null);
const saving = ref(false);
const ticket = ref(null);
const ticket_input = ref(null);
const doc = reactive({
	name: null,
	docstatus: 0,
	wbs: null,
	task_name: "",
	location: "",
	date: today(),
	concrete_item: null,
	concrete_item_name: "",
	supplier: null,
	supplier_name: "",
	employer_supplied: 0,
	planned_qty: null,
	remarks: "",
	tickets: [],
});

const readonly = computed(() => doc.docstatus !== 0 || doc.can_write === false);
// จอแคบ + ใบที่บันทึกแล้ว: ย่อหัวใบเป็นบรรทัดสรุป ให้ตั๋วรถและปุ่มเพิ่มตั๋วขึ้นมาใกล้มือ (กดสรุปเพื่อแก้)
const split = use_wide(1180);
const head_open = ref(false);
const compact = computed(() => !!doc.name && !split.value && !head_open.value);
const deleting = ref(false);
const total = computed(() => doc.tickets.reduce((s, t) => s + (Number(t.qty) || 0), 0));
// ค่าที่บันทึกล่าสุด: ต่างจากนี้ = ยังไม่บันทึก (หัวฟอร์มแสดงปุ่มบันทึกก่อนยืนยัน)
const saved = ref("");
const snapshot = () => JSON.stringify({ ...doc, tickets: doc.tickets.map(({ _key, ...t }) => t) });
const dirty = computed(() => snapshot() !== saved.value);

const plan_pct = computed(() =>
	doc.planned_qty ? Math.round((total.value / doc.planned_qty) * 100) : 0
);

// หัวฟอร์ม: ร่าง → บันทึก → ยืนยัน (จำนวนคิวอยู่ที่ summary ของหัวฟอร์มแล้ว)
const actions = computed(() =>
	step_actions({
		stage: readonly.value ? "done" : "draft",
		is_new: !doc.name,
		dirty: dirty.value,
		save: !readonly.value && (() => save(0)),
		submit: !readonly.value &&
			boot.can.concrete_submit && {
				label: LABELS.confirm,
				disabled: !doc.tickets.length,
				run: ask_confirm,
			},
	})
);
const menu = computed(() =>
	doc_menu({
		duplicate:
			doc.name &&
			can_duplicate("Concrete Usage") &&
			(() => duplicate_doc("Concrete Usage", doc.name, "concrete-form")),
		refresh: doc.name && load,
		desk: boot.desk ? ["Concrete Usage", doc.name] : null,
		remove: doc.can_delete && (() => (deleting.value = true)),
	})
);

// ผู้ขาย/แพลนท์ที่ยังไม่มีในระบบ: สร้างข้อมูลย่อจากหน้างาน (store_app.quick_create_supplier)
const SUPPLIER_TYPES = [
	{ value: "Company", label: "นิติบุคคล" },
	{ value: "Individual", label: "บุคคลธรรมดา" },
];
const new_supplier = ref(null);
const supplier_input = ref(null);
const creating_supplier = ref(false);

function open_new_supplier(txt) {
	new_supplier.value = { supplier_name: txt || "", supplier_type: "Company", tax_id: "", branch_code: "" };
	nextTick(() => setTimeout(() => supplier_input.value?.focus(), 320));
}

async function create_supplier() {
	creating_supplier.value = true;
	try {
		const r = await post("quick_create_supplier", { project: state.project.name, ...new_supplier.value });
		doc.supplier = r.value;
		doc.supplier_name = r.label;
		new_supplier.value = null;
		toast(r.existing ? `มี “${r.label}” อยู่แล้ว เลือกให้แล้ว` : `สร้าง “${r.label}” แล้ว`);
	} catch (e) {
		show_error(e);
	} finally {
		creating_supplier.value = false;
	}
}

function new_ticket() {
	const last = doc.tickets[doc.tickets.length - 1];
	const next_no =
		last && /^\d+$/.test(last.ticket_no)
			? String(Number(last.ticket_no) + 1).padStart(last.ticket_no.length, "0")
			: "";
	ticket.value = {
		_new: true,
		_key: ++key,
		ticket_no: next_no,
		vehicle_no: "",
		arrive_time: now_time(),
		finish_time: "",
		qty: last?.qty || 5,
		slump: last?.slump || null,
		samples: null,
		employer_supplied: doc.employer_supplied,
		remarks: "",
	};
	nextTick(() => setTimeout(() => ticket_input.value?.focus(), 320));
}

function edit_ticket(t) {
	ticket.value = { ...t, _new: false };
}

function save_ticket(next) {
	const t = ticket.value;
	if (doc.tickets.some((x) => x._key !== t._key && x.ticket_no === t.ticket_no)) {
		show_error(new Error(`เลขตั๋ว ${t.ticket_no} ซ้ำกับตั๋วอื่นในใบนี้`));
		return;
	}
	vibrate(10);
	const index = doc.tickets.findIndex((x) => x._key === t._key);
	const clean = { ...t, _new: false };
	if (index >= 0) doc.tickets.splice(index, 1, clean);
	else doc.tickets.push(clean);
	ticket.value = null;
	if (next) {
		toast(`เพิ่มตั๋ว ${clean.ticket_no} แล้ว`);
		new_ticket();
	}
}

function remove_ticket() {
	doc.tickets = doc.tickets.filter((x) => x._key !== ticket.value._key);
	ticket.value = null;
}

const confirming = ref(false);
const employer_total = computed(() =>
	doc.tickets.reduce((s, t) => s + (t.employer_supplied ? Number(t.qty) || 0 : 0), 0)
);
const missing = () => !doc.wbs || !doc.concrete_item || !doc.date;

// ปุ่มยืนยันที่หัวฟอร์ม: ตรวจช่องที่ต้องกรอกก่อน แล้วเปิด sheet สรุปให้ยืนยันอีกครั้ง
function ask_confirm() {
	if (missing()) {
		show_error(new Error("กรอกงาน (WBS) วันที่ และชนิดคอนกรีตก่อน"));
		return;
	}
	confirming.value = true;
}
async function confirm_submit() {
	await save(1);
	confirming.value = false;
}

async function save(submit) {
	if (missing()) {
		show_error(new Error("กรอกงาน (WBS) วันที่ และชนิดคอนกรีตก่อน"));
		return;
	}
	saving.value = true;
	try {
		const result = await post("save_concrete", {
			project: state.project.name,
			submit,
			data: {
				...doc,
				tickets: doc.tickets.map(({ _key, _new, ...t }) => t),
			},
		});
		reload_summary();
		if (submit) {
			await celebrate("บันทึกคอนกรีตแล้ว", `${num(total.value)} คิว · ${result.name}`);
			back("concrete");
		} else {
			doc.name = result.name;
			saved.value = snapshot();
			show_saved();
			if (!params.name) go("concrete-form", { name: result.name }, { replace: true });
		}
	} catch (error) {
		show_error(error);
	} finally {
		saving.value = false;
	}
}

function show_saved() {
	toast("บันทึกร่างแล้ว", "success");
}

// ชนิดคอนกรีต = Item ในกลุ่มคอนกรีตผสมเสร็จ (ที่เคยใช้ในโครงการขึ้นก่อน) ไม่ค้น Item ทั้งระบบ
function search_concrete(txt) {
	return call("search_concrete", { project: state.project.name, txt });
}

async function load() {
	try {
		const [s, existing] = await Promise.all([
			call("get_concrete_setup", { project: state.project.name }),
			params.name ? call("get_concrete_doc", { name: params.name }) : null,
		]);
		if (existing) {
			Object.assign(doc, existing, {
				// ไม่ได้กรอกแผน (เก็บเป็น 0) = ช่องว่าง ไม่ใช่แผน 0 คิว
				planned_qty: existing.planned_qty || null,
				tickets: (existing.tickets || []).map((t) => ({ ...t, _key: ++key })),
			});
		} else {
			if (s.suppliers.length) {
				doc.supplier = s.suppliers[0].value;
				doc.supplier_name = s.suppliers[0].label;
			}
			if (s.items.length) {
				doc.concrete_item = s.items[0].value;
				doc.concrete_item_name = s.items[0].label;
			}
		}
		setup.value = s;
		saved.value = existing ? snapshot() : "";
	} catch (error) {
		show_error(error);
		back("concrete");
	}
}
const mobile = reactive({ doc, setup, readonly, head_open, total, employer_total, plan_pct, search_concrete, open_new_supplier, new_ticket, edit_ticket });
load();
</script>
