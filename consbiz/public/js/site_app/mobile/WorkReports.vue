<!-- รายงานประจำวันบนมือถือ: ปฏิทินของเดือน (จุดสี = สถานะของวัน) → เอกสารของวันที่เลือก / แท็บคำขอ = รายการคำขอทั้งหมด -->
<template>
	<div>
		<SiteTop title="รายงาน"><button type="button" class="ss-icon-btn" :class="{ 'is-spinning': loading }" aria-label="โหลดใหม่" @click="load"><Icon name="refresh" :size="20" /></button></SiteTop>
		<div class="m-page m-body sf-page">
			<SegTabs v-if="boot.can.view_daily_request" v-model="tab" :options="[{ value: 'calendar', label: 'ปฏิทิน' }, { value: 'request', label: 'คำขอ', count: state.summaries.work?.requests_pending }]" />
			<ListState v-if="tab === 'request'" :loading="loading" :ready="!!requests" :failed="failed" :empty="!requests?.length" icon="send" title="ยังไม่มีคำขออนุมัติ" @retry="load">
				<div class="m-rows"><button v-for="r in requests.slice(0, limit)" :key="r.name" type="button" class="m-row m-todo" @click="go('report-view', { kind: 'drq', name: r.name })"><span><b>{{ day_name(r.date) }} {{ thai_date(r.date, { year: true }) }}</b><small>{{ r.name }} · {{ r.requested_by || r.owner_name }}</small></span><em class="m-status" :class="`is-${r.status_tone}`">{{ r.status_label }}</em></button></div>
				<button v-if="requests.length > limit" type="button" class="m-more" @click="limit += 50">ดูเพิ่ม</button>
			</ListState>
			<ListState v-else :loading="loading" :ready="data !== null" :failed="failed" :empty="data === false" icon="layers" title="โครงการนี้ยังไม่มีแผนงาน" @retry="load">
				<section class="m-card sf-cal" :class="{ 'is-loading': loading }">
					<header><button type="button" class="ss-icon-btn" aria-label="เดือนก่อน" @click="move(-1)"><Icon name="chevron-left" :size="20" /></button><b aria-live="polite">{{ MONTHS[at.m] }} {{ at.y + 543 }}</b><button type="button" class="ss-icon-btn" aria-label="เดือนถัดไป" @click="move(1)"><Icon name="chevron-right" :size="20" /></button></header>
					<div class="sf-grid"><small v-for="w in DOW" :key="w">{{ w }}</small><span v-for="n in new Date(at.y, at.m, 1).getDay()" :key="`b${n}`"></span><button v-for="c in cells" :key="c.date" type="button" :class="{ 'is-now': c.date === day, 'st-off': c.off }" :aria-pressed="c.date === day" :aria-label="`${thai_date(c.date)} ${c.text}`" @click="pick(c.date)">{{ c.day }}<i :class="c.dot"></i></button></div>
				</section>
				<p class="sf-key"><span><i class="is-ok"></i>ส่งแล้ว {{ data.summary.report_days ?? 0 }}</span><span><i class="is-absent"></i>ขาด {{ data.summary.missing_days ?? 0 }}</span><span><i class="is-off"></i>ร่าง</span><span><i class="is-leave"></i>ขออนุมัติ</span><span>เดือนนี้ <b>+{{ pct(data.summary.progress) }}%</b></span></p>
				<section v-if="cell">
					<h2 class="m-home-h st-between"><span>{{ day === now ? "วันนี้ · " : "" }}{{ day_name(day) }} {{ thai_date(day) }}</span><small v-if="cell.holiday">วันหยุด</small></h2>
					<div v-if="can_report || can_request" class="st-two-btn st-pulls"><button v-if="can_request" type="button" class="ss-btn ss-btn--soft" @click="new_request(day)"><Icon name="send" :size="18" />{{ day < now ? "ขอย้อนหลัง" : "ขออนุมัติ" }}</button><button v-if="can_report" type="button" class="ss-btn ss-btn--primary" @click="new_report(day)"><Icon name="plus" :size="18" />เขียนรายงาน</button></div>
					<div v-if="cell.docs.length" class="m-rows"><button v-for="r in cell.docs" :key="r.name" type="button" class="m-row m-todo" @click="go('report-view', { kind: r.kind, name: r.name })"><Icon :name="r.kind === 'dr' ? 'clipboard' : 'send'" :size="21" /><span><b>{{ r.kind === "dr" ? "รายงานประจำวัน" : "ขออนุมัติปฏิบัติงาน" }}</b><small>{{ [r.kind === "dr" ? r.weather || "ไม่ระบุอากาศ" : r.requested_by, r.kind === "dr" && r.problems && "มีปัญหา", r.owner_name].filter(Boolean).join(" · ") }}</small></span><span class="st-end"><b v-if="r.kind === 'dr' && r.docstatus === 1">+{{ pct(r.today_progress) }}%</b><em class="m-status" :class="`is-${r.status_tone}`">{{ r.status_label }}</em></span></button></div>
					<p v-else class="m-card st-mute st-center">{{ cell.missing ? "ยังไม่ได้ส่งรายงานของวันนี้" : "ยังไม่มีเอกสารของวันนี้" }}</p>
				</section>
			</ListState>
		</div>
	</div>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import Icon from "../../shared/components/Icon.vue";
import ListState from "./ListState.vue";
import SegTabs from "./SegTabs.vue";
import SiteTop from "./SiteTop.vue";
import { boot, call, go, iso_date, remember_tab, replace_params, show_error, state, thai_date, today } from "../../shared/api.js";
import { day_name, new_report, new_request, pct } from "./work.js";

const DOW = ["อา", "จ", "อ", "พ", "พฤ", "ศ", "ส"];
const MONTHS = ["มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน", "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม"];
const now = today();
const is_day = (v) => /^\d{4}-\d{2}-\d{2}$/.test(v || "");
const params = state.route.params;
// /reports/<วันที่>: params ที่ว่างถูกตัดออกจาก URL วันที่จึงมาในช่อง tab ได้
const day = ref([params.day, params.tab].find(is_day) || now);
const tab = ref(params.tab === "request" && boot.can.view_daily_request ? "request" : "calendar");
const at = ref({ y: Number(day.value.slice(0, 4)), m: Number(day.value.slice(5, 7)) - 1 });
const data = ref(null); // false = ไม่มีแผนงาน
const requests = ref(null);
const loading = ref(false);
const failed = ref(false);
const limit = ref(50);

const cells = computed(() => {
	const v = data.value || {};
	const holidays = new Set((v.holidays || []).map(String));
	const start = String(v.contract_start || "");
	return Array.from({ length: new Date(at.value.y, at.value.m + 1, 0).getDate() }, (_, i) => {
		const date = iso_date(new Date(at.value.y, at.value.m, i + 1));
		const reports = (v.reports || []).filter((r) => String(r.date) === date).map((r) => ({ ...r, kind: "dr" }));
		const asks = (v.requests || []).filter((r) => String(r.date) === date).map((r) => ({ ...r, kind: "drq" }));
		const sent = reports.some((r) => r.docstatus === 1);
		const holiday = holidays.has(date);
		// ตรงกับ dashboard.get_site_calendar: วันทำงานตั้งแต่เริ่มสัญญาถึงวันนี้ที่ยังไม่มีรายงานที่ส่งแล้ว
		const missing = !holiday && date <= now && date >= start && !sent;
		const [dot, text] = sent ? ["is-ok", "ส่งแล้ว"] : reports.length ? ["is-off", "มีร่าง"] : missing ? ["is-absent", "ขาดรายงาน"] : asks.length ? ["is-leave", "มีคำขอ"] : ["", holiday ? "วันหยุด" : ""];
		return { date, day: i + 1, holiday, missing, docs: [...asks, ...reports], dot, text, off: holiday || date > now };
	});
});
const cell = computed(() => cells.value.find((c) => c.date === day.value));
const can_report = computed(() => boot.can.daily_report && day.value <= now);
const can_request = computed(() => boot.can.daily_request);

function pick(date) {
	day.value = date;
	replace_params("reports", { day: date });
}
function move(n) {
	const d = new Date(at.value.y, at.value.m + n, 1);
	at.value = { y: d.getFullYear(), m: d.getMonth() };
	pick(iso_date(d).slice(0, 7) === now.slice(0, 7) ? now : iso_date(d));
	load();
}
let seq = 0;
async function load() {
	const mine = ++seq;
	loading.value = true;
	failed.value = false;
	try {
		if (tab.value === "request") {
			const list = await call("consbiz.site_app.get_report_list", { project: state.project.name, kind: "drq" });
			if (mine === seq) requests.value = list?.rows || [];
		} else {
			const month = await call("consbiz.site_app.get_calendar", { project: state.project.name, month: iso_date(new Date(at.value.y, at.value.m, 1)) });
			if (mine === seq) data.value = month || false;
		}
	} catch (error) {
		if (mine !== seq) return;
		failed.value = true;
		show_error(error);
	} finally {
		if (mine === seq) loading.value = false;
	}
}
watch(tab, (value) => {
	remember_tab("reports", value, "calendar");
	load();
});
load();
</script>
