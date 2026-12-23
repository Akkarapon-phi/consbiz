<!-- หน้าดูเอกสารจัดซื้อบนมือถือแบบใหม่ (ตกลง 2026-12-23): หัวเอกสาร (ไม่มีการ์ด) + ขั้นตอน → แถบเรื่องที่ค้าง → แท็บ รายการ/ข้อมูล/เงื่อนไข/ไฟล์
     ข้อมูล การบันทึก และปุ่มทั้งหมดเป็นของ DocView.vue (m = ค่าที่ส่งมาเป็นก้อนเดียว) หน้านี้แสดงผลอย่างเดียว -->
<template>
	<div class="m-page m-doc">
		<!-- ไม่ใช้การ์ด (ตกลง 2026-12-23): การ์ดกรมท่ามีเฉพาะ Dashboard กับหน้ารายการ -->
		<header class="m-dochead">
			<div class="m-dochead-top">
				<h2>{{ doc.party || doc.title || doc.name }}</h2>
				<em class="m-status" :class="`is-${status.tone}`">{{ status.text }}</em>
			</div>
			<b class="m-dochead-total">{{ money(doc.summary.grand) }}</b>
			<span class="m-dochead-sub">{{ [doc.project_name || doc.project || "ไม่ระบุโครงการ", status.detail].filter(Boolean).join(" · ") }}</span>
			<ol class="m-segs" :style="{ '--n': steps.length }" aria-label="ขั้นตอน">
				<li v-for="s in steps" :key="s.label" :class="`is-${s.state}`" :aria-current="s.state === 'current' ? 'step' : undefined">
					<i><u :style="{ width: `${fill(s)}%` }"></u></i>
					{{ s.label }}<b v-if="s.pct != null && doc.docstatus === 1"> {{ Math.round(Math.min(s.pct, 100)) }}%</b>
				</li>
			</ol>
		</header>

		<div v-for="a in alerts" :key="a.title" class="m-alert" :class="`is-${a.tone}`" role="status">
			<Icon :name="a.icon" :size="22" />
			<span><b>{{ a.title }}</b><small v-if="a.text">{{ a.text }}</small></span>
			<button v-if="a.run" type="button" class="ss-btn ss-btn--primary" :disabled="m.busy" @click="a.run">{{ a.action }}</button>
		</div>

		<div class="m-tabrow">
			<div class="m-tabs" role="tablist" aria-label="หัวข้อ">
				<button v-for="t in tabs" :key="t.value" type="button" role="tab" :aria-selected="tab === t.value" :class="{ 'is-active': tab === t.value }" @click="select($event, t.value)">
					{{ t.label }}<span v-if="t.count">{{ t.count }}</span>
				</button>
			</div>
		</div>

		<div v-if="tab === 'items'" class="m-body" role="tabpanel" aria-label="รายการ">
			<section class="m-rows">
				<button v-for="it in doc.items" :key="it.name" type="button" class="m-row m-item" aria-haspopup="dialog" @click="open_item(it)">
					<span class="m-line"><b>{{ it.item_name || it.item_code }}</b><b>{{ money(it.amount) }}</b></span>
					<span class="m-line is-sub"><span>{{ num(it.qty) }} {{ it.uom }} × {{ money(it.rate) }}</span><span v-if="done_of(it)">{{ done_of(it).label }} {{ num(done_of(it).done) }}/{{ num(it.qty) }}</span></span>
					<span v-if="memo(it)" class="m-memo"><Icon name="message" :size="15" /><span>{{ memo(it) }}</span></span>
					<span v-if="done_of(it)" class="m-bar" :class="{ 'is-full': done_of(it).pct >= 100 }"><u :style="{ width: `${done_of(it).pct}%` }"></u></span>
				</button>
			</section>
			<section v-if="doc.remarks || m.edit[m.remarks_field]" class="m-card">
				<h2>หมายเหตุ</h2>
				<InlineEdit v-if="m.edit[m.remarks_field]" :model-value="doc.remarks" label="หมายเหตุ" add_label="" multiline editable :save="(v) => m.save_field(m.remarks_field, v)"
					><div class="ss-text-block">{{ doc.remarks || "—" }}</div></InlineEdit
				>
				<div v-else class="ss-text-block">{{ doc.remarks }}</div>
			</section>
			<section class="m-card">
				<dl class="m-sum">
					<div v-for="r in doc.summary.rows" :key="r.label"><dt>{{ r.label }}</dt><dd>{{ money(r.value) }}</dd></div>
					<div class="is-grand"><dt>{{ doc.summary.grand_label }}</dt><dd>{{ money(doc.summary.grand) }}</dd></div>
					<div v-for="r in doc.summary.deductions" :key="r.label"><dt>{{ r.label }}</dt><dd>{{ money(r.value) }}</dd></div>
					<div v-if="doc.summary.net !== undefined && doc.summary.net !== doc.summary.grand" class="is-grand"><dt>{{ doc.summary.net_label }}</dt><dd>{{ money(doc.summary.net) }}</dd></div>
					<div v-if="doc.totals.outstanding_amount" class="is-due"><dt>ค้างจ่าย</dt><dd>{{ money(doc.totals.outstanding_amount) }}</dd></div>
				</dl>
				<p v-if="doc.summary.in_words" class="m-words">{{ doc.summary.in_words }}</p>
			</section>
		</div>

		<div v-else-if="tab === 'info'" class="m-body" role="tabpanel" aria-label="ข้อมูล">
			<!-- กลุ่ม ชื่อ และลำดับช่องต้องตรงกับฟอร์ม (DocForm.vue): ช่องว่างแสดง — เพื่อให้ตำแหน่งไม่ขยับ -->
			<section class="m-card">
				<h2><Icon name="file" :size="18" /> ข้อมูลเอกสาร</h2>
				<dl class="m-fields">
					<PurchaseField v-if="m.party_label" class="is-wide" :label="m.party_label" :value="doc.party" />
					<PurchaseField v-if="m.is_mr" class="is-wide" label="เรื่อง" :value="doc.title" :editable="!!m.edit.title" :save="(v) => m.save_field('title', v)" />
					<PurchaseField label="วันที่เอกสาร" :value="doc.date" fieldtype="Date" />
					<PurchaseField label="บริษัท" :value="doc.company" />
					<PurchaseField class="is-wide" label="โครงการ" :value="doc.project_name || doc.project" />
					<PurchaseField v-if="m.has_cost_center" label="ศูนย์ต้นทุน" :value="m.cost_center" />
					<PurchaseField label="ผู้จัดทำ" :value="doc.owner_name" />
				</dl>
				<p v-if="doc.revision" class="m-words">Rev.{{ doc.revision.revision }} · {{ doc.revision.note || "ฉบับตามสัญญาเดิม" }}
					<template v-if="!doc.revision.pending && doc.revision.sent_by_name">· ส่งโดย {{ doc.revision.sent_by_name }} {{ thai_date(doc.revision.sent_on, { year: "full" }) }}</template>
					<template v-for="f in doc.revision.snapshots" :key="f.file_url"> · <a :href="f.file_url" target="_blank" rel="noopener noreferrer">{{ f.file_name }}</a></template>
				</p>
			</section>
			<section class="m-card">
				<h2><Icon name="cart" :size="18" /> รายละเอียดการจัดซื้อ</h2>
				<dl class="m-fields">
					<PurchaseField v-if="doc.purpose" class="is-wide" label="วัตถุประสงค์" :value="doc.purpose" />
					<div>
						<dt>{{ m.due_label }}</dt>
						<dd :class="{ 'is-late': status.late }">
							<InlineEdit
								v-if="m.edit[m.due_field]"
								fieldtype="Date"
								:model-value="doc.due"
								:label="m.due_label"
								:display="thai_date(doc.due, { year: 'full' })"
								:min="doc.date"
								:apply_label="m.item_date_field === m.due_field ? 'ใช้วันนี้กับทุกรายการ' : null"
								required
								editable
								:save="(v, apply) => m.save_field(m.due_field, v, apply)"
							/>
							<template v-else>{{ thai_date(doc.due, { year: "full" }) || "—" }}</template>
						</dd>
					</div>
					<PurchaseField v-for="f in m.fields" :key="f.fieldname" v-bind="f" :editable="!!m.edit[f.fieldname]" :save="(v) => m.save_field(f.fieldname, v)" />
					<PurchaseField v-if="doc.approval" :label="doc.approval.words.who" :value="m.signer_name" />
					<PurchaseField v-if="m.is_mr" label="ผู้ขอซื้อ" :value="doc.request_by" />
				</dl>
			</section>
			<section v-if="m.accounting.length" class="m-card">
				<h2><Icon name="calculator" :size="18" /> บัญชี</h2>
				<dl class="m-fields"><PurchaseField v-for="f in m.accounting" :key="f.label" v-bind="f" /></dl>
			</section>
			<section v-if="has_place" class="m-card"><h2><Icon name="truck" :size="18" /> สถานที่จัดส่ง</h2><PurchaseDelivery :delivery="doc.delivery" /></section>
			<details v-if="m.more_fields.length" class="m-card m-fold">
				<summary>เพิ่มเติม <Icon name="chevron-down" :size="18" /></summary>
				<dl class="m-fields"><PurchaseField v-for="f in m.more_fields" :key="f.fieldname" v-bind="f" :editable="!!m.edit[f.fieldname]" :save="(v) => m.save_field(f.fieldname, v)" /></dl>
			</details>
			<section class="m-card">
				<h2>ความคืบหน้า</h2>
				<ol class="m-events">
					<li v-for="e in events" :key="e.title" :class="`is-${e.state}`">
						<i><Icon :name="e.icon" :size="16" :stroke="2.4" /></i>
						<div>
							<b>{{ e.title }}</b><small v-if="e.text">{{ e.text }}</small>
							<span v-if="e.links?.length" class="m-links"><button v-for="l in e.links" :key="l.name" type="button" @click="m.open_link(l)">{{ l.name }}</button></span>
						</div>
					</li>
				</ol>
			</section>
			<PurchaseViewTab v-if="m.tab_content.address" :tab="m.tab_content.address" :currency="doc.currency" />
		</div>

		<PurchaseViewTab v-else-if="tab === 'terms'" class="m-terms" :tab="m.tab_content.terms" :currency="doc.currency" />
		<!-- ค้างไว้เสมอ (v-show): DocView ย้ายแผงไฟล์/ความเห็นมาไว้ที่นี่ ข้อความที่พิมพ์ค้างไม่หาย -->
		<div v-show="tab === 'files'" ref="rail" class="m-body m-files" role="tabpanel" aria-label="ไฟล์และความเห็น"></div>

		<Sheet :open="!!item" :title="item?.item_name || item?.item_code || ''" :subtitle="item?.item_code" @close="picked = null">
			<div v-if="item" class="m-detail">
				<div class="m-detail-top"><b>{{ money(item.amount) }}</b><span>{{ num(item.qty) }} {{ item.uom }} × {{ money(item.rate) }}</span></div>
				<div v-if="done_of(item)" class="m-qty">
					<dl>
						<div><dt>{{ m.is_mr ? "ขอ" : "สั่ง" }}</dt><dd>{{ num(item.qty) }}</dd></div>
						<div><dt>{{ done_of(item).label }}</dt><dd>{{ num(done_of(item).done) }}</dd></div>
						<div :class="done_of(item).left > 0 ? 'is-left' : 'is-full'"><dt>ค้าง</dt><dd>{{ num(done_of(item).left) }}</dd></div>
					</dl>
					<span class="m-bar" :class="{ 'is-full': done_of(item).pct >= 100 }"><u :style="{ width: `${done_of(item).pct}%` }"></u></span>
				</div>
				<div v-if="memo(item)" class="m-alert is-amber m-memo-full"><span><b>หมายเหตุ</b><RichText :html="item.description" /></span></div>
				<dl class="m-pairs">
					<div v-if="m.item_date_field || item.schedule_date || item.delivery_date">
						<dt>{{ m.item_date_label }}</dt>
						<dd>
							<InlineEdit v-if="m.item_date_field" fieldtype="Date" :model-value="item[m.item_date_field]" :label="m.item_date_label" :display="thai_date(item[m.item_date_field], { year: 'full' })" :min="doc.date" required editable :save="(v) => m.save_item(item, v)" />
							<template v-else>{{ thai_date(item.schedule_date || item.delivery_date, { year: "full" }) }}</template>
						</dd>
					</div>
					<div v-if="item.warehouse"><dt>ส่งเข้าคลัง</dt><dd>{{ item.warehouse }}</dd></div>
					<div v-if="item.custom_wbs"><dt>งาน (WBS)</dt><dd>{{ item.custom_wbs }}</dd></div>
					<div v-if="item.material_request"><dt>จากใบขอซื้อ</dt><dd>{{ item.material_request }}</dd></div>
					<div v-if="item.custom_vat_nocal"><dt>ภาษี</dt><dd>ไม่คิดภาษี</dd></div>
				</dl>
			</div>
		</Sheet>
	</div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from "vue";
import Icon from "../components/Icon.vue";
import InlineEdit from "../components/InlineEdit.vue";
import RichText from "../components/RichText.vue";
import Sheet from "../components/Sheet.vue";
import PurchaseDelivery from "../docs/PurchaseDelivery.vue";
import PurchaseField from "../docs/PurchaseField.vue";
import PurchaseViewTab from "../docs/PurchaseViewTab.vue";
import { html_text, money, num, state, thai_date } from "../api.js";
import { days_to, note } from "./doc_note.js";

const props = defineProps({ m: { type: Object, required: true } });
const emit = defineEmits(["rail"]);
const doc = computed(() => props.m.doc);
const kind = props.m.kind;

const status = computed(() => note(kind, { ...doc.value, ...doc.value.progress, overdue: props.m.overdue }));
// "เสร็จสิ้น" ไม่ใช่งานให้ทำ ตัดออกจากแถบ (ใบยกเลิกมี 2 ขั้น แสดงครบ)
const steps = computed(() => (doc.value.steps.length > 2 ? doc.value.steps.slice(0, -1) : doc.value.steps));
const fill = (s) => (s.state === "todo" ? 0 : s.state === "current" && s.pct != null ? Math.min(s.pct, 100) : 100);

// ---------------------------------------------------------------- รายการ
const DONE = { po: ["received_qty", "รับแล้ว"], mr: ["ordered_qty", "สั่งแล้ว"] };
function done_of(it) {
	let [field, label] = DONE[kind] || [];
	if (kind === "mr" && it.ordered_qty == null) [field, label] = ["received_qty", "รับแล้ว"];
	if (!field || doc.value.docstatus !== 1 || it[field] == null) return null;
	const done = Number(it[field]) || 0;
	const qty = Number(it.qty) || 0;
	return { label, done, left: Math.max(qty - done, 0), pct: qty ? Math.min((done / qty) * 100, 100) : 100 };
}
// ช่องรายละเอียดของรายการ: ERPNext ใส่ชื่อสินค้าให้เอง ข้อความซ้ำชื่อ/รหัสจึงไม่ใช่หมายเหตุ
function memo(it) {
	const text = html_text(it.description).trim();
	return [it.item_name, it.item_code].includes(text) ? "" : text;
}
const picked = ref(null);
const item = computed(() => doc.value.items.find((it) => it.name === picked.value));
const open_item = (it) => (picked.value = it.name);

// ---------------------------------------------------------------- เรื่องที่ค้าง (ไม่มี = ไม่กินที่)
const alerts = computed(() => {
	const d = doc.value;
	const out = [];
	const banner = props.m.approval_banner;
	if (banner && banner.tone !== "green") out.push(banner);
	else if (d.docstatus === 0 && d.approval) out.push({ tone: "amber", icon: "pen", title: `ยังไม่ได้${props.m.submit_word}`, text: `${props.m.submit_word}แล้วเอกสารจึงมีผล` });
	if (d.revision?.pending)
		out.push({
			tone: "amber",
			icon: "alert",
			title: `Rev.${d.revision.revision} รอส่งให้ผู้รับเหมา`,
			text: d.revision.note,
			action: "ส่งแล้ว",
			run: d.revision.can_mark_sent ? props.m.mark_sent : null,
		});
	const late = status.value.late;
	if (props.m.to_receive) {
		const left = d.items.filter((it) => done_of(it)?.left > 0);
		const units = new Set(left.map((it) => it.uom));
		const what = units.size === 1 ? `${num(left.reduce((sum, it) => sum + done_of(it).left, 0))} ${[...units][0]}` : `${left.length} รายการ`;
		const when = d.due ? `${props.m.due_label} ${thai_date(d.due, { year: Math.abs(days_to(d.due)) > 180 })}` : "";
		out.push({ tone: late ? "rose" : "amber", icon: "truck", title: "ยังรับของไม่ครบ", text: [left.length && `ค้างอีก ${what}`, when, late && `เลยมา ${late} วัน`].filter(Boolean).join(" · ") });
	} else if (late) {
		out.push({
			tone: "rose",
			icon: "clock",
			title: `เลย${props.m.due_label}มา ${late} วัน`,
			text: d.totals.outstanding_amount ? `ค้างจ่าย ${money(d.totals.outstanding_amount)} บาท` : "",
		});
	}
	return out;
});

// ---------------------------------------------------------------- ข้อมูล
const LINKS = { รับของ: ["Purchase Receipt", "Stock Entry"], วางบิล: ["Purchase Invoice"], สั่งซื้อ: ["Purchase Order"], ชำระเงิน: ["Payment Entry"] };
const ICONS = { รับของ: "truck", วางบิล: "file", สั่งซื้อ: "cart", ชำระเงิน: "wallet" };
const events = computed(() =>
	steps.value.map((s, i) => {
		const d = doc.value;
		const ap = d.approval;
		let text = "";
		if (i === 0) text = [thai_date(d.date, { year: "full" }), d.owner_name].filter(Boolean).join(" · ");
		else if (i === 1 && ap?.signed_by_name && d.docstatus === 1)
			text = [ap.signed_by_name, ap.signed_on && thai_date(String(ap.signed_on).slice(0, 10), { year: "full" }), ap.proxy_name && `บันทึกแทนโดย ${ap.proxy_name}`].filter(Boolean).join(" · ");
		else if (i === 1 && d.docstatus === 0 && props.m.signer_name) text = `รอ ${props.m.signer_name}`;
		return {
			title: s.pct != null && d.docstatus === 1 ? `${s.label} ${Math.round(Math.min(s.pct, 100))}%` : s.label,
			text,
			state: s.state,
			icon: s.state === "error" ? "x" : ICONS[s.label] || (i ? "check" : "pen"),
			links: (d.after || []).filter((l) => LINKS[s.label]?.includes(l.doctype)),
		};
	})
);
const has_place = computed(() => {
	const d = doc.value.delivery;
	return !!(d?.warehouse || d?.warehouse_name || d?.place?.length);
});

// ---------------------------------------------------------------- แท็บ
const tabs = computed(() =>
	[
		{ value: "items", label: "รายการ", count: doc.value.items.length },
		{ value: "info", label: "ข้อมูล" },
		props.m.tab_content.terms && { value: "terms", label: "เงื่อนไข" },
		{ value: "files", label: "ไฟล์และความเห็น", count: props.m.activity_count },
	].filter(Boolean)
);
// ลิงก์เดิมที่ชี้แท็บของจอใหญ่ (?tab=)
const FROM_URL = { address: "info", more: "info", terms: "terms" };
const wanted = FROM_URL[state.route.params.tab];
const tab = ref(tabs.value.some((t) => t.value === wanted) ? wanted : "items");
function select(event, value) {
	tab.value = value;
	const button = event.currentTarget;
	nextTick(() => button.parentElement.scrollTo({ left: button.offsetLeft - 72, behavior: "smooth" }));
}

const rail = ref(null);
onMounted(() => emit("rail", rail.value));
onBeforeUnmount(() => emit("rail", null));
</script>
