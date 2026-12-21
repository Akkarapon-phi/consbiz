<!-- ดูเอกสารสารบรรณ (kinds.js) ต้นแบบ = หน้าดูเอกสารโครงการ (ProjectDocView.vue): หัวเอกสาร + ข้อมูล + แถบปุ่มล่าง
     ร่าง = แก้/Submit/ลบ, Submit แล้ว: หนังสือเข้า = เสนออนุมัติ/พิจารณา/ถอนเรื่อง/เปลี่ยนผู้อนุมัติ,
     หนังสือออก = บันทึกสถานะ, ใบนำส่ง = บันทึกการส่ง/รับ + สร้างใบปะหน้า, ใบปะหน้า = พิมพ์ตามขนาดซอง
     หนังสือเข้า/ออก: ไฟล์แนบสำหรับตรวจสอบแสดงในหน้า (SarabanFiles.vue) → เสร็จสิ้น = ปิดเรื่องและลบไฟล์แนบ
     แก้ฉบับ (amend) ใช้ระบบเต็ม -->
<template>
	<div>
		<TopBar :title="kind.label" :subtitle="params.name" :back_to="params.kind">
			<template #status>
				<span v-if="doc" class="ss-tag" :class="`tone-${doc.status_tone}`">{{ doc.status_label }}</span>
				<span v-if="due" class="ss-tag" :class="`tone-${due.tone}`">{{ due.text }}</span>
				<span v-if="age" class="ss-tag tone-gray">{{ age.text }}</span>
			</template>
		</TopBar>

		<div class="ss-content ss-docview">
			<div class="ss-doc-frame">
				<div v-if="view" class="ss-doc-stick">
					<FormHead
						model-value="main"
						:tabs="[{ value: 'main', label: kind.label }]"
						:actions="actions"
						:menu="menu"
						:busy="busy"
						:on-print="
							view.pdf_url
								? () =>
										open_print({
											format: view.print_html?.format,
											fast_pdf: view.print_html?.fast_pdf,
											landscape: view.print_html?.landscape,
											no_letterhead: view.print_html?.no_letterhead,
											url: view.pdf_url,
											title: kind.label,
										})
								: null
						"
					/>
				</div>
				<Skeleton v-if="!view" :rows="4" />
				<div v-else class="ss-doc-sheet ss-doc-sheet--flat">
					<MiniSteps :steps="steps" />
					<div :class="tracked ? 'ss-split' : 'ss-split-main'">
					<div class="ss-split-main">

					<div v-if="waiting_me" class="ss-notice tone-amber">
						<Icon name="alert" :size="22" />
						<div>
							<div class="ss-notice-title">รอคุณพิจารณา</div>
							<div class="ss-notice-text">หนังสือนี้เสนอให้คุณอนุมัติ</div>
						</div>
					</div>

					<div class="ss-doc-cards">
						<section class="ss-doc-card">
							<h2 class="ss-doc-card-title"><Icon :name="kind.icon" :size="18" /> ข้อมูลเอกสาร</h2>
							<dl class="ss-doc-fields ss-doc-fields--flow">
								<div class="is-wide">
									<dt>{{ params.kind === "envelopes" ? "ถึง" : "เรื่อง" }}</dt>
									<dd>{{ heading }}</dd>
								</div>
								<div v-for="f in facts" :key="f.label" :class="{ 'is-grow': f.wide }">
									<dt>{{ f.label }}</dt>
									<dd :class="{ 'is-empty': f.value === '–' }">{{ f.value }}</dd>
								</div>
								<div v-for="b in inline_notes" :key="b.label" class="is-wide">
									<dt>{{ b.label }}</dt>
									<dd class="ss-pre">{{ b.text }}</dd>
								</div>
							</dl>
						</section>

						<section v-if="card_notes.length || view.prints?.length || view.envelopes?.length" class="ss-doc-card">
							<h2 class="ss-doc-card-title"><Icon name="file" :size="18" /> รายละเอียด</h2>
							<dl class="ss-doc-fields">
								<div v-for="b in card_notes" :key="b.label" class="is-wide">
									<dt>{{ b.label }}</dt>
									<dd class="ss-pre">{{ b.text }}</dd>
								</div>
								<div v-if="view.prints?.length" class="is-wide">
									<dt>พิมพ์</dt>
									<dd class="ss-chips">
										<button
											v-for="p in view.prints"
											:key="p.format"
											type="button"
											class="ss-btn ss-btn--soft"
											@click="open_print({ format: p.format, no_letterhead: p.no_letterhead, url: p.url, title: p.format })"
										>
											<Icon name="printer" :size="16" /> {{ p.format }}
										</button>
									</dd>
								</div>
								<div v-if="view.envelopes?.length" class="is-wide">
									<dt>ใบปะหน้าซอง</dt>
									<dd class="ss-chips">
										<button
											v-for="e in view.envelopes"
											:key="e.name"
											type="button"
											class="ss-chip ss-link"
											@click="go('saraban-doc', { kind: 'envelopes', name: e.name })"
										>
											<Icon name="mail" :size="12" /> {{ e.name }}
										</button>
									</dd>
								</div>
							</dl>
						</section>
					</div>

					<SarabanFiles
						v-if="tracked && doc.docstatus < 2"
						:kind="params.kind"
						:name="params.name"
						:files="view.files || []"
						:can-attach="!!view.can_attach"
						:done="is_done"
						@reload="load"
						@updated="(v) => (view = v)"
					/>

					<section v-if="doc.items" class="ss-doc-card">
						<h2 class="ss-doc-card-title">
							<Icon name="layers" :size="18" /> รายการเอกสาร ({{ doc.items.length }})
						</h2>
						<Empty v-if="!doc.items.length" icon="file" title="ไม่มีรายการ" />
						<DataTable v-else :rows="doc.items" :columns="ITEM_COLUMNS" row_key="name">
							<template #description="{ row }">
								<span class="ss-cell-main">{{ row.description || row.reference_name || "—" }}</span>
								<small>{{
									[SOURCE_LABELS[row.reference_doctype] || (row.reference_doctype ? "" : "พิมพ์เอง"), row.document_no]
										.filter(Boolean)
										.join(" · ")
								}}</small>
							</template>
							<template #date="{ row }">{{ row.date ? thai_date(row.date, { year: true }) : "—" }}</template>
							<template #qty="{ row }">{{ row.qty ? `${num(row.qty)} ${row.unit || ""}` : "—" }}</template>
							<template #amount="{ row }">{{ row.amount ? money(row.amount) : "—" }}</template>
						</DataTable>
						<div v-if="items_total" class="ss-fact">
							<span>ยอดรวม</span><b>{{ money(items_total) }}</b>
						</div>
					</section>
					</div>
					<aside v-if="tracked" class="ss-split-side">
						<SarabanFollow ref="follow" :kind="params.kind" :name="params.name" :due_date="doc.due_date" />
					</aside>
					</div>
				</div>
			</div>
		</div>

		<DeleteSheet
			:open="deleting"
			:label="kind.label"
			:name="params.name"
			:method="`${API}.delete_doc`"
			:args="{ kind: params.kind, name: params.name }"
			@close="deleting = false"
			@deleted="after_delete"
		/>

		<!-- ยืนยัน Submit / ยกเลิก / ถอนเรื่อง -->
		<Sheet
			:open="!!confirm"
			:title="confirm?.title"
			:subtitle="params.name"
			@close="confirm = null"
		>
			<p class="ss-note-line">{{ confirm?.text }}</p>
			<template #footer>
				<div class="ss-sheet-actions">
					<button
						type="button"
						class="ss-btn ss-btn--block ss-btn--lg"
						:class="confirm?.danger ? 'ss-btn--danger' : 'ss-btn--primary'"
						:disabled="busy"
						@click="confirm.run"
					>
						{{ confirm?.button }}
					</button>
				</div>
			</template>
		</Sheet>

		<!-- หนังสือเข้า: เลือกผู้อนุมัติ (เสนอ / เปลี่ยน) -->
		<Sheet
			:open="!!choosing"
			:title="choosing === 'propose' ? 'เสนออนุมัติ' : 'เปลี่ยนผู้อนุมัติ'"
			@close="choosing = null"
		>
			<div class="ss-form">
				<div v-if="choosing === 'change' && doc?.approver" class="ss-fact">
					<span>ผู้อนุมัติปัจจุบัน</span><b>{{ doc.approver_name || doc.approver }}</b>
				</div>
				<Picker
					v-model="approver"
					label="ผู้อนุมัติ"
					:options="approver_options"
					required
					empty_text="ไม่มีผู้ใช้ที่มี Role Approver"
				/>
			</div>
			<template #footer>
				<div class="ss-sheet-actions">
					<button
						type="button"
						class="ss-btn ss-btn--primary ss-btn--block ss-btn--lg"
						:disabled="busy || !approver"
						@click="save_approver"
					>
						{{ choosing === "propose" ? "เสนอ" : "บันทึก" }}
					</button>
				</div>
			</template>
		</Sheet>

		<!-- หนังสือเข้า: พิจารณาอนุมัติ -->
		<Sheet
			:open="!!deciding"
			title="พิจารณาอนุมัติ"
			:subtitle="params.name"
			@close="deciding = null"
		>
			<div v-if="deciding" class="ss-form">
				<label class="ss-field">
					<span class="ss-field-label">วันที่<em>*</em></span>
					<DateInput v-model="deciding.approve_date" label="วันที่" />
				</label>
				<label class="ss-field">
					<span class="ss-field-label"
						>หมายเหตุ <small>(ไม่อนุมัติต้องระบุเหตุผล)</small></span
					>
					<textarea v-model="deciding.remark" class="ss-input" rows="3"></textarea>
				</label>
			</div>
			<template #footer>
				<div class="ss-sheet-actions">
					<button
						type="button"
						class="ss-btn ss-btn--danger ss-btn--lg"
						:disabled="busy"
						@click="decide(0)"
					>
						ไม่อนุมัติ
					</button>
					<button
						type="button"
						class="ss-btn ss-btn--primary ss-btn--lg ss-grow"
						:disabled="busy"
						@click="decide(1)"
					>
						อนุมัติ
					</button>
				</div>
			</template>
		</Sheet>

		<!-- แก้หลัง Submit: สถานะหนังสือออก / การส่งของใบนำส่ง -->
		<Sheet
			:open="!!updating"
			:title="update_title"
			@close="updating = null"
		>
			<div v-if="updating" class="ss-form">
				<template v-if="tracked">
					<div v-if="params.kind === 'letters-out'" class="ss-field">
						<span class="ss-field-label">สถานะเอกสาร</span>
						<SelectBox
							v-model="updating.document_status"
							label="สถานะเอกสาร"
							:options="LETTER_OUT_STATUS"
						/>
					</div>
					<label class="ss-field">
						<span class="ss-field-label">กำหนดตอบกลับ</span>
						<DateInput v-model="updating.due_date" label="กำหนดตอบกลับ" clearable />
					</label>
				</template>
				<template v-else>
					<label class="ss-field">
						<span class="ss-field-label">วันที่ส่ง</span>
						<DateInput v-model="updating.sent_date" label="วันที่ส่ง" clearable />
					</label>
					<label class="ss-field">
						<span class="ss-field-label">ผู้รับเอกสาร</span>
						<input v-model="updating.received_by" class="ss-input" />
					</label>
					<label class="ss-field">
						<span class="ss-field-label">วันที่รับ</span>
						<DateInput v-model="updating.received_date" label="วันที่รับ" clearable />
					</label>
				</template>
			</div>
			<template #footer>
				<div class="ss-sheet-actions">
					<button
						type="button"
						class="ss-btn ss-btn--primary ss-btn--block ss-btn--lg"
						:disabled="busy"
						@click="save_update"
					>
						บันทึก
					</button>
				</div>
			</template>
		</Sheet>

		<DocPrint
			v-if="print_job"
			ref="printer"
			:doctype="kind.doctype"
			:name="params.name"
			:title="print_job.title || kind.label"
			:format="print_job.format"
			:fast_pdf="!!print_job.fast_pdf"
			:landscape="!!print_job.landscape"
			:no_letterhead="!!print_job.no_letterhead"
			:pdf_url="print_job.url"
		/>
	</div>
</template>

<script setup>
import SarabanFiles from "./SarabanFiles.vue";
import SarabanFollow from "./SarabanFollow.vue";
import DataTable from "../../../shared/components/DataTable.vue";
import MiniSteps from "../../../shared/components/MiniSteps.vue";
import FormHead from "../../../shared/components/FormHead.vue";
import { LABELS, can_duplicate, doc_menu, duplicate_doc, step_actions } from "../../../shared/form_actions.js";
import { computed, inject, nextTick, ref, watch } from "vue";
import DateInput from "../../../shared/components/DateInput.vue";
import DeleteSheet from "../../../shared/components/DeleteSheet.vue";
import Empty from "../../../shared/components/Empty.vue";
import Icon from "../../../shared/components/Icon.vue";
import DocPrint from "../../../shared/docs/DocPrint.vue";
import Picker from "../../../shared/components/Picker.vue";
import SelectBox from "../../../shared/components/SelectBox.vue";
import Sheet from "../../../shared/components/Sheet.vue";
import Skeleton from "../../../shared/components/Skeleton.vue";
import TopBar from "../../../shared/components/TopBar.vue";
import {
	back,
	call,
	celebrate,
	desk_url,
	go,
	money,
	num,
	post,
	show_error,
	state,
	thai_date,
	today,
} from "../../../shared/api.js";
import {
	API,
	DONE,
	LETTER_OUT_STATUS,
	LI,
	SARABAN_KINDS,
	SOURCE_LABELS,
	recipient_label,
} from "./kinds.js";

const reload_summary = inject("reload_summary");
const params = state.route.params;
const kind = SARABAN_KINDS[params.kind];

const ITEM_COLUMNS = [
	{ key: "description", label: "รายการ", class: "col-flex-party" },
	{ key: "date", label: "วันที่", class: "is-date col-nowrap" },
	{ key: "qty", label: "จำนวน", class: "col-nowrap" },
	{ key: "amount", label: "จำนวนเงิน", class: "is-num col-nowrap" },
];

const view = ref(null);
const doc = computed(() => view.value?.doc);
const busy = ref(false);
const deleting = ref(false);
const confirm = ref(null);
const choosing = ref(null);
const approver = ref(null);
const deciding = ref(null);
const updating = ref(null);
const printer = ref(null);
const print_job = ref(null);
const follow = ref(null);
// ขั้นอนุมัติ/ไฟล์แนบลงประวัติ: โหลดคอลัมน์ติดตามใหม่ทุกครั้งที่ข้อมูลเอกสารเปลี่ยน (ครั้งแรกคอลัมน์โหลดเอง)
watch(view, (now, before) => before && follow.value?.reload());

const date = (value) => (value ? thai_date(value, { year: "full" }) : "–");
const label = (field) => doc.value.labels?.[field] || doc.value[field] || "–";

const heading = computed(() => kind.title(doc.value) || doc.value.name);
const waiting_me = computed(() => !!view.value?.can_decide);

const facts = computed(() => {
	const d = doc.value;
	const list = {
		"letters-in": [
			["เลขที่หนังสือ", d.document_no || "–"],
			["ลงวันที่", date(d.document_date)],
			["ลงรับวันที่", date(d.receive_date)],
			["กำหนดตอบกลับ", date(d.due_date)],
			["ผู้รับ", d.receiver_name || d.receiver || "–"],
			["บริษัท", d.company || "–"],
			["โครงการ", label("project")],
			...(d.approver ? [["ผู้อนุมัติ", d.approver_name || d.approver]] : []),
			...(d.approve_date ? [["วันที่พิจารณา", date(d.approve_date)]] : []),
			...(d.complete_date ? [["วันที่เสร็จสิ้น", date(d.complete_date)]] : []),
		],
		"letters-out": [
			["ลงวันที่", date(d.document_date)],
			["วันที่ส่ง", date(d.sent_date)],
			["ผู้ส่ง", d.sender_name || d.sender || "–"],
			["ผู้รับ", d.receiver || "–"],
			["วันที่รับ", date(d.receive_date)],
			["กำหนดตอบกลับ", date(d.due_date)],
			["บริษัท", d.company || "–"],
			["โครงการ", label("project")],
			...(d.complete_date ? [["วันที่เสร็จสิ้น", date(d.complete_date)]] : []),
		],
		transmittals: [
			["วันที่", date(d.date)],
			["เอกสารถึงวันที่", date(d.to_date)],
			["ประเภทผู้รับ", recipient_label(d.recipient_type)],
			["ผู้รับ", d.recipient_name || label("party")],
			["เรียน", d.contact_person || "–"],
			["บริษัท", d.company || "–"],
			["โครงการ", label("project")],
			...(d.docstatus === 1
				? [
						["วันที่ส่ง", date(d.sent_date)],
						["ผู้รับเอกสาร", d.received_by || "–"],
						["วันที่รับ", date(d.received_date)],
				  ]
				: []),
		],
		envelopes: [
			["วันที่ส่ง", date(d.send_date)],
			["ผู้รับ (ผู้ติดต่อ)", label("receiver")],
			["ผู้ส่ง", [d.sender_name, d.sender_tel].filter(Boolean).join(" โทร ") || "–"],
			["บริษัท", d.company || "–"],
			...(d.reference_name ? [["อ้างอิง", d.reference_name]] : []),
		],
	};
	const wide = ["โครงการ", "ผู้รับ", "ผู้รับ (ผู้ติดต่อ)", "อ้างอิง"];
	return list[params.kind].map(([l, value]) => ({ label: l, value, wide: wide.includes(l) }));
});

const notes = computed(() => {
	const d = doc.value;
	return [
		{
			label: "จาก",
			text: params.kind === "envelopes" && (strip(d.from_display) || d.labels?.from),
		},
		{
			label: "ถึง",
			text: params.kind === "envelopes" && (strip(d.to_display) || d.labels?.to),
		},
		{ label: "หมายเหตุ", text: params.kind === "envelopes" && d.remark },
		{
			label: d.status === LI.REJECTED ? "เหตุผลที่ไม่อนุมัติ" : "หมายเหตุผู้อนุมัติ",
			text: d.approve_remark,
		},
	].filter((b) => b.text);
});
// หนังสือเข้ามีแค่หมายเหตุผู้อนุมัติ: รวมไว้ในการ์ดข้อมูลเอกสาร (ไม่แยกการ์ดรายละเอียด)
const inline_notes = computed(() => (params.kind === "letters-in" ? notes.value : []));
const card_notes = computed(() => (params.kind === "letters-in" ? [] : notes.value));
// ที่อยู่จาก get_address_display เป็น HTML (<br>) แสดงเป็นข้อความหลายบรรทัด
function strip(html) {
	if (!html) return "";
	const box = document.createElement("div");
	box.innerHTML = html.replace(/<br\s*\/?>/gi, "\n");
	return box.textContent.trim();
}

// แถบขั้นตอน (ร่าง = ขั้นแรก ยกเลิก = ขั้นปัจจุบันเป็น error)
function track(labels, current, cancelled) {
	return labels.map((label, i) => ({
		label,
		state: cancelled && i === current ? "error" : i < current ? "done" : i === current ? "current" : "todo",
	}));
}
const steps = computed(() => {
	const d = doc.value;
	if (!d) return [];
	const cancelled = d.docstatus === 2;
	if (params.kind === "letters-in") {
		const at = { [LI.PROPOSE]: 2, [LI.APPROVED]: 4, [LI.REJECTED]: 4, [LI.DONE]: 5 }[d.status] ?? 1;
		const list = ["ร่าง", "ลงรับ", "รออนุมัติ", d.status === LI.REJECTED ? "ไม่อนุมัติ" : "อนุมัติ", "เสร็จสิ้น"];
		const out = track(list, d.docstatus === 0 ? 0 : at, cancelled);
		if (d.status === LI.REJECTED && !cancelled) out[3].state = "error";
		return out;
	}
	if (params.kind === "letters-out") {
		const answered = ["อนุมัติ", "ไม่อนุมัติ"].includes(d.document_status);
		const done = d.document_status === DONE;
		const at = d.docstatus === 0 ? 0 : done ? 5 : answered ? 4 : d.document_status === "พิจารณา" ? 2 : 1;
		return track(["ร่าง", "ส่งแล้ว", "พิจารณา", answered ? d.document_status : "ได้คำตอบ", "เสร็จสิ้น"], at, cancelled);
	}
	if (params.kind === "transmittals") {
		const at = d.docstatus === 0 ? 0 : d.received_date ? 3 : d.sent_date ? 2 : 1;
		return track(["ร่าง", "รอส่ง", "ส่งแล้ว", "รับแล้ว"], at, cancelled);
	}
	return track(["ร่าง", "ส่งแล้ว"], d.docstatus === 0 ? 0 : 1, cancelled);
});

const tracked = computed(() => ["letters-in", "letters-out"].includes(params.kind));
// เสร็จสิ้นแล้ว (หนังสือเข้า status / หนังสือออก document_status) ไฟล์แนบถูกลบแล้ว
const is_done = computed(() => (params.kind === "letters-in" ? doc.value?.status : doc.value?.document_status) === DONE);
// กำหนดตอบกลับ (due_left จาก server: ลบ = เลยกำหนด) เหลือ ≤3 วันเป็นสีส้ม เลยกำหนดเป็นสีแดง
const due = computed(() => {
	const left = doc.value?.due_left;
	if (left == null) return null;
	if (left < 0) return { text: `เลยกำหนด ${-left} วัน`, tone: "rose" };
	if (left === 0) return { text: "ครบกำหนดวันนี้", tone: "amber" };
	return { text: `เหลือ ${left} วัน`, tone: left <= 3 ? "amber" : "gray" };
});

// อายุของเรื่องที่ยังค้าง: หนังสือเข้าที่ยังไม่อนุมัติ นับจากวันลงรับ / หนังสือออกที่ยังไม่ได้คำตอบ นับจากวันส่ง / ใบนำส่งที่ส่งแล้วยังไม่ได้รับ
const age = computed(() => {
	const d = doc.value;
	if (!d || d.docstatus !== 1 || d.due_left != null) return null;
	const since = {
		"letters-in": [LI.APPROVED, LI.REJECTED, LI.DONE].includes(d.status) ? null : d.receive_date,
		"letters-out": ["อนุมัติ", "ไม่อนุมัติ", DONE].includes(d.document_status) ? null : d.sent_date,
		transmittals: d.received_date ? null : d.sent_date,
	}[params.kind];
	if (!since) return null;
	const days = Math.floor((new Date(today()) - new Date(since)) / 86400000);
	if (days < 0) return null;
	const what = { "letters-in": "ค้างมา", "letters-out": "รอคำตอบมา", transmittals: "ส่งแล้วรอรับมา" }[params.kind];
	return { text: days ? `${what} ${days} วัน` : `${what} วันนี้`, late: days >= 7 };
});

const items_total = computed(() =>
	(doc.value.items || []).reduce((sum, r) => sum + (Number(r.amount) || 0), 0)
);
const approver_options = computed(() =>
	(view.value?.approvers || []).filter(
		(a) => choosing.value !== "change" || a.value !== doc.value.approver
	)
);

// หัวฟอร์ม (shared/form_actions.js): ร่าง → ยืนยัน/ลงรับ → (หนังสือเข้า) ส่งอนุมัติ → รออนุมัติ: ดึงกลับ / พิจารณาอนุมัติ
// หนังสือออก/ใบนำส่ง หลังยืนยัน → บันทึกสถานะ/การส่ง → สร้างใบปะหน้า
const actions = computed(() => {
	const v = view.value;
	if (!v) return [];
	const pending = !!(v.can_withdraw || v.can_decide);
	return step_actions({
		stage: v.can_submit || v.can_edit ? "draft" : pending ? "pending" : "done",
		submit: v.can_submit && {
			label: params.kind === "letters-in" ? "ลงรับ" : LABELS.confirm,
			run: () =>
				ask({
					title: params.kind === "letters-in" ? "ลงรับหนังสือ" : `ยืนยัน${kind.label}`,
					text: "ยืนยันแล้วแก้ได้เฉพาะสถานะและวันที่ส่ง-รับ ช่องอื่นต้องยกเลิกแล้วแก้ไขฉบับใหม่",
					button: "ยืนยัน",
					run: () =>
						run(
							() => post(`${API}.submit_doc`, { kind: params.kind, name: params.name }),
							"บันทึกแล้ว"
						),
				}),
		},
		withdraw: v.can_withdraw && {
			run: () =>
				ask({
					title: "ดึงกลับ",
					text: `ดึงเรื่องที่เสนอ ${doc.value.approver_name || doc.value.approver} กลับมา ใช่หรือไม่`,
					button: "ดึงกลับ",
					danger: true,
					run: () => run(() => post(`${API}.withdraw`, { name: params.name }), "ดึงกลับแล้ว"),
				}),
		},
		reject: false,
		cancel: v.can_cancel && {
			run: () =>
				ask({
					title: `ยกเลิก${kind.label}`,
					text: "ยกเลิกแล้วแก้ไม่ได้ ถ้าต้องแก้ ให้แก้ไขฉบับใหม่ (Amend) ในระบบเต็ม",
					button: "ยืนยันยกเลิก",
					danger: true,
					run: () =>
						run(
							() => post(`${API}.cancel_doc`, { kind: params.kind, name: params.name }),
							"ยกเลิกแล้ว"
						),
				}),
		},
		next: [
			v.can_propose && { label: LABELS.send, icon: "send", run: () => choose("propose") },
			v.can_complete && { label: "เสร็จสิ้น", icon: "check", run: ask_complete },
			v.can_update && {
				label: update_title.value,
				run: open_update,
			},
			v.can_envelope && {
				label: "สร้างใบปะหน้า",
				icon: "plus",
				run: () => go("saraban-form", { kind: "envelopes", name: "new", source: params.name }),
			},
		],
		extra: [
			v.can_edit && {
				label: "แก้ไข",
				icon: "pen",
				tone: v.can_submit ? "soft" : "primary",
				run: () => go("saraban-form", { kind: params.kind, name: params.name }),
			},
		],
	}).concat(
		pending && v.can_decide
			? [
					{
						key: "decide",
						label: "พิจารณาอนุมัติ",
						icon: "check",
						tone: "primary",
						onClick: () => (deciding.value = { approve_date: today(), remark: "" }),
					},
			  ]
			: []
	);
});
const menu = computed(() => {
	const v = view.value;
	if (!v) return [];
	return doc_menu({
		items: [v.can_change_approver && { label: "เปลี่ยนผู้อนุมัติ", icon: "user", run: () => choose("change") }],
		duplicate:
			can_duplicate(kind.doctype) &&
			(() => duplicate_doc(kind.doctype, params.name, "saraban-form", { kind: params.kind })),
		refresh: load,
		desk: [kind.doctype, params.name],
		remove: v.can_delete && (() => (deleting.value = true)),
	});
});

function ask(options) {
	confirm.value = options;
}
function ask_complete() {
	const count = view.value.files?.length || 0;
	ask({
		title: "ดำเนินการเสร็จสิ้น",
		text: `บันทึกว่าดำเนินการหนังสือนี้เรียบร้อยแล้ว${count ? ` ไฟล์แนบ ${count} ไฟล์จะถูกลบ (กู้คืนไม่ได้)` : ""}`,
		button: "บันทึกเสร็จสิ้น",
		danger: count > 0,
		run: () => run(() => post(`${API}.complete`, { kind: params.kind, name: params.name }), "ดำเนินการเสร็จสิ้นแล้ว"),
	});
}
function choose(mode) {
	approver.value = null;
	choosing.value = mode;
}
async function open_print(job) {
	print_job.value = job;
	await nextTick();
	printer.value?.print();
}
const update_title = computed(() =>
	params.kind === "transmittals" ? "บันทึกการส่ง" : params.kind === "letters-in" ? "แก้กำหนดตอบกลับ" : "บันทึกสถานะ"
);
function open_update() {
	const d = doc.value;
	updating.value =
		params.kind === "transmittals"
			? {
					sent_date: d.sent_date || today(),
					received_by: d.received_by,
					received_date: d.received_date,
			  }
			: params.kind === "letters-out"
			? { document_status: d.document_status, due_date: d.due_date }
			: { due_date: d.due_date };
}

async function run(task, message) {
	busy.value = true;
	try {
		const updated = await task();
		if (updated?.doc) view.value = updated;
		else await load();
		reload_summary();
		confirm.value = choosing.value = deciding.value = updating.value = null;
		await celebrate(message, params.name);
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
	}
}

function save_approver() {
	const method = choosing.value === "propose" ? "propose" : "change_approver";
	run(
		() => post(`${API}.${method}`, { name: params.name, approver: approver.value }),
		"เสนออนุมัติแล้ว"
	);
}
function decide(approve) {
	const { approve_date, remark } = deciding.value;
	if (!approve && !remark?.trim()) return show_error(new Error("กรุณาระบุเหตุผลที่ไม่อนุมัติ"));
	run(
		() => post(`${API}.decide`, { name: params.name, approve, approve_date, remark }),
		approve ? "อนุมัติแล้ว" : "บันทึกว่าไม่อนุมัติแล้ว"
	);
}
function save_update() {
	run(
		() =>
			post(`${API}.update_submitted`, {
				kind: params.kind,
				name: params.name,
				data: updating.value,
			}),
		"บันทึกแล้ว"
	);
}

function after_delete() {
	reload_summary();
	go(params.kind, {}, { replace: true });
}

async function load() {
	try {
		view.value = await call(`${API}.get_view`, { kind: params.kind, name: params.name });
	} catch (error) {
		show_error(error);
		back(params.kind);
	}
}
load();
</script>
