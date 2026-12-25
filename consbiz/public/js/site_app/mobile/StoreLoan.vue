<!-- สโตร์ ให้ยืม (หน้าเดียวจบ): ใครยืม → ยืมอะไร → คืนเมื่อไร → เซ็นรับ -->
<template>
	<div class="ss-has-bar">
		<SiteTop title="ให้ยืม" :sub="state.project?.project_name" back_to="borrow" />
		<div class="m-page m-body sf-page">
			<Skeleton v-if="!setup" :rows="5" />
			<template v-else>
				<section>
					<h2 class="m-home-h">ใครยืม</h2>
					<SegTabs v-model="form.borrower_type" :options="[{ value: 'Employee', label: 'พนักงาน' }, { value: 'Subcontractor', label: 'ผู้รับเหมา' }, { value: 'Worker', label: 'คนงาน' }]" />
					<div class="st-lines">
						<Picker v-if="form.borrower_type === 'Employee'" key="e" v-model="form.employee" label="พนักงาน" placeholder="เลือก" remote="Employee" @select="names.employee = $event.label" />
						<label v-if="form.borrower_type === 'Worker'"><span>ชื่อคนงาน</span><input v-model="form.worker_name" placeholder="ชื่อ-นามสกุล" autocomplete="off" /></label>
						<Picker v-if="form.borrower_type !== 'Employee'" key="s" v-model="form.supplier" :label="form.borrower_type === 'Worker' ? 'สังกัด' : 'ผู้รับเหมา'" :placeholder="form.borrower_type === 'Worker' ? 'ผู้รับเหมา ถ้ามี' : 'เลือก'" remote="Supplier" clearable @select="names.supplier = $event.label" />
						<label><span>เบอร์ติดต่อ</span><input v-model="form.contact" type="tel" inputmode="tel" placeholder="ถ้ามี" autocomplete="off" /></label>
					</div>
				</section>
				<section>
					<h2 class="m-home-h">ยืมอะไร</h2>
					<PickItems v-model="cart" :items="choices" left_label="เหลือในคลัง">
						<template #foot><button v-if="tools.length && tools.length < items.length" type="button" class="m-more" @click="everything = !everything">{{ everything ? "ดูเฉพาะเครื่องมือ" : "ไม่เจอ? ดูของทั้งหมดในคลัง" }}</button></template>
					</PickItems>
				</section>
				<section>
					<h2 class="m-home-h">คืนเมื่อไร</h2>
					<div class="st-chips"><button v-for="d in DUE" :key="d.days" type="button" :aria-pressed="form.due_date === add_days(d.days)" @click="form.due_date = add_days(d.days)">{{ d.label }}</button></div>
					<DateInput v-model="form.due_date" class="st-gap" :min="today()" />
				</section>
				<section>
					<h2 class="m-home-h">ส่งมอบ</h2>
					<SignaturePad v-model="form.borrower_signature" hint="ให้ผู้ยืมเซ็นตรงนี้" />
					<PhotoInput v-model="photos" class="st-gap" :max="1" label="ถ่ายรูปตอนส่งมอบ" />
					<div class="st-lines">
						<label><span>หมายเหตุ</span><input v-model="form.remarks" placeholder="ถ้ามี" autocomplete="off" /></label>
						<Picker v-model="form.source_warehouse" label="จากคลัง" placeholder="เลือก" :options="setup.warehouses" />
						<Picker v-model="form.loan_warehouse" label="ย้ายไปคลัง" placeholder="เลือก" :options="setup.warehouses" />
					</div>
				</section>
			</template>
		</div>
		<SendBar v-if="setup" :title="`${lines.length} รายการ`" :note="problem || `${who} · คืน${relative_date(form.due_date)}`" label="ส่งมอบ" :disabled="!!problem" :busy="saving" @send="submit" />
	</div>
</template>

<script setup>
import { computed, inject, reactive, ref, watch } from "vue";
import DateInput from "../../shared/components/DateInput.vue";
import PhotoInput from "../../shared/components/PhotoInput.vue";
import Picker from "../../shared/components/Picker.vue";
import SignaturePad from "../../shared/components/SignaturePad.vue";
import Skeleton from "../../shared/components/Skeleton.vue";
import SendBar from "../../shared/mobile/SendBar.vue";
import PickItems from "./PickItems.vue";
import SegTabs from "./SegTabs.vue";
import SiteTop from "./SiteTop.vue";
import { back, call, celebrate, go, iso_date, post, relative_date, show_error, state, today, use_leave_guard } from "../../shared/api.js";
import { round3 } from "./store.js";

const DUE = [
	{ days: 0, label: "วันนี้" },
	{ days: 1, label: "พรุ่งนี้" },
	{ days: 3, label: "3 วัน" },
	{ days: 7, label: "1 สัปดาห์" },
	{ days: 30, label: "1 เดือน" },
];
function add_days(days) {
	const [y, m, d] = today().split("-").map(Number);
	return iso_date(new Date(y, m - 1, d + days));
}
const reload_summary = inject("reload_summary");
const setup = ref(null);
const items = ref([]);
const cart = ref({});
const photos = ref([]);
const everything = ref(false);
const saving = ref(false);
const sent = ref(false);
const names = reactive({ employee: "", supplier: "" });
const form = reactive({ borrower_type: "Employee", employee: null, worker_name: "", supplier: null, contact: "", due_date: add_days(0), source_warehouse: null, loan_warehouse: null, borrower_signature: null, remarks: "" });

const tools = computed(() => items.value.filter((i) => i.is_tool));
// เฉพาะเครื่องมือ ของที่เลือกไว้แล้วเห็นเสมอ คลังไม่มีเครื่องมือเลย = เห็นทุกอย่าง
const choices = computed(() => (everything.value || !tools.value.length ? items.value : items.value.filter((i) => i.is_tool || cart.value[i.item_code] !== undefined)).map((i) => ({ ...i, stock: round3(i.qty) })));
const lines = computed(() => Object.entries(cart.value).filter(([, qty]) => qty > 0).map(([item_code, qty]) => ({ item_code, qty })));
const who = computed(() => ({ Employee: form.employee && names.employee, Subcontractor: form.supplier && names.supplier, Worker: form.worker_name.trim() })[form.borrower_type] || "");
const problem = computed(() => {
	if (!who.value) return "ยังไม่เลือกผู้ยืม";
	if (!lines.value.length) return "ยังไม่เลือกของ";
	if (lines.value.some((l) => l.qty > (items.value.find((i) => i.item_code === l.item_code)?.qty ?? 0))) return "มีจำนวนเกินของในคลัง";
	if (!form.due_date) return "ยังไม่ใส่วันคืน";
	if (!form.source_warehouse || !form.loan_warehouse) return "ยังไม่เลือกคลัง";
	if (form.source_warehouse === form.loan_warehouse) return "คลังต้นทางกับปลายทางซ้ำกัน";
	return photos.value.some((p) => p.uploading) ? "กำลังอัปโหลดรูป…" : "";
});
use_leave_guard(() => !sent.value && (!!who.value || lines.value.length > 0 || photos.value.length > 0));

watch(
	() => form.source_warehouse,
	async (warehouse, old) => {
		if (!warehouse || !old) return;
		cart.value = {};
		try {
			items.value = await call("warehouse_items", { warehouse });
		} catch (error) {
			items.value = [];
			show_error(error);
		}
	}
);
async function submit() {
	saving.value = true;
	try {
		const data = { ...form, photo: photos.value[0]?.file_url, items: lines.value };
		// สลับชนิดผู้ยืมแล้วค่าของชนิดอื่นไม่ส่งไป
		if (form.borrower_type === "Employee") data.supplier = null;
		else data.employee = null;
		if (form.borrower_type !== "Worker") data.worker_name = "";
		const result = await post("submit_borrowing", { project: state.project.name, data });
		sent.value = true;
		reload_summary();
		await celebrate("ส่งมอบแล้ว", result.name);
		go("borrow-detail", { name: result.name }, { replace: true });
	} catch (error) {
		show_error(error);
	} finally {
		saving.value = false;
	}
}
call("get_borrow_setup", { project: state.project.name })
	.then((data) => {
		items.value = data.items;
		form.source_warehouse = data.source_warehouse;
		form.loan_warehouse = data.loan_warehouse;
		setup.value = data;
	})
	.catch((error) => {
		show_error(error);
		back("borrow");
	});
</script>
