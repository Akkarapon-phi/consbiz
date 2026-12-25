<!-- คำขอของพนักงาน (แอพพนักงาน): ส่งคำขอใหม่ (ลา แจ้งมาทำงาน เบิกเงิน) + ที่ส่งไปแล้วทุกชนิด ใหม่ก่อน รออนุมัติอยู่บน
     ฟอร์มและรายละเอียดอยู่หน้าของแต่ละเรื่อง (Leave.vue, Advances.vue) -->
<template>
	<div>
		<TopBar title="คำขอ" no_project>
			<template #title><div class="m-home-title"><b>คำขอ</b><small v-if="waiting">รออนุมัติ {{ waiting }} รายการ</small></div></template>
		</TopBar>
		<div class="m-page m-body sf-page">
			<section>
				<h2 class="m-home-h">ส่งคำขอใหม่</h2>
				<div class="m-rows">
					<button v-for="n in NEW" :key="n.label" type="button" class="m-row m-todo" @click="n.run()"><Icon :name="n.icon" :size="21" /><span><b>{{ n.label }}</b><small>{{ n.note() }}</small></span><Icon name="chevron-right" :size="18" /></button>
				</div>
			</section>
			<Skeleton v-if="loading && !store.rows" :rows="4" />
			<section v-else-if="store.rows?.length">
				<h2 class="m-home-h">ที่ส่งไปแล้ว</h2>
				<div class="m-rows">
					<button v-for="r in shown" :key="r.key" type="button" class="m-row m-todo" @click="r.run()"><Icon :name="r.icon" :size="21" /><span><b>{{ r.title }}</b><small>{{ r.note }}</small></span><em class="m-status" :class="`is-${r.status.tone}`">{{ r.status.label }}</em></button>
				</div>
				<button v-if="store.rows.length > shown.length" type="button" class="m-more" @click="all = true">ดูอีก {{ store.rows.length - shown.length }} รายการ</button>
			</section>
			<div v-if="failed" class="m-alert is-inline" role="status"><Icon name="alert" :size="20" /><span>โหลดรายการบางส่วนไม่สำเร็จ</span><button type="button" @click="load">ลองใหม่</button></div>
		</div>
		<AttendanceSheets :a="a" light />
	</div>
</template>

<script>
import { reactive } from "vue";
// กลับมาหน้านี้เห็นของเดิมทันที
const store = reactive({ rows: null, leave: null, money: null });
</script>

<script setup>
import { computed, ref, watch } from "vue";
import Icon from "../../shared/components/Icon.vue";
import Skeleton from "../../shared/components/Skeleton.vue";
import TopBar from "../../shared/components/TopBar.vue";
import AttendanceSheets from "../views/AttendanceSheets.vue";
import { call, go, money, thai_date } from "../../shared/api.js";
import { leave_range, REQUEST_REASON } from "../../shared/approvals/kinds.js";
import { advance_status, claim_status, TYPE } from "../../shared/approvals/status.js";
import { days_text, request_status, use_attendance } from "../attendance.js";

const SHOWN = 8;
const a = use_attendance({ light: true });
const { data, load: load_home, request, open_request, open_day } = a;
if (!data.value) load_home(); // ฟอร์มแจ้งมาทำงานใช้วันที่ย้อนหลังได้ + ชื่อผู้อนุมัติ
const loading = ref(false);
const failed = ref(false);
const all = ref(false);
const shown = computed(() => (all.value ? store.rows : (store.rows || []).slice(0, SHOWN)));
const waiting = computed(() => (store.rows || []).filter((r) => r.waiting).length);

const balance = () => (store.leave?.balances || []).slice(0, 2).map((b) => `${b.leave_type}เหลือ ${days_text(b.remaining_leaves)} วัน`).join(" · ");
const NEW = [
	{ label: "ขอลา", icon: "calendar", note: () => balance() || "ลาป่วย ลากิจ พักร้อน", run: () => go("leave", { action: "new" }) },
	{ label: "แจ้งมาทำงาน", icon: "clipboard-check", note: () => "ลืมลงเวลา หรือทำงานนอกสถานที่", run: () => open_request() },
	{ label: "เบิกเงินเดือนล่วงหน้า", icon: "wallet", note: () => (store.money?.salary?.base ? `เบิกได้อีก ${money(store.money.salary.available)} บาท` : "หักคืนจากเงินเดือน"), run: () => go("advances", { action: "Salary Advance" }) },
	{ label: "เบิกทดรองจ่าย", icon: "calculator", note: () => "รับเงินก่อน แล้วเคลียร์ด้วยบิล", run: () => go("advances", { action: "Expense Advance" }) },
	{ label: "เบิกสำรองจ่าย", icon: "receive", note: () => "จ่ายเองไปก่อน ส่งบิลเบิกคืน", run: () => go("advances", { action: "reimburse" }) },
];
const LEAVE = { Open: ["รอ", "amber"], Approved: ["อนุมัติ", "green"], Rejected: ["ไม่อนุมัติ", "rose"], Cancelled: ["ยกเลิก", "gray"] };

async function load() {
	loading.value = true;
	failed.value = false;
	const [leave, cash, attendance] = await Promise.allSettled([call("consbiz.self_service.get_leave_data"), call("consbiz.self_advance.get_advance_data"), call("consbiz.self_home.get_requests")]);
	failed.value = [leave, cash, attendance].some((r) => r.status === "rejected");
	store.leave = leave.value || store.leave;
	store.money = cash.value || store.money;
	const year = (d) => thai_date(d, { year: true });
	const rows = [
		...(store.leave?.applications || []).map((r) => ({ key: r.name, date: r.posting_date, icon: "calendar", title: `${r.leave_type} ${days_text(r.total_leave_days)} วัน`, note: leave_range(r), waiting: r.status === "Open", status: { label: (LEAVE[r.status] || [r.status])[0], tone: (LEAVE[r.status] || [])[1] || "gray" }, run: () => go("leave") })),
		...(store.money?.advances || []).map((r) => ({ key: r.name, date: r.posting_date, icon: r.advance_type === "Salary Advance" ? "wallet" : "calculator", title: `${TYPE[r.advance_type]} ${money(r.advance_amount)}`, note: `${year(r.posting_date)} · ${r.purpose}`, waiting: r.can_delete, status: advance_status(r), run: () => go("advances") })),
		...(store.money?.claims || []).map((r) => ({ key: r.name, date: r.posting_date, icon: "receive", title: `${r.total_advance_amount ? "เคลียร์เงินทดรองจ่าย" : "เบิกสำรองจ่าย"} ${money(r.total_claimed_amount)}`, note: year(r.posting_date), waiting: r.can_delete, status: claim_status(r), run: () => go("advances") })),
		...((attendance.value || {}).requests || []).map((r) => ({ key: r.name, date: String(r.creation || r.from_date).slice(0, 10), icon: "clipboard-check", title: `แจ้งมาทำงาน · ${REQUEST_REASON[r.reason] || ""}`, note: leave_range(r), waiting: r.docstatus === 0 && r.approval !== "Rejected", status: request_status(r), run: () => open_day(r.from_date) })),
	];
	store.rows = rows.sort((x, y) => Number(!!y.waiting) - Number(!!x.waiting) || String(y.date).localeCompare(String(x.date)));
	loading.value = false;
}
load();
// ส่งแจ้งมาทำงานจากหน้านี้แล้ว: รายการต้องมีใบใหม่
watch(request, (now, before) => before && !now && load());
</script>
