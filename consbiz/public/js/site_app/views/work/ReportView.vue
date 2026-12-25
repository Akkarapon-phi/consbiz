<template>
	<div>
		<TopBar
			:title="kind.label"
			:subtitle="params.name"
			back_to="reports"
			:back_params="doc ? { day: doc.date } : {}"
		/>

		<div class="ss-content">
			<div v-if="setup" class="ss-rv-stick">
			<FormHead
				model-value="main"
				:tabs="[{ value: 'main', label: kind.label }]"
				:actions="actions"
				:menu="menu"
				:busy="busy"
				:on-print="setup.pdf_url ? () => printer?.print() : null"
			/>
			</div>
			<Skeleton v-if="!setup" :rows="3" />
			<!-- มือถือแบบใหม่ -->
			<WorkReportView v-else-if="lab_on" :m="mobile" />
			<div v-else class="ss-split ss-split--stack">
				<div class="ss-split-main">
					<div class="ss-doc-head ss-rv-strip">
						<div class="ss-facts ss-facts--grid">
							<div class="ss-fact">
								<span>สถานะรายงาน</span>
								<b><span class="ss-tag" :class="`tone-${status.tone}`">{{ status.label }}</span></b>
							</div>
							<div class="ss-fact"><span>วันที่รายงาน</span><b>{{ long_date(doc.date) }}</b></div>
							<div class="ss-fact">
								<span>{{ is_report ? "ผู้ควบคุมงาน" : "ผู้ขออนุมัติ" }}</span>
								<b>{{
									(is_report ? doc.supervisor_name : doc.requested_by) || setup.owner_name
								}}</b>
							</div>
							<div v-if="is_report" class="ss-fact">
								<span>สภาพอากาศ</span><b>{{ doc.weather || "–" }}</b>
							</div>
							<div v-else class="ss-fact">
								<span>เวลาทำงาน</span><b>{{ doc.start_time }}–{{ doc.end_time }} น.</b>
							</div>
							<div v-if="is_report && doc.weather_periods?.length" class="ss-fact">
								<span>ช่วงเวลาที่{{ doc.weather }}</span>
								<b v-for="(w, i) in doc.weather_periods" :key="i" class="ss-weather-line">{{ weather_line(w) }}</b>
							</div>
							<div v-if="is_report" class="ss-fact">
								<span>ผลกระทบต่องาน</span>
								<b>{{
									doc.has_weather_impact
										? `มี · หยุดงาน ${num(doc.weather_lost_hours)} ชม.${doc.weather_impact ? ` (${doc.weather_impact})` : ""}`
										: doc.weather_impact || "ไม่มี"
								}}</b>
							</div>
							<div v-if="!is_report" class="ss-fact">
								<span>ผู้อนุมัติ</span><b>{{ doc.approver_name || doc.approver }}</b>
							</div>
							<div v-if="doc.daily_request" class="ss-fact">
								<span>ตามคำขอ</span>
								<b
									><button
										type="button"
										class="ss-link"
										@click="go('report-view', { kind: 'drq', name: doc.daily_request })"
									>
										{{ doc.daily_request }}
									</button></b
								>
							</div>
						</div>
						<div v-if="doc.status === 'Rejected'" class="ss-notice tone-rose">
							<Icon name="ban" :size="22" />
							<div>
								<div class="ss-notice-title">ไม่อนุมัติ</div>
								<div class="ss-notice-text">{{ doc.rejection_reason }}</div>
							</div>
						</div>
					</div>

					<div class="ss-kcards ss-rv-kpis">
						<template v-if="doc.docstatus === 1 || !is_report">
							<KpiCard
								:label="is_report ? 'ผลงานวันนี้' : 'จะเพิ่มขึ้น'"
								:value="`+${pct(is_report ? doc.today_progress : doc.planned_progress)}`"
								unit="%"
								note="ของทั้งโครงการ"
								icon="trending"
								tone="orange"
							/>
							<KpiCard
								:label="is_report ? 'ผลงานสะสม' : 'คาดว่าสะสม'"
								:value="pct(is_report ? doc.cumulative_progress : doc.expected_progress)"
								unit="%"
								note="รวมผลงานถึงวันนี้"
								icon="gantt"
								tone="blue"
							/>
							<KpiCard
								label="แผนสะสม"
								:value="pct(doc.baseline_progress)"
								unit="%"
								:note="`${variance >= 0 ? 'เร็วกว่าแผน' : 'ช้ากว่าแผน'} ${pct(Math.abs(variance))}%`"
								icon="clock"
								:tone="variance < 0 ? 'rose' : 'green'"
							/>
						</template>
						<KpiCard label="บุคลากร" :value="labour_total" unit="คน" :note="`${doc.labour.length} ตำแหน่ง`" icon="users" tone="blue" :zero="!labour_total" />
						<KpiCard label="เครื่องจักร" :value="equipment_total" unit="คัน" :note="`${doc.equipment.length} ประเภท`" icon="truck" tone="teal" :zero="!equipment_total" />
					</div>

					<!-- การ์ดเรียงและตั้งชื่อตามแท็บของหน้าแก้ไข (STEP_LABELS ตรงกับ STEPS ใน ReportForm.vue) ดินสอ = เปิดหน้าแก้ไขที่แท็บนั้น -->
					<section class="ss-rv-card">
						<header class="ss-rv-card-head">
							<div>
								<h2>{{ STEP_LABELS.items }}</h2>
								<p>ความก้าวหน้ารายรายการ</p>
							</div>
							<span class="ss-rv-card-tools">
								<span class="ss-count">{{ doc.items.length }} รายการ</span>
								<button v-if="setup.editable" type="button" class="ss-icon-btn" :title="`แก้ไข${STEP_LABELS.items}`" :aria-label="`แก้ไข${STEP_LABELS.items}`" @click="edit_step('items')">
									<Icon name="pen" :size="16" />
								</button>
							</span>
						</header>
						<div class="ss-rv-legend">
							<span><i class="is-prev"></i>ก่อนหน้า</span><span><i class="is-today"></i>วันนี้</span>
						</div>
						<ul class="ss-rv-rows">
							<li v-for="row in doc.items" :key="row.wbs" class="ss-rv-row">
								<div class="ss-rv-row-main">
									<i class="ss-wbs">{{ row.wbs }}</i>
									<span class="ss-rv-row-name">
										<b :title="row.item_name">{{ row.item_name }}</b>
										<small>{{ row.group_path }}</small>
										<span v-if="row.location || row.remarks" class="ss-rv-row-remark">{{
											[row.location, row.remarks].filter(Boolean).join(" · ")
										}}</span>
									</span>
								</div>
								<div class="ss-rv-row-bar">
									<div class="ss-plan-bar ss-plan-bar--sm" role="img" :aria-label="`ก่อนหน้า ${pct(row.previous_percent)}% วันนี้ ${pct(row.percent)}%`">
										<span class="ss-rv-bar-prev" :style="{ width: `${clamp(row.previous_percent)}%` }"></span>
										<span class="ss-rv-bar-today" :style="{ left: `${clamp(row.previous_percent)}%`, width: `${Math.min(clamp(row.percent), 100 - clamp(row.previous_percent))}%` }"></span>
									</div>
									<span class="ss-rv-bar-text">
										<span>สะสม {{ pct(Number(row.previous_percent) + Number(row.percent)) }}%</span>
										<span>วันนี้ +{{ pct(row.percent) }}%</span>
									</span>
								</div>
								<div class="ss-rv-row-qty">
									<b>{{ row.boq_qty ? num(row.qty) : `${pct(row.percent)}%` }}</b>
									<small>{{ row.boq_qty ? row.uom : "งานเหมา" }}</small>
								</div>
								<div v-for="g in sub_works(row.wbs)" :key="g.key" class="ss-rv-seg">
									<small v-if="g.title" class="ss-rv-seg-name">{{ g.title }}</small>
									<small v-if="g.note" class="ss-rv-seg-name">{{ g.note }}</small>
									<div v-if="g.photos.length" class="ss-rv-row-photos">
										<a v-for="p in g.photos" :key="p.image" :href="p.image" :title="p.caption" @click.prevent="open_photo(g.photos, p, `${row.wbs} ${row.item_name}${g.title ? ` · ${g.title}` : ''}`)">
											<img :src="p.image" :alt="p.caption || 'รูปถ่ายงาน'" loading="lazy" />
										</a>
									</div>
								</div>
							</li>
						</ul>
					</section>

					<section class="ss-rv-card">
						<header class="ss-rv-card-head">
							<div>
								<h2>{{ STEP_LABELS.resources }}</h2>
								<p>{{ labour_total }} คน · {{ equipment_total }} คัน</p>
							</div>
							<button v-if="setup.editable" type="button" class="ss-icon-btn" :title="`แก้ไข${STEP_LABELS.resources}`" :aria-label="`แก้ไข${STEP_LABELS.resources}`" @click="edit_step('resources')">
								<Icon name="pen" :size="16" />
							</button>
						</header>
						<div class="ss-rv-pair">
							<div>
								<h3 class="ss-rv-subhead">บุคลากร <span class="ss-section-total">{{ labour_total }} คน</span></h3>
								<ul v-if="doc.labour.length" class="ss-rv-list">
									<li v-for="r in doc.labour" :key="r.role"><span>{{ r.role }}</span><b>{{ r.qty }} คน</b></li>
								</ul>
								<div v-else class="ss-muted">ไม่ได้ระบุ</div>
							</div>
							<div>
								<h3 class="ss-rv-subhead">เครื่องจักร <span class="ss-section-total">{{ equipment_total }} คัน</span></h3>
								<ul v-if="doc.equipment.length" class="ss-rv-list">
									<li v-for="r in doc.equipment" :key="r.equipment">
										<span>{{ r.equipment }}<small v-if="r.hours"> · {{ num(r.hours) }} ชม.</small></span>
										<b>{{ r.qty }} คัน</b>
									</li>
								</ul>
								<div v-else class="ss-muted">ไม่ได้ระบุ</div>
							</div>
						</div>
					</section>

					<section v-if="text_blocks.length" class="ss-rv-card">
						<header class="ss-rv-card-head">
							<div><h2>{{ STEP_LABELS.notes }}</h2></div>
							<button v-if="setup.editable" type="button" class="ss-icon-btn" :title="`แก้ไข${STEP_LABELS.notes}`" :aria-label="`แก้ไข${STEP_LABELS.notes}`" @click="edit_step('notes')">
								<Icon name="pen" :size="16" />
							</button>
						</header>
						<div v-for="block in text_blocks" :key="block.label">
							<h3 class="ss-rv-subhead">{{ block.label }}</h3>
							<div class="ss-text-block" :class="block.tone && `tone-${block.tone}`">{{ block.text }}</div>
						</div>
					</section>
				</div>
			</div>
		</div>


		<DeleteSheet
			:open="deleting"
			:label="kind.label"
			:name="params.name"
			method="consbiz.site_app.delete_report"
			:args="{ doctype: kind.doctype, name: params.name }"
			@close="deleting = false"
			@deleted="after_delete"
		/>

		<ImageViewer
			:open="viewer.index >= 0"
			:images="viewer.images"
			v-model:index="viewer.index"
			@close="viewer.index = -1"
		/>
		<DocPrint
			v-if="setup?.pdf_url"
			ref="printer"
			:doctype="kind.doctype"
			:name="params.name"
			:title="kind.label"
			:format="setup.print_html?.format"
			:with_copies="false"
			:fast_pdf="!!setup.print_html?.fast_pdf"
			:landscape="!!setup.print_html?.landscape"
			:no_letterhead="!!setup.print_html?.no_letterhead"
			:pdf_url="setup.pdf_url"
		/>

		<Sheet
			:open="rejecting"
			title="ไม่อนุมัติ"
			subtitle="ผู้ขอแก้ไขแล้วส่งขออนุมัติใหม่ได้"
			@close="rejecting = false"
		>
			<label class="ss-field">
				<span class="ss-field-label">เหตุผล<em>*</em></span>
				<textarea
					v-model="reason"
					class="ss-input"
					rows="3"
					placeholder="เช่น ยังไม่ได้รับอนุมัติแบบ ให้เลื่อนไปวันพรุ่งนี้"
				></textarea>
			</label>
			<template #footer>
				<button
					type="button"
					class="ss-btn ss-btn--primary ss-btn--block ss-btn--lg"
					:disabled="busy || !reason.trim()"
					@click="reject"
				>
					ยืนยันไม่อนุมัติ
				</button>
			</template>
		</Sheet>
	</div>
</template>

<script setup>
import FormHead from "../../../shared/components/FormHead.vue";
import { LABELS, doc_menu, step_actions } from "../../../shared/form_actions.js";
import { computed, inject, reactive, ref } from "vue";
import KpiCard from "../../../shared/components/KpiCard.vue";
import Icon from "../../../shared/components/Icon.vue";
import TopBar from "../../../shared/components/TopBar.vue";
import Skeleton from "../../../shared/components/Skeleton.vue";
import Sheet from "../../../shared/components/Sheet.vue";
import { build_line_text, share_photos, share_text } from "../../../shared/line_text.js";
import ImageViewer from "../../../shared/components/ImageViewer.vue";
import DocPrint from "../../../shared/docs/DocPrint.vue";
import DeleteSheet from "../../../shared/components/DeleteSheet.vue";
import { REPORT_KINDS } from "../../sections.js";
import { lab_on } from "../../../shared/mobile/lab.js";
import WorkReportView from "../../mobile/WorkReportView.vue";
import { call, celebrate, desk_url, go, num, post, show_error, state } from "../../../shared/api.js";

const reload_summary = inject("reload_summary");
const params = state.route.params;
const kind = REPORT_KINDS[params.kind] || REPORT_KINDS.dr;
const is_report = kind.doctype === "Daily Report";

const setup = ref(null);
const doc = computed(() => setup.value?.doc);
const busy = ref(false);
const rejecting = ref(false);
const reason = ref("");
const printer = ref(null);

const pct = (value) => (Number(value) || 0).toLocaleString("th-TH", { maximumFractionDigits: 2 });
const MONTHS = [
	"ม.ค.",
	"ก.พ.",
	"มี.ค.",
	"เม.ย.",
	"พ.ค.",
	"มิ.ย.",
	"ก.ค.",
	"ส.ค.",
	"ก.ย.",
	"ต.ค.",
	"พ.ย.",
	"ธ.ค.",
];
const long_date = (value) => {
	const [y, m, d] = String(value).split("-").map(Number);
	return `${d} ${MONTHS[m - 1]} ${y + 543}`;
};

const STATUS = {
	Draft: ["ร่าง", "gray"],
	Pending: ["รออนุมัติ", "amber"],
	Approved: ["อนุมัติแล้ว", "blue"],
	Completed: ["ทำรายงานแล้ว", "green"],
	Rejected: ["ไม่อนุมัติ", "rose"],
};
const status = computed(() => {
	const d = doc.value;
	if (!is_report) {
		const [label, tone] = STATUS[d.status] || [d.status, "gray"];
		return { label, tone };
	}
	return d.docstatus === 1 ? { label: "ส่งแล้ว", tone: "green" } : { label: "ร่าง", tone: "gray" };
});
const variance = computed(() => Number(doc.value?.progress_variance) || 0);
const clamp = (v) => Math.min(Math.max(Number(v) || 0, 0), 100);
// "14:00–15:30 น."
const weather_line = (w) => `${[w.start_time, w.end_time].filter(Boolean).join("–")} น.`;
const photos_of = (wbs) => (doc.value.photos || []).filter((p) => p.wbs === wbs);
// ดูรูปเต็มจอในแอป (ImageViewer) ไล่ดูรูปในกลุ่มเดียวกัน
const viewer = ref({ images: [], index: -1 });
function open_photo(list, photo, label) {
	viewer.value = { images: list.map((p) => ({ image: p.image, caption: p.caption, label })), index: list.indexOf(photo) };
}
// งานย่อยของงาน (ชื่อ · ปริมาณ, หมายเหตุเป็นบรรทัดรอง) พร้อมรูปของงานย่อยนั้น + รูปทั่วไปของงาน (ไม่ผูกงานย่อย) เป็นกลุ่มไม่มีหัว
function sub_works(wbs) {
	const photos = photos_of(wbs);
	const groups = (doc.value.details || [])
		.filter((d) => d.wbs === wbs)
		.map((d) => ({
			key: d.key,
			title: [d.detail, Number(d.qty) ? `${num(d.qty)} ${d.uom || ""}`.trim() : ""]
				.filter(Boolean)
				.join(" · "),
			note: d.remarks || "",
			photos: photos.filter((p) => p.detail_key === d.key),
		}));
	const loose = photos.filter((p) => !p.detail_key || !groups.some((g) => g.key === p.detail_key));
	return loose.length ? [{ key: "", title: "", photos: loose }, ...groups] : groups;
}
// ชื่อการ์ด = ชื่อแท็บของหน้าแก้ไข (ตรงกับ STEPS ใน ReportForm.vue) ดินสอเปิดหน้าแก้ไขที่แท็บนั้น (?step=)
const STEP_LABELS = is_report
	? { items: "งานที่ทำ", resources: "คน/เครื่องจักร", notes: "ปัญหา/หมายเหตุ" }
	: { items: "งานที่จะทำ", resources: "คน/เครื่องจักร", notes: "วัสดุ/ความปลอดภัย" };
const edit_step = (step) => go("report-form", { kind: params.kind, name: doc.value.name, step });
const equipment_total = computed(() => doc.value.equipment.reduce((sum, r) => sum + (Number(r.qty) || 0), 0));
const labour_total = computed(() => doc.value.labour.reduce((sum, r) => sum + (Number(r.qty) || 0), 0));

const text_blocks = computed(() => {
	const d = doc.value;
	return [
		{ label: "ปัญหา / อุปสรรค", text: d.problems, tone: "amber" },
		{ label: "วัสดุที่ต้องใช้", text: d.materials },
		{ label: "มาตรการความปลอดภัย", text: d.safety_measures },
		{ label: "หมายเหตุ", text: d.remarks },
	].filter((b) => b.text);
});

const deleting = ref(false);
// หัวฟอร์ม: รายงานประจำวัน ร่าง → ยืนยัน, คำขออนุมัติ รออนุมัติ → ผู้อนุมัติ: ไม่อนุมัติ / อนุมัติ → ทำรายงานจากคำขอ
const actions = computed(() => {
	const s = setup.value;
	const d = doc.value;
	if (!s) return [];
	const edit = s.editable && {
		label: d.status === "Rejected" ? "แก้ไขแล้วส่งใหม่" : "แก้ไข",
		icon: "pen",
		tone: s.can_submit || s.can_send ? "soft" : "primary",
		run: () => go("report-form", { kind: params.kind, name: d.name }),
	};
	return step_actions({
		stage: s.can_approve ? "pending" : s.editable ? "draft" : "done",
		submit: s.can_approve
			? { label: LABELS.approve, run: approve }
			: s.can_submit && { label: LABELS.confirm, run: submit },
		// คำขอที่บันทึกร่างไว้: ส่งขออนุมัติจากหน้าดู (ต้องมีผู้อนุมัติ ไม่มี = ไปแก้ไขก่อน)
		send: s.can_send && { label: "ส่งขออนุมัติ", icon: "send", run: send },
		reject: s.can_approve && (() => (rejecting.value = true)),
		next: [
			// มือถือแบบใหม่: ส่งรายงานแล้ว งานถัดไปคือส่งต่อในไลน์
			lab_on.value && is_report && d.docstatus === 1 && { label: "ส่งเข้าไลน์", icon: "share", run: () => share_text(line_text()) },
			lab_on.value && is_report && d.docstatus === 1 && line_photos().length && { label: "ส่งรูป", icon: "camera", run: () => share_photos(line_photos(), line_text()) },
			!s.report &&
				s.can_make_report && {
					label: "ทำรายงานจากคำขอนี้",
					icon: "plus",
					run: () => go("report-form", { kind: "dr", name: "new", date: d.date, from: d.name }),
				},
		],
		extra: [!s.can_approve && edit],
	});
});
const line_text = () => build_line_text(params.kind, doc.value, state.project.project_name || state.project.name);
const line_photos = () => [...(doc.value.photos || []), ...(setup.value.extra_photos || [])].map((p) => p.image);
const menu = computed(() => {
	const s = setup.value;
	if (!s) return [];
	return doc_menu({
		items: [
			{
				label: "ส่งข้อความเข้าไลน์",
				icon: "share",
				run: () => share_text(line_text()),
			},
			is_report && {
				label: "ส่งรูปเข้าไลน์ (คัดลอกข้อความไว้ให้)",
				icon: "camera",
				run: () => share_photos(line_photos(), line_text()),
			},
			s.report && {
				label: "เปิดรายงานของคำขอนี้",
				icon: "file",
				run: () => go("report-view", { kind: "dr", name: s.report }),
			},
		],
		refresh: load,
		desk: [kind.doctype, params.name],
		remove: s.can_delete && (() => (deleting.value = true)),
	});
});

function after_delete() {
	reload_summary();
	go("reports", { tab: params.kind === "drq" ? "request" : "report" }, { replace: true });
}

async function load() {
	try {
		setup.value = await call("consbiz.site_app.get_report_form", {
			project: state.project.name,
			doctype: kind.doctype,
			name: params.name,
			view: 1,
		});
	} catch (error) {
		show_error(error);
	}
}

async function run(method, args, title) {
	busy.value = true;
	try {
		await post(method, args);
		await celebrate(title, params.name);
		reload_summary();
		await load();
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
	}
}

const submit = () => run("consbiz.site_app.submit_report", { name: params.name }, "ส่งรายงานแล้ว");
const approve = () => run("consbiz.site_app.approve_request", { name: params.name }, "อนุมัติแล้ว");
const send = () => run("consbiz.site_app.send_request", { name: params.name }, "ส่งขออนุมัติแล้ว");
async function reject() {
	rejecting.value = false;
	await run(
		"consbiz.site_app.reject_request",
		{ name: params.name, reason: reason.value.trim() },
		"ไม่อนุมัติแล้ว"
	);
	reason.value = "";
}

const mobile = reactive({ is_report, setup, doc, status, variance, labour_total, equipment_total, text_blocks, pct, clamp, long_date, weather_line, sub_works, open_photo, edit_step });

load();
</script>
