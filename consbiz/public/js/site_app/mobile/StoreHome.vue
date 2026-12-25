<!-- สโตร์ หน้าแรก (มือถือแบบใหม่): ของที่ต้องมาส่งวันนี้ → แตะใบที่รถมาถึง → เครื่องมือค้างคืน -->
<template>
	<div>
		<SiteTop title="สโตร์" />
		<div v-if="state.project" class="m-page m-body sf-page">
			<ListState :loading="!s" :ready="!!s" :failed="state.summary_failed.store" @retry="reload">
				<section class="m-hero">
					<span class="m-hero-label">{{ can_receive ? "ของที่ต้องมาส่งวันนี้" : "ใบรับของวันนี้" }}</span>
					<strong class="m-hero-value">{{ can_receive ? s.due_today : s.receipts_today }} ใบ</strong>
					<p v-if="can_receive" class="sf-hero-note">{{ s.late_count ? `เลยกำหนด ${s.late_count} ใบ · ` : "" }}รอรับทั้งหมด {{ s.pending_count }} ใบ</p>
					<div v-if="can_receive || can.issue" class="m-hero-acts">
						<button v-if="can_receive" type="button" class="m-btn is-act" @click="go('receive')"><Icon name="receive" :size="20" />รับของ</button>
						<button v-if="can.issue" type="button" class="m-btn" :class="can_receive ? 'is-light' : 'is-act'" @click="go('issue')"><Icon name="issue" :size="20" />เบิกของ</button>
					</div>
				</section>
				<div v-if="!s.warehouse" class="m-alert sf-flat"><Icon name="alert" :size="20" /><span><b>โครงการนี้ยังไม่มีคลัง</b><small>ให้ออฟฟิศสร้างคลังในหน้าโครงการก่อน จึงรับและเบิกของได้</small></span></div>
				<section v-if="can_receive">
					<h2 class="m-home-h st-between">แตะใบที่รถมาถึง<button v-if="s.pending_count > s.due_soon.length" type="button" class="st-link" @click="go('receive')">ดูทั้งหมด</button></h2>
					<div v-if="s.due_soon.length" class="m-rows"><PendingRow v-for="d in s.due_soon" :key="d.name" :d="d" /></div>
					<div v-else class="m-empty"><i><Icon name="check" :size="26" /></i><b>ไม่มีของรอรับ</b></div>
				</section>
				<section v-if="can.view_borrow || can.borrow">
					<h2 class="m-home-h">เครื่องมือ</h2>
					<div class="m-rows">
						<button type="button" class="m-row m-todo" @click="go('borrow')"><Icon name="wrench" :size="21" /><span><b>{{ s.borrow_count ? `ค้างคืน ${s.borrow_count} ใบ` : "ไม่มีของค้างคืน" }}</b><small>{{ s.overdue_count ? "มีคนยังไม่คืนตามกำหนด" : "ไม่มีใครเลยกำหนด" }}</small></span><em v-if="s.overdue_count" class="m-status is-rose">เลย {{ s.overdue_count }}</em><Icon name="chevron-right" :size="18" /></button>
						<button v-if="can.borrow" type="button" class="m-row m-todo" @click="go('borrow-new')"><Icon name="plus" :size="21" /><span><b>ให้ยืมเครื่องมือ</b><small>ผู้ยืมเซ็นรับบนมือถือ</small></span><Icon name="chevron-right" :size="18" /></button>
					</div>
				</section>
				<div class="m-card sf-nums st-two">
					<button v-if="can.view_receive" type="button" @click="go('receive', { tab: 'done' })"><b>{{ s.receipts_today }}</b>ใบรับวันนี้</button>
					<button v-if="can.view_stock" type="button" @click="go('issue', { tab: 'history' })"><b>{{ s.issues_today }}</b>ใบเบิกวันนี้</button>
				</div>
			</ListState>
		</div>
	</div>
</template>

<script setup>
import { computed, inject } from "vue";
import Icon from "../../shared/components/Icon.vue";
import ListState from "./ListState.vue";
import PendingRow from "./PendingRow.vue";
import SiteTop from "./SiteTop.vue";
import { boot, go, state } from "../../shared/api.js";

const can = boot.can;
const can_receive = can.receive || can.receive_employer;
const s = computed(() => state.summaries.store);
const reload = inject("reload_summary");
// กลับมาหน้านี้ = ตัวเลขใหม่ (เปิดครั้งแรก AppShell โหลดให้แล้ว)
if (state.project && s.value) reload();
</script>
