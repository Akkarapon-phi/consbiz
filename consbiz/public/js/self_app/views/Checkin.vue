<!-- ภาพรวม (หน้าแรกของ Self Service, ตกลง 2026-11-17, view ชื่อเดิม checkin) API consbiz.self_home.get_home / get_month
     ทักทาย + ลงเวลา (กดปุ่ม = กล้องถ่ายสด LiveCamera + GPS พร้อมกัน ยืนยันใน sheet, server ตรวจรัศมีและใช้เวลาของ server
     นอกรัศมี / GPS คลาดเกิน accuracy_limit = ลงได้แต่ต้องมีเหตุผล รอหัวหน้ายืนยัน)
     ตัวเลขเดือน (มาทำงาน/ลา/ขาด/สาย + ของปี) สิ่งที่ควรทำ (ลืมลงเวลาออก, วันขาดที่แจ้งมาทำงานได้, จองกะ, เคลียร์เงิน, สิทธิ์ลาใกล้หมด)
     ปฏิทินเดือน = สถานะชุดเดียวกับหน้าสรุปวันทำงานของ HR (hr_attendance) แตะวัน = เวลาเข้า-ออก รูปเซลฟี่ คำขอ + แจ้งมาทำงาน/แจ้งเวลาออก
     แจ้งมาทำงาน = Attendance Request (ย้อนหลัง request_days วัน) รายการของฉันที่รออนุมัติ และทางลัดไปฟอร์มขอที่ใช้บ่อย -->
<template>
	<div>
		<TopBar title="ภาพรวม" no_project>
			<template #actions>
				<button
					type="button"
					class="ss-icon-btn"
					:class="{ 'is-spinning': loading }"
					aria-label="โหลดใหม่"
					@click="load"
				>
					<Icon name="refresh" :size="20" />
				</button>
			</template>
		</TopBar>

		<div class="ss-content ss-work-content">
			<header class="ss-work-greeting">
				<div>
					<h1>{{ greeting }}<template v-if="data?.first_name">, {{ data.first_name }}</template></h1>
					<p>
						{{ long_date(clock) }}
						<template v-if="data?.project"> · {{ data.project.project_name || data.project.name }}</template>
					</p>
				</div>
			</header>

			<InstallCard />
			<Skeleton v-if="data === null" :rows="4" />
			<div v-else class="ss-work-grid ss-self-grid">
				<!-- ลงเวลา -->
				<section class="ss-work-card ss-self-clock" :class="{ 'is-out': data.next_log_type === 'OUT' }">
					<div class="ss-work-head">
						<div>
							<span>{{ data.next_log_type === "OUT" ? "กำลังทำงาน" : "ยังไม่ได้เข้างาน" }}</span>
							<strong class="ss-self-time">{{ clock_text }}</strong>
						</div>
						<span class="ss-self-place" :class="{ 'is-danger': !data.location }">
							<Icon name="pin" :size="13" />
							<template v-if="data.location">
								{{ data.location.location_name || data.location.name }} · {{ num(data.location.radius) }} ม.
							</template>
							<template v-else>ยังลงเวลาไม่ได้</template>
						</span>
					</div>
					<dl class="ss-work-facts">
						<div><dt>เข้างานวันนี้</dt><dd>{{ today_summary.first_in || "—" }}</dd></div>
						<div><dt>ออกงานวันนี้</dt><dd>{{ today_summary.last_out || "—" }}</dd></div>
						<div><dt>ชั่วโมงวันนี้</dt><dd>{{ today_summary.hours }}</dd></div>
						<div><dt>สถานะ</dt><dd>{{ today_status }}</dd></div>
					</dl>
					<p v-if="!data.location" class="ss-note ss-note--warn ss-self-issue">{{ data.location_issue }}</p>
					<div class="ss-work-progress-actions ss-self-clock-actions">
						<button
							type="button"
							class="ss-btn ss-btn--primary"
							:disabled="!data.location || busy"
							@click="start"
						>
							<Icon name="camera" :size="18" />
							{{ data.next_log_type === "OUT" ? "ลงเวลาออกงาน" : "ลงเวลาเข้างาน" }}
						</button>
						<button type="button" class="ss-btn ss-btn--soft" @click="open_request(data.today)">
							<Icon name="clipboard-check" :size="16" /> แจ้งมาทำงาน
						</button>
					</div>
				</section>

				<!-- ตัวเลขของเดือน -->
				<section class="ss-work-stats ss-self-stats" aria-label="สรุปการทำงาน">
					<KpiCard
						label="มาทำงาน"
						icon="check"
						tone="green"
						:value="days_text(totals.present + totals.half / 2)"
						:note="`${month_label} · ครึ่งวัน ${totals.half} · หยุด ${totals.off}`"
						clickable
						@click="scroll_to_calendar"
					/>
					<KpiCard
						label="ลา"
						icon="calendar"
						tone="blue"
						:value="totals.leave"
						:note="`ปีนี้ ${data.year.leave_count} ครั้ง · ${days_text(data.year.leave_days)} วัน`"
						clickable
						@click="go('leave')"
					/>
					<KpiCard
						label="ขาด"
						icon="ban"
						:tone="totals.absent ? 'rose' : 'gray'"
						:value="totals.absent"
						:alert="!!totals.absent"
						:note="`ปีนี้ ${data.year.absent} วัน`"
						clickable
						@click="absent_action"
					/>
					<KpiCard
						label="สาย"
						icon="clock"
						:tone="totals.late_count ? 'amber' : 'gray'"
						:value="totals.late_count"
						:note="`${totals.late_min ? `${num(totals.late_min)} นาที · ` : ''}ปีนี้ ${data.year.late_count} ครั้ง`"
						clickable
						@click="scroll_to_calendar"
					/>
				</section>

				<!-- สิ่งที่ควรทำ -->
				<section class="ss-work-card ss-self-todo">
					<div class="ss-work-head">
						<h2>สิ่งที่ควรทำ</h2>
						<span v-if="todos.length">{{ todos.length }} รายการ</span>
					</div>
					<div v-if="todos.length" class="ss-work-quick-list">
						<button
							v-for="t in todos"
							:key="t.key"
							type="button"
							:class="`is-${t.tone}`"
							:disabled="!t.run"
							@click="t.run?.()"
						>
							<i><Icon :name="t.icon" :size="17" /></i>
							<span><b>{{ t.title }}</b><small>{{ t.note }}</small></span>
							<Icon v-if="t.run" name="chevron-right" :size="15" />
						</button>
					</div>
					<div v-else class="ss-work-empty"><Icon name="check" :size="18" /> เรียบร้อย ไม่มีงานค้าง</div>
				</section>

				<!-- ปฏิทิน -->
				<section ref="calendar_el" class="ss-work-card ss-self-cal">
					<div class="ss-work-head">
						<h2>{{ month_label }}</h2>
						<div class="ss-self-cal-nav">
							<button type="button" class="ss-icon-btn" aria-label="เดือนก่อน" :disabled="month_loading" @click="move_month(-1)">
								<Icon name="chevron-left" :size="18" />
							</button>
							<button
								v-if="cal.month !== this_month"
								type="button"
								class="ss-btn ss-btn--soft ss-self-cal-today"
								:disabled="month_loading"
								@click="load_month(this_month)"
							>
								เดือนนี้
							</button>
							<button
								type="button"
								class="ss-icon-btn"
								aria-label="เดือนถัดไป"
								:disabled="month_loading || cal.month >= this_month"
								@click="move_month(1)"
							>
								<Icon name="chevron-right" :size="18" />
							</button>
						</div>
					</div>
					<div class="ss-self-cal-grid" :class="{ 'is-loading': month_loading }">
						<span v-for="d in DOW" :key="d" class="ss-self-cal-dow">{{ d }}</span>
						<span v-for="n in lead_blanks" :key="`b${n}`"></span>
						<button
							v-for="d in cal_days"
							:key="d.iso"
							type="button"
							class="ss-self-cal-day"
							:class="[`is-${d.view.tone}`, { 'is-today': d.iso === data.today, 'has-request': d.cell?.request }]"
							:disabled="d.view.tone === 'none' && d.iso !== data.today"
							:aria-label="`${d.day} ${d.view.label}`"
							:title="d.view.label"
							@click="open_day(d.iso)"
						>
							<small>{{ d.day }}</small>
							<span>{{ d.view.glyph }}</span>
							<i v-if="d.cell?.late" class="ss-self-cal-late"></i>
						</button>
					</div>
					<div class="ss-self-legend">
						<span v-for="item in legend" :key="item.key" :class="`is-${item.tone}`">
							<i>{{ item.glyph }}</i>{{ item.label }} <b>{{ item.count }}</b>
						</span>
					</div>
				</section>

				<!-- รออนุมัติ -->
				<section class="ss-work-card ss-self-pending">
					<div class="ss-work-head">
						<h2>รออนุมัติ</h2>
						<span v-if="pending.length">{{ pending.length }} รายการ</span>
					</div>
					<div v-if="pending.length" class="ss-work-quick-list">
						<button v-for="p in pending" :key="`${p.kind}:${p.name}`" type="button" @click="p.run()">
							<i><Icon :name="p.icon" :size="17" /></i>
							<span><b>{{ p.title }}</b><small>{{ p.note }}</small></span>
							<b v-if="p.amount != null" class="ss-self-amount">{{ money(p.amount) }}</b>
							<Icon v-else name="chevron-right" :size="15" />
						</button>
					</div>
					<div v-else class="ss-work-empty"><Icon name="inbox" :size="18" /> ไม่มีรายการรออนุมัติ</div>
				</section>

				<!-- ทางลัด -->
				<section class="ss-work-card ss-work-quick">
					<div class="ss-work-head"><h2>ทางลัด</h2></div>
					<div class="ss-work-quick-list ss-self-shortcuts">
						<button v-for="a in SHORTCUTS" :key="a.label" type="button" @click="a.run()">
							<i><Icon :name="a.icon" :size="17" /></i>
							<span><b>{{ a.label }}</b><small>{{ a.note }}</small></span>
							<Icon name="chevron-right" :size="15" />
						</button>
					</div>
				</section>
			</div>
		</div>

		<AttendanceSheets :a="a" />
	</div>
</template>

<script setup>
import { ref } from "vue";
import Icon from "../../shared/components/Icon.vue";
import InstallCard from "../../shared/components/InstallCard.vue";
import KpiCard from "../../shared/components/KpiCard.vue";
import Skeleton from "../../shared/components/Skeleton.vue";
import TopBar from "../../shared/components/TopBar.vue";
import AttendanceSheets from "./AttendanceSheets.vue";
import { go, money, num } from "../../shared/api.js";
import { DOW, long_date, days_text, use_attendance } from "../attendance.js";

const a = use_attendance();
const { data, loading, busy, clock, clock_text, greeting, today_summary, today_status, load, this_month, cal, month_loading, totals, month_label, cal_days, lead_blanks, legend, load_month, move_month, day, open_day, todos, pending, request, open_request, start } = a;
const SHORTCUTS = [
	{ label: "ขอลา", note: "ลาป่วย ลากิจ พักร้อน", icon: "calendar", run: () => go("leave", { action: "new" }) },
	{ label: "แจ้งมาทำงาน", note: "กรณีไม่ได้ลงเวลา", icon: "clipboard-check", run: () => open_request() },
	{ label: "จองกะ", note: "เลือกวันเสาร์/อาทิตย์ที่มาทำงาน", icon: "sun", run: () => go("dayoff") },
	{ label: "เบิกเงินเดือนล่วงหน้า", note: "หักคืนจากเงินเดือน", icon: "wallet", run: () => go("advances", { action: "Salary Advance" }) },
	{ label: "เบิกทดรองจ่าย", note: "รับเงินก่อน แล้วเคลียร์ด้วยบิล", icon: "calculator", run: () => go("advances", { action: "Expense Advance" }) },
	{ label: "เบิกสำรองจ่าย", note: "จ่ายเองไปก่อน ส่งบิลเบิกคืน", icon: "receive", run: () => go("advances", { action: "reimburse" }) },
	{ label: "เงินเดือน / สลิป", note: "ยอดสะสม ประกันสังคม", icon: "file", run: () => go("pay") },
];
const calendar_el = ref(null);
function scroll_to_calendar() {
	calendar_el.value?.scrollIntoView({ behavior: "smooth", block: "start" });
}
function absent_action() {
	const s = (data.value?.suggestions || []).find((x) => x.kind === "absent");
	if (s) open_request(s.dates[0]);
	else scroll_to_calendar();
}
load();
</script>
