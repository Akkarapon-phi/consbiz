<!-- เคลียร์เงินทดรองจ่าย (advances/clear/<ใบเบิก>) และเบิกสำรองจ่าย (advances/reimburse): ถ่ายบิลก่อน แล้วใส่ประเภทกับยอดของแต่ละใบ
     แถบล่างบอกทันทีว่าต้องคืนหรือบริษัทจ่ายเพิ่มเท่าไร ทุกใบต้องมีรูป (server ตรวจซ้ำ) -->
<template>
	<div class="ss-has-bar">
		<TopBar :title="title" back_to="advances" no_project>
			<template v-if="advance" #title><div class="m-home-title"><b>{{ title }}</b><small>{{ advance.purpose }}</small></div></template>
		</TopBar>
		<div class="m-page m-body sf-page">
			<Skeleton v-if="!ready" :rows="4" />
			<div v-else-if="clearing && !advance" class="m-empty"><i><Icon name="check" :size="26" /></i><b>ใบนี้เคลียร์แล้ว หรือไม่มีเงินค้าง</b><button type="button" class="ss-btn ss-btn--primary" @click="back('advances')">กลับ</button></div>
			<template v-else>
				<section v-if="advance" class="m-card">
					<div class="sf-between"><span>ใช้ไป <b>{{ money(total) }}</b></span><span>รับมา <b>{{ money(advance.unclaimed) }}</b></span></div>
					<span class="m-bar is-full"><u :style="{ width: `${Math.min(100, (total / advance.unclaimed) * 100)}%` }"></u></span>
				</section>
				<section>
					<h2 class="m-home-h">บิล</h2>
					<article v-for="(r, i) in rows" :key="r.key" class="m-card sf-bill">
						<div class="sf-bill-pic"><img :src="r.preview" :alt="`รูปบิลใบที่ ${i + 1}`" /><span v-if="!r.receipt" class="ss-spinner"></span></div>
						<div class="sf-bill-main">
							<SelectBox v-model="r.expense_type" :options="type_options" placeholder="ค่าอะไร" />
							<MoneyInput v-model="r.amount" class="ss-input" :aria-label="`ยอดเงินบิลใบที่ ${i + 1} (บาท)`" placeholder="ยอดเงิน 0.00" />
						</div>
						<button type="button" class="ss-icon-btn" :aria-label="`ลบบิลใบที่ ${i + 1}`" @click="rows.splice(i, 1)"><Icon name="trash" :size="18" /></button>
						<details><summary>วันที่ {{ thai_date(r.expense_date) }}{{ r.description ? ` · ${r.description}` : "" }}<span>แก้</span></summary>
							<DateInput v-model="r.expense_date" />
							<input v-model="r.description" class="ss-input" aria-label="รายละเอียด" placeholder="รายละเอียด เช่น ไปรับเหล็กที่ร้าน" />
						</details>
					</article>
					<label class="sf-add"><input type="file" accept="image/*" multiple @change="add" /><Icon name="camera" :size="22" /><span>{{ rows.length ? "ถ่ายบิลเพิ่ม" : "ถ่ายบิลใบแรก" }}<small>เลือกหลายรูปพร้อมกันได้</small></span></label>
				</section>
				<label v-if="rows.length" class="ss-field"><span class="ss-field-label">หมายเหตุ (ถ้ามี)</span><textarea v-model="remark" class="ss-input" rows="2"></textarea></label>
			</template>
		</div>
		<SendBar v-if="ready && (!clearing || advance)" :title="money(total)" :note="note" :label="clearing ? 'ส่งเคลียร์' : 'ส่งขอเงินคืน'" :disabled="!can_send" :busy="busy" @send="send" />
	</div>
</template>

<script setup>
import { computed, onBeforeUnmount, ref } from "vue";
import DateInput from "../../shared/components/DateInput.vue";
import Icon from "../../shared/components/Icon.vue";
import MoneyInput from "../../shared/components/MoneyInput.vue";
import SelectBox from "../../shared/components/SelectBox.vue";
import Skeleton from "../../shared/components/Skeleton.vue";
import TopBar from "../../shared/components/TopBar.vue";
import SendBar from "../../shared/mobile/SendBar.vue";
import { back, celebrate, go, money, post, show_error, state, thai_date, today, upload, use_leave_guard } from "../../shared/api.js";
import { load_money, store } from "./store.js";

const { action, name } = state.route.params;
const clearing = action === "clear";
const title = clearing ? "เคลียร์เงินทดรอง" : "เบิกสำรองจ่าย";
const ready = ref(!!store.money);
const rows = ref([]);
const remark = ref("");
const busy = ref(false);
const sent = ref(false);
load_money().catch(show_error).finally(() => (ready.value = true));
use_leave_guard(() => !sent.value && rows.value.length > 0);

const advance = computed(() => (clearing ? (store.money?.advances || []).find((r) => r.name === name && r.can_clear) : null));
const type_options = computed(() => (store.money?.expense_types || []).map((t) => ({ value: t, label: t })));
const total = computed(() => rows.value.reduce((s, r) => s + (Number(r.amount) || 0), 0));
const can_send = computed(() => rows.value.length > 0 && rows.value.every((r) => r.receipt && r.expense_type && Number(r.amount) > 0));
const note = computed(() => {
	if (!rows.value.length) return "ยังไม่มีบิล";
	if (rows.value.some((r) => !r.receipt)) return "กำลังอัปโหลดรูป…";
	if (!can_send.value) return "เลือกประเภทและใส่ยอดให้ครบ";
	if (!advance.value) return `${rows.value.length} บิล`;
	const rest = advance.value.unclaimed - total.value;
	return rest > 0 ? `ต้องคืนเงิน ${money(rest)}` : rest < 0 ? `บริษัทจ่ายเพิ่ม ${money(-rest)}` : "พอดี ไม่ต้องคืนเงิน";
});

let key = 0;
const urls = [];
onBeforeUnmount(() => urls.forEach((u) => URL.revokeObjectURL(u)));
async function add(event) {
	const files = [...event.target.files];
	event.target.value = "";
	const added = files.map((file) => {
		const preview = URL.createObjectURL(file);
		urls.push(preview);
		key += 1;
		return { file, row: { key, preview, receipt: null, expense_type: null, amount: null, expense_date: today(), description: "" } };
	});
	rows.value.push(...added.map((a) => a.row));
	await Promise.all(
		added.map(async ({ file, row }) => {
			try {
				const saved = await upload(file);
				const mine = rows.value.find((r) => r.key === row.key);
				if (mine) mine.receipt = saved.name;
			} catch (error) {
				show_error(error);
				rows.value = rows.value.filter((r) => r.key !== row.key);
			}
		})
	);
}

async function send() {
	busy.value = true;
	try {
		const doc = await post("consbiz.self_advance.submit_claim", {
			rows: rows.value.map((r) => ({ expense_type: r.expense_type, expense_date: r.expense_date, description: r.description, amount: r.amount, receipt: r.receipt })),
			remark: remark.value,
			advance: advance.value?.name,
		});
		sent.value = true;
		await celebrate(clearing ? "ส่งเคลียร์แล้ว" : "ส่งขอเงินคืนแล้ว", money(doc.total));
		go("advances", { action: "claim", name: doc.name }, { replace: true });
	} catch (error) {
		show_error(error);
	} finally {
		busy.value = false;
	}
}
</script>
