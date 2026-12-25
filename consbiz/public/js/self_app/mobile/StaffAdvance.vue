<!-- ขอเบิกเงินเดือนล่วงหน้า / เงินทดรองจ่าย (แอพพนักงาน หน้าเดียวจบ): จำนวนเงิน → เอาไปทำอะไร เกินวงเงิน = ส่งได้ แต่ผู้บริหารต้องอนุมัติเพิ่ม -->
<template>
	<div class="ss-has-bar">
		<TopBar :title="title" back_to="advances" no_project />
		<div class="m-page m-body sf-page">
			<Skeleton v-if="!store.money" :rows="4" />
			<template v-else>
				<section>
					<h2 class="m-home-h">เท่าไร (บาท)</h2>
					<MoneyInput v-model="form.amount" class="sf-money" aria-label="จำนวนเงิน (บาท)" placeholder="0.00" />
					<div class="sf-chips"><button v-for="c in chips" :key="c.value" type="button" @click="form.amount = c.value">{{ c.label }}</button></div>
				</section>
				<div v-if="over > 0" class="m-alert sf-flat" role="status"><Icon name="alert" :size="22" /><span><b>เกินวงเงิน {{ money(over) }}</b><small>ส่งได้ แต่ผู้บริหารต้องอนุมัติเพิ่ม</small></span></div>
				<label class="ss-field"><span class="ss-field-label">เอาไปทำอะไร<em>*</em></span><textarea v-model="form.purpose" class="ss-input" rows="2" :placeholder="is_salary ? 'เช่น ค่าเทอมลูก' : 'เช่น ค่าน้ำมันไปรับวัสดุ'"></textarea></label>
				<div v-if="!is_salary" class="ss-field"><span class="ss-field-label">ต้องการเงินภายใน (ถ้ามี)</span><DateInput v-model="form.required_date" :min="today()" clearable /></div>
				<p class="sf-hint">{{ is_salary ? `หักคืนจากเงินเดือน ผู้อนุมัติกำหนดว่าจะหักกี่งวด (1–${store.money.max_installments})` : `ได้เงินแล้วเคลียร์ด้วยบิลภายใน ${store.money.clear_days || 15} วัน` }}</p>
			</template>
		</div>
		<SendBar v-if="store.money" :title="money(amount)" :note="note" label="ส่งขอเบิก" :disabled="!(amount > 0 && form.purpose.trim())" :busy="busy" @send="send" />
	</div>
</template>

<script setup>
import { computed, reactive, ref } from "vue";
import DateInput from "../../shared/components/DateInput.vue";
import Icon from "../../shared/components/Icon.vue";
import MoneyInput from "../../shared/components/MoneyInput.vue";
import Skeleton from "../../shared/components/Skeleton.vue";
import TopBar from "../../shared/components/TopBar.vue";
import SendBar from "../../shared/mobile/SendBar.vue";
import { celebrate, go, money, post, show_error, state, today, use_leave_guard } from "../../shared/api.js";
import { TYPE } from "../../shared/approvals/status.js";
import { load_money, store } from "./store.js";

const type = state.route.params.action;
const is_salary = type === "Salary Advance";
const title = TYPE[type];
const form = reactive({ amount: null, purpose: "", required_date: null });
const busy = ref(false);
const sent = ref(false);
load_money().catch(show_error);
use_leave_guard(() => !sent.value && !!(form.amount || form.purpose.trim()));

const amount = computed(() => Number(form.amount) || 0);
const available = computed(() => store.money?.salary?.available || 0);
const over = computed(() => (is_salary ? amount.value - available.value : 0));
const chips = computed(() => {
	const fixed = (is_salary ? [1000, 3000, 5000] : [500, 1000, 3000]).filter((v) => !is_salary || v < available.value).map((value) => ({ value, label: value.toLocaleString("en-US") }));
	return is_salary && available.value ? [...fixed, { value: available.value, label: "เต็มวงเงิน" }] : fixed;
});
const note = computed(() => {
	if (!is_salary) return "รอผู้อนุมัติ";
	return over.value > 0 ? "รอผู้อนุมัติและผู้บริหาร" : `เบิกแล้วเหลือ ${money(available.value - amount.value)}`;
});

async function send() {
	busy.value = true;
	try {
		const doc = await post("consbiz.self_advance.request_advance", { advance_type: type, amount: form.amount, purpose: form.purpose, required_date: form.required_date || undefined });
		sent.value = true;
		await celebrate("ส่งขอเบิกแล้ว", `${title} ${money(doc.advance_amount)}`);
		go("advances", { action: "advance", name: doc.name }, { replace: true });
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
	}
}
</script>
