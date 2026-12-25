<!-- ปฏิทินของพนักงาน (แอพพนักงาน): สรุป มา/ลา/ขาด/สาย ของเดือน + จุดสีรายวัน แตะวัน = รายละเอียด/แจ้งย้อนหลัง (AttendanceSheets.vue) -->
<template>
	<div>
		<TopBar title="ปฏิทิน" no_project>
			<template #title><div class="m-home-title"><b>ปฏิทิน</b></div></template>
		</TopBar>
		<div class="m-page m-body sf-page">
			<Skeleton v-if="!cal" :rows="6" />
			<template v-else>
				<section class="m-card sf-nums">
					<div v-for="n in numbers" :key="n.label"><b :class="{ 'is-late': n.alert }">{{ n.value }}</b>{{ n.label }}</div>
				</section>
				<section class="m-card sf-cal" :class="{ 'is-loading': month_loading }">
					<header>
						<button type="button" class="ss-icon-btn" aria-label="เดือนก่อน" :disabled="month_loading" @click="move_month(-1)"><Icon name="chevron-left" :size="20" /></button>
						<b>{{ month_label }}</b>
						<button type="button" class="ss-icon-btn" aria-label="เดือนถัดไป" :disabled="month_loading || cal.month >= this_month" @click="move_month(1)"><Icon name="chevron-right" :size="20" /></button>
					</header>
					<div class="sf-grid">
						<small v-for="d in DOW" :key="d">{{ d }}</small>
						<span v-for="n in lead_blanks" :key="`b${n}`"></span>
						<button v-for="d in cal_days" :key="d.iso" type="button" :class="{ 'is-now': d.iso === today }" :disabled="d.view.tone === 'none' && d.iso !== today" :aria-label="`${d.day} ${d.view.label}`" @click="open_day(d.iso)">{{ d.day }}<i :class="`is-${day_dot(d.cell)}`"></i></button>
					</div>
				</section>
				<p class="sf-key"><span v-for="k in KEYS" :key="k.dot"><i :class="`is-${k.dot}`"></i>{{ k.label }}</span></p>
			</template>
		</div>
		<AttendanceSheets :a="a" light />
	</div>
</template>

<script setup>
import { computed } from "vue";
import Icon from "../../shared/components/Icon.vue";
import Skeleton from "../../shared/components/Skeleton.vue";
import TopBar from "../../shared/components/TopBar.vue";
import AttendanceSheets from "../views/AttendanceSheets.vue";
import { day_dot, days_text, DOW, iso_of, use_attendance } from "../attendance.js";

const a = use_attendance({ light: true });
const { data, cal, load, open_day, totals, month_label, month_loading, cal_days, lead_blanks, move_month, this_month } = a;
load();
const today = computed(() => data.value?.today || iso_of(new Date()));
const numbers = computed(() => [
	{ label: "มา", value: days_text(totals.value.present + totals.value.half / 2) },
	{ label: "ลา", value: totals.value.leave },
	{ label: "ขาด", value: totals.value.absent, alert: !!totals.value.absent },
	{ label: "สาย", value: totals.value.late_count },
]);
const KEYS = [
	{ dot: "ok", label: "มาทำงาน" },
	{ dot: "late", label: "สาย / ครึ่งวัน / รอตรวจ" },
	{ dot: "leave", label: "ลา" },
	{ dot: "absent", label: "ขาด" },
	{ dot: "off", label: "วันหยุด" },
];
</script>
