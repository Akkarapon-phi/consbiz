<!-- ใบที่ส่งแล้วของพนักงาน (แอพพนักงาน): ใบลา (leave/<เลขที่>) ใบเบิก (advances/advance/<เลขที่>) ใบเคลียร์/สำรองจ่าย (advances/claim/<เลขที่>)
     เรื่องสั้นๆ → ถึงขั้นไหนแล้ว → รายละเอียด ยังไม่พิจารณา = ถอนได้ -->
<template>
	<div :class="{ 'ss-has-bar': row && (row.can_delete || row.can_clear) }">
		<TopBar :title="LABEL" back_to="self-requests" no_project>
			<template #title><div class="m-home-title"><b>{{ row ? view.title : LABEL }}</b><small>{{ name }}</small></div></template>
		</TopBar>
		<div class="m-page m-body sf-page">
			<Skeleton v-if="!row && !missing" :rows="5" />
			<div v-else-if="missing" class="m-empty"><i><Icon name="file" :size="26" /></i><b>{{ missing }}</b><button type="button" class="ss-btn ss-btn--primary" @click="back('self-requests')">กลับไปหน้าคำขอ</button></div>
			<template v-else>
				<header class="sf-dochead"><strong>{{ view.big }}</strong><span>{{ view.sub }}</span></header>
				<section class="m-card">
					<ol class="m-events">
						<li v-for="s in view.steps" :key="s.title" :class="`is-${s.state}`"><i><Icon :name="s.state === 'error' ? 'x' : s.state === 'done' ? 'check' : 'clock'" :size="16" /></i><div><b>{{ s.title }}</b><small>{{ s.note }}</small></div></li>
					</ol>
				</section>
				<div v-if="view.reason" class="m-alert is-rose sf-flat"><Icon name="alert" :size="22" /><span><b>เหตุผลที่ไม่อนุมัติ</b><small>{{ view.reason }}</small></span></div>
				<section v-if="kind === 'claim'">
					<h2 class="m-home-h">บิล</h2>
					<div class="m-rows">
						<component :is="r.receipt ? 'button' : 'div'" v-for="(r, i) in row.expenses" :key="i" :type="r.receipt ? 'button' : undefined" class="m-row m-todo sf-billrow" @click="r.receipt && (photo = i)">
							<img v-if="r.receipt" :src="r.receipt" alt="" loading="lazy" /><Icon v-else name="file" :size="21" /><span><b>{{ r.expense_type }}</b><small>{{ [thai_date(r.expense_date, { year: true }), r.description].filter(Boolean).join(" · ") }}</small></span><b>{{ money(r.amount) }}</b>
						</component>
					</div>
				</section>
				<section v-if="view.facts.length" class="m-card sf-facts"><dl class="m-pairs"><div v-for="f in view.facts" :key="f[0]"><dt>{{ f[0] }}</dt><dd>{{ f[1] }}</dd></div></dl></section>
			</template>
		</div>
		<Teleport v-if="row && (row.can_delete || row.can_clear)" to="#ss-layer">
			<div class="ss-bottom-bar ss-form-bar ap-bar">
				<button v-if="row.can_clear" type="button" class="ss-btn ss-btn--primary ss-btn--lg ss-grow" @click="go('advances', { action: 'clear', name })">เคลียร์ด้วยบิล</button>
				<button v-else type="button" class="ss-btn ss-btn--danger ss-btn--lg ss-grow" :disabled="busy" @click="withdraw"><span v-if="busy" class="ss-spinner"></span><span>ถอน{{ LABEL }}</span></button>
			</div>
		</Teleport>
		<ImageViewer :open="photo !== null" :images="photo === null ? [] : [{ image: row.expenses[photo].receipt, caption: row.expenses[photo].description || row.expenses[photo].expense_type, label: 'รูปบิล' }]" @close="photo = null" />
	</div>
</template>

<script setup>
import { computed, inject, ref } from "vue";
import Icon from "../../shared/components/Icon.vue";
import ImageViewer from "../../shared/components/ImageViewer.vue";
import Skeleton from "../../shared/components/Skeleton.vue";
import TopBar from "../../shared/components/TopBar.vue";
import { ask, back, call, go, money, post, show_error, state, thai_date, toast } from "../../shared/api.js";
import { TYPE } from "../../shared/approvals/status.js";
import { approver_text, days_label, load_leave, load_money, store } from "./store.js";

const params = { ...state.route.params };
const kind = state.route.view === "leave" ? "leave" : params.action;
const name = kind === "leave" ? params.action : params.name;
const LABEL = { leave: "ใบลา", advance: "ใบเบิก", claim: "ใบเบิกค่าใช้จ่าย" }[kind];
const REMOVE = { leave: "consbiz.self_service.delete_leave", advance: "consbiz.self_advance.delete_advance", claim: "consbiz.self_advance.delete_claim" }[kind];
const reload_summary = inject("reload_summary", null);
const missing = ref("");
const busy = ref(false);
const photo = ref(null);
const claim = ref(null);

const listed = computed(() => (kind === "leave" ? store.leave?.applications : kind === "advance" ? store.money?.advances : store.money?.claims)?.find((r) => r.name === name));
const row = computed(() => (kind === "claim" ? claim.value && { ...claim.value, can_delete: listed.value?.can_delete } : listed.value));

async function load() {
	try {
		if (kind === "claim") [claim.value] = await Promise.all([call("consbiz.self_advance.get_claim", { name }), load_money()]);
		else await (kind === "leave" ? load_leave() : load_money());
		if (!row.value) missing.value = "ไม่พบใบนี้ อาจถูกถอนไปแล้ว";
	} catch (error) {
		show_error(error);
		if (!row.value) missing.value = "เปิดใบนี้ไม่ได้";
	}
}
load();

const day = (d) => (d ? thai_date(d, { year: true }) : "");
const step = (title, status, note = "") => ({ title, state: status, note });
const steps_after = (sent, approve, rest) => [step("ส่งแล้ว", "done", day(sent)), approve, ...rest];

const view = computed(() => ({ leave: leave_view, advance: advance_view, claim: claim_view })[kind](row.value));

function leave_view(r) {
	const approve = {
		Open: step("รออนุมัติ", "current", approver_text()),
		Approved: step("อนุมัติแล้ว", "done", r.leave_approver_name || ""),
		Rejected: step("ไม่อนุมัติ", "error", r.leave_approver_name || ""),
		Cancelled: step("ยกเลิกแล้ว", "error"),
	}[r.status] || step(r.status, "current");
	const range = r.from_date === r.to_date ? day(r.from_date) : `${thai_date(r.from_date)} – ${day(r.to_date)}`;
	return {
		title: r.leave_type,
		big: range,
		sub: [days_label(r.total_leave_days), r.half_day ? "ครึ่งวัน" : "", r.description].filter(Boolean).join(" · "),
		steps: steps_after(r.posting_date, approve, []),
		facts: [],
	};
}
function advance_view(r) {
	const salary = r.advance_type === "Salary Advance";
	const cancelled = r.docstatus === 2;
	const approved = r.docstatus === 1;
	const unpaid = ["Unpaid", "Partially Paid"].includes(r.status);
	const approve = cancelled
		? step("ยกเลิกแล้ว", "error")
		: approved
		? step("อนุมัติแล้ว", "done")
		: r.approval === "Rejected"
		? step("ไม่อนุมัติ", "error")
		: step(r.approval === "Pending Executive" ? "รอผู้บริหารอนุมัติ" : "รออนุมัติ", "current", r.over_limit ? "เกินวงเงิน ผู้บริหารต้องอนุมัติด้วย" : "");
	const rest = [];
	if (!cancelled && r.approval !== "Rejected") {
		rest.push(step(approved && !unpaid ? "จ่ายเงินแล้ว" : "บัญชีจ่ายเงิน", approved ? (unpaid ? "current" : "done") : "todo", r.paid_amount ? money(r.paid_amount) : ""));
		if (salary) rest.push(step("หักคืนจากเงินเดือน", approved && !unpaid ? "current" : "todo", approved ? `${r.installments || 1} งวด` : "ผู้อนุมัติกำหนดจำนวนงวด"));
		else rest.push(step(approved && !unpaid && !r.can_clear ? "เคลียร์แล้ว" : "เคลียร์ด้วยบิล", approved && !unpaid ? (r.can_clear ? "current" : "done") : "todo", r.can_clear && r.clear_due_date ? `${r.overdue ? "เลยกำหนด" : "ภายใน"} ${day(r.clear_due_date)}` : ""));
	}
	const facts = [];
	if (r.required_date) facts.push(["ต้องการเงินภายใน", day(r.required_date)]);
	if (!salary && r.paid_amount) facts.push(["เคลียร์แล้ว", money(r.claimed_amount)]);
	if (r.return_amount) facts.push(["คืนเงินแล้ว", money(r.return_amount)]);
	if (r.can_clear) facts.push(["คงค้าง", money(r.unclaimed)]);
	return { title: TYPE[r.advance_type], big: money(r.advance_amount), sub: r.purpose, steps: steps_after(r.posting_date, approve, rest), facts, reason: r.reject_reason };
}
function claim_view(r) {
	const clear = Number(r.total_advance_amount) > 0;
	const approve = r.docstatus === 2 ? step("ยกเลิกแล้ว", "error") : r.docstatus === 1 ? step("อนุมัติแล้ว", "done") : r.reject_reason ? step("ไม่อนุมัติ", "error") : step("รออนุมัติ", "current");
	const rest = r.docstatus === 2 || (r.docstatus === 0 && r.reject_reason) ? [] : [step(r.status === "Paid" ? "เสร็จสิ้น" : clear ? "บัญชีปิดยอด" : "บัญชีจ่ายเงินคืน", r.status === "Paid" ? "done" : r.docstatus === 1 ? "current" : "todo")];
	const facts = [];
	if (clear) facts.push(["ตัดเงินทดรองจ่าย", money(r.total_advance_amount)]);
	if (r.remark) facts.push(["หมายเหตุ", r.remark]);
	return { title: clear ? "เคลียร์เงินทดรอง" : "เบิกสำรองจ่าย", big: money(r.total_claimed_amount), sub: `${(r.expenses || []).length} บิล`, steps: steps_after(r.posting_date, approve, rest), facts, reason: r.reject_reason };
}

async function withdraw() {
	if (!(await ask(`${view.value.title} ${view.value.big}`, { title: `ถอน${LABEL}?`, ok: `ถอน${LABEL}`, cancel: "ไม่ถอน", danger: true }))) return;
	busy.value = true;
	try {
		await post(REMOVE, { name });
		toast(`ถอน${LABEL}แล้ว`, "success");
		reload_summary?.("self");
		back("self-requests");
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
	}
}
</script>
