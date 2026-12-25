<!-- เบิกเงิน (แอพพนักงาน): วงเงินเบิกล่วงหน้า → เงินเพื่องาน (ทดรองจ่าย / สำรองจ่าย) → เงินทดรองที่ต้องเคลียร์ ใบเก่าอยู่หน้า คำขอ -->
<template>
	<div>
		<TopBar title="เบิกเงิน" back_to="self-requests" no_project />
		<div class="m-page m-body sf-page">
			<Skeleton v-if="!store.money && !failed" :rows="5" />
			<div v-else-if="!store.money" class="m-alert is-rose sf-flat" role="alert"><Icon name="alert" :size="20" /><span>โหลดข้อมูลไม่สำเร็จ</span><button type="button" @click="load">ลองใหม่</button></div>
			<template v-else>
				<section class="m-hero">
					<span class="m-hero-label">เบิกเงินเดือนล่วงหน้าได้อีก (บาท)</span>
					<strong class="m-hero-value">{{ money(salary.available) }}</strong>
					<p class="sf-hero-note">{{ !salary.base ? "ยังไม่มีข้อมูลเงินเดือน ติดต่อฝ่ายบุคคล" : salary.used ? `วงเงิน ${money(salary.limit)} ยังหักคืนไม่ครบ ${money(salary.used)}` : `วงเงิน ${num(salary.percent)}% ของเงินเดือน` }}</p>
					<button type="button" class="m-btn is-act" :disabled="!salary.base" @click="go('advances', { action: 'Salary Advance' })">เบิกล่วงหน้า</button>
				</section>
				<section v-if="owed.length">
					<h2 class="m-home-h">ต้องเคลียร์</h2>
					<div v-for="r in owed" :key="r.name" class="sf-owe" :class="{ 'is-late': r.overdue }">
						<span>{{ r.purpose }}</span><strong>{{ money(r.unclaimed) }}</strong>
						<small v-if="r.clear_due_date">{{ r.overdue ? "เลยกำหนดตั้งแต่" : "ภายใน" }} {{ thai_date(r.clear_due_date, { year: true }) }}</small>
						<button type="button" class="ss-btn ss-btn--primary" @click="go('advances', { action: 'clear', name: r.name })">เคลียร์ด้วยบิล</button>
					</div>
				</section>
				<section>
					<h2 class="m-home-h">เงินเพื่องาน</h2>
					<div class="m-rows">
						<button v-for="t in WORK" :key="t.action" type="button" class="m-row m-todo" @click="go('advances', { action: t.action })"><Icon :name="t.icon" :size="21" /><span><b>{{ t.label }}</b><small>{{ t.note }}</small></span><Icon name="chevron-right" :size="18" /></button>
					</div>
				</section>
			</template>
		</div>
	</div>
</template>

<script setup>
import { computed, ref } from "vue";
import Icon from "../../shared/components/Icon.vue";
import Skeleton from "../../shared/components/Skeleton.vue";
import TopBar from "../../shared/components/TopBar.vue";
import { go, money, num, show_error, thai_date } from "../../shared/api.js";
import { load_money, store } from "./store.js";

const WORK = [
	{ action: "Expense Advance", label: "เบิกทดรองจ่าย", note: "ขอเงินไปจ่ายให้งาน แล้วเคลียร์ด้วยบิล", icon: "calculator" },
	{ action: "reimburse", label: "เบิกสำรองจ่าย", note: "จ่ายเองไปก่อน ส่งบิลขอเงินคืน", icon: "receive" },
];
const failed = ref(false);
const salary = computed(() => store.money?.salary || {});
const owed = computed(() => (store.money?.advances || []).filter((r) => r.can_clear).sort((a, b) => String(a.clear_due_date || "9").localeCompare(String(b.clear_due_date || "9"))));
async function load() {
	failed.value = false;
	try {
		await load_money();
	} catch (error) {
		failed.value = !store.money;
		show_error(error);
	}
}
load();
</script>
