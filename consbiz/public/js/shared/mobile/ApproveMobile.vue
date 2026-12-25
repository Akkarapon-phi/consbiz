<!-- หน้าอนุมัติบนมือถือแบบใหม่ (แบบ ก ตกลง 2026-12-25): การ์ดสรุป → กองตามเรื่อง แตะกอง = ไล่ทีละใบ (ApproveFlow.vue)
     เมนูล่างชุดเดียวกับ Home พิจารณาแล้ว = ไอคอนนาฬิกา (หน้า approve-done) -->
<template>
	<div>
		<TopBar :title="done ? 'พิจารณาแล้ว' : 'อนุมัติ'" :subtitle="done ? 'ย้อนหลัง 31 วัน' : ''" no_project :back_to="done ? 'approve' : undefined">
			<template v-if="!done" #title><div class="m-home-title"><b>อนุมัติ</b></div></template>
			<template v-if="!done" #search><button type="button" class="ss-icon-btn" aria-label="พิจารณาแล้ว" title="พิจารณาแล้ว" @click="go('approve-done')"><Icon name="history" :size="22" /></button></template>
		</TopBar>
		<div class="m-page m-body ap-mobile">
			<Skeleton v-if="!inbox[mode] && !inbox.failed[mode]" :rows="5" />
			<LoadError v-else-if="inbox.failed[mode]" title="โหลดรายการไม่สำเร็จ" @retry="load(mode)" />
			<div v-else-if="!items.length" class="m-empty"><i><Icon name="check" :size="26" /></i><b>{{ done ? "ยังไม่มีเอกสารที่พิจารณาแล้ว" : "ไม่มีเอกสารรออนุมัติ" }}</b></div>
			<div v-else-if="done" class="m-rows">
				<button v-for="i in items" :key="i.key" type="button" class="m-row" @click="viewing = i">
					<span class="m-line"><b>{{ i.head }}</b><b v-if="i.amount">{{ money(i.amount) }}</b></span>
					<span class="m-line is-sub"><span>{{ KINDS[i.kind].label }} · {{ i.who }}</span><em class="m-status" :class="`is-${i.status?.tone}`">{{ i.status?.label }}</em></span>
				</button>
			</div>
			<template v-else>
				<section class="m-hero">
					<span class="m-hero-label">รอคุณอนุมัติ</span>
					<b class="m-hero-value">{{ items.length }} ใบ</b>
					<span class="m-hero-label">{{ late ? `${late} ใบรอเกิน ${LATE_DAYS} วันแล้ว` : "ยังไม่มีใบไหนรอนาน" }}</span>
					<div class="m-hero-acts"><button type="button" class="m-btn is-act" @click="go('approve-pile', { kind: 'all' })">ไล่ดูทีละใบ เริ่มจากที่รอนาน</button></div>
				</section>
				<section>
					<h2 class="m-home-h">แยกตามเรื่อง</h2>
					<div class="m-rows">
						<button v-for="p in piles" :key="p.kind" type="button" class="m-row m-todo" @click="go('approve-pile', { kind: p.kind })">
							<Icon :name="p.icon" :size="21" />
							<span><b>{{ p.label }}</b><small>{{ p.items.length }} ใบ{{ p.sum ? ` · รวม ${money(p.sum)}` : "" }}</small></span>
							<em class="m-status" :class="{ 'is-rose': p.age > LATE_DAYS }">{{ age_text(p.age) }}</em>
							<Icon name="chevron-right" :size="18" />
						</button>
					</div>
				</section>
			</template>
		</div>
		<ApprovalSheet :item="viewing" history @close="viewing = null" />
	</div>
</template>

<script setup>
import { computed, ref } from "vue";
import Icon from "../components/Icon.vue";
import LoadError from "../components/LoadError.vue";
import Skeleton from "../components/Skeleton.vue";
import TopBar from "../components/TopBar.vue";
import ApprovalSheet from "../approvals/ApprovalSheet.vue";
import { age_text, KINDS, LATE_DAYS } from "../approvals/kinds.js";
import { inbox, items_of, load, piles_of } from "../approvals/inbox.js";
import { use_opened } from "../approvals/use_opened.js";
import { go, money } from "../api.js";

const props = defineProps({ kind: String, name: String, done: Boolean });
const mode = props.done ? "done" : "pending";
const items = computed(() => items_of(mode));
const piles = computed(() => piles_of(items.value));
const late = computed(() => items.value.filter((i) => i.age > LATE_DAYS).length);
const viewing = ref(null);
// จากการแจ้งเตือน: เปิดกองของใบนั้นโดยเริ่มที่ใบนั้น
use_opened(props.name, (i) => go("approve-pile", { kind: i.kind, name: i.row.name }, { replace: true }));
</script>
