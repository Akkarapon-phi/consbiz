<!-- หน้าแรกของแอพพนักงาน (แบบ ก ตกลง 2026-12-25): การ์ดลงเวลา → ทางลัด 4 ปุ่ม → เรื่องของคุณ → สัปดาห์นี้
     แตะลงเวลา = หน้า StaffClock.vue ปฏิทินเต็มเดือนอยู่หน้า StaffCalendar.vue ข้อมูลจาก use_attendance (attendance.js) -->
<template>
	<div>
		<TopBar title="หน้าแรก" no_project>
			<template #title><div class="m-home-title"><b>สวัสดี{{ data?.first_name ? ` ${data.first_name}` : "" }}</b><small>{{ long_date(clock) }}</small></div></template>
		</TopBar>
		<div class="m-page m-body sf-page">
			<InstallCard />
			<Skeleton v-if="!data" :rows="5" />
			<template v-else>
				<section class="m-hero sf-clock">
					<div class="sf-now"><strong>{{ clock_text }}</strong><em>{{ today_status }}</em></div>
					<dl :class="{ 'is-two': !data.shift }">
						<div><dt>เข้างาน</dt><dd>{{ today_summary.first_in || "–" }}</dd></div>
						<div><dt>ออกงาน</dt><dd>{{ today_summary.last_out || "–" }}</dd></div>
						<div v-if="data.shift"><dt>เวลางาน</dt><dd>{{ data.shift.start }}–{{ data.shift.end }}</dd></div>
					</dl>
					<p><Icon name="pin" :size="16" />{{ data.location ? data.location.location_name || data.location.name : data.location_issue || "โหลดข้อมูลลงเวลาไม่สำเร็จ" }}</p>
					<button v-if="data.location" type="button" class="m-btn" :class="finished ? 'is-light' : 'is-act'" @click="go('self-clock')"><Icon name="camera" :size="21" />{{ clock_label }}</button>
					<button v-else type="button" class="m-btn is-light" @click="open_request()"><Icon name="clipboard-check" :size="20" />แจ้งมาทำงาน</button>
				</section>
				<section class="m-card m-four is-modules">
					<button v-for="s in SHORTCUTS" :key="s.label" type="button" @click="s.run()"><i><Icon :name="s.icon" :size="22" /></i>{{ s.label }}</button>
				</section>
				<section v-if="mine.length">
					<h2 class="m-home-h">เรื่องของคุณ</h2>
					<div class="m-rows">
						<component :is="r.run ? 'button' : 'div'" v-for="r in mine" :key="r.key" :type="r.run ? 'button' : undefined" class="m-row m-todo" @click="r.run?.()">
							<Icon :name="r.icon" :size="21" /><span><b>{{ r.title }}</b><small>{{ r.note }}</small></span>
							<em v-if="r.tag" class="m-status" :class="`is-${r.tag.tone}`">{{ r.tag.label }}</em><Icon v-else-if="r.run" name="chevron-right" :size="18" />
						</component>
					</div>
				</section>
				<section>
					<h2 class="m-home-h">สัปดาห์นี้</h2>
					<div class="m-card sf-week">
						<button v-for="d in week" :key="d.iso" type="button" :class="{ 'is-now': d.iso === data.today }" :disabled="d.iso > data.today" :aria-label="`${thai_date(d.iso)} ${d.label}`" @click="open_day(d.iso)"><small>{{ d.name }}</small><b>{{ d.day }}</b><i :class="`is-${d.dot}`"></i></button>
					</div>
				</section>
			</template>
		</div>
		<AttendanceSheets :a="a" light />
	</div>
</template>

<script setup>
import { computed } from "vue";
import Icon from "../../shared/components/Icon.vue";
import InstallCard from "../../shared/components/InstallCard.vue";
import Skeleton from "../../shared/components/Skeleton.vue";
import TopBar from "../../shared/components/TopBar.vue";
import AttendanceSheets from "../views/AttendanceSheets.vue";
import { app } from "../../shared/app.js";
import { go, money, thai_date } from "../../shared/api.js";
import { pill } from "../../site_app/views/todo/todo.js";
import { cell_view, day_dot, DOW, iso_of, long_date, use_attendance } from "../attendance.js";

const a = use_attendance({ light: true });
const { data, cal, clock, clock_text, today_summary, today_status, load, open_day, open_request, todos, pending } = a;
load();

const finished = computed(() => data.value.next_log_type === "IN" && !!today_summary.value.last_out);
const clock_label = computed(() => (data.value.next_log_type === "OUT" ? "ลงเวลาออกงาน" : finished.value ? "ลงเวลาเข้าอีกครั้ง" : "ลงเวลาเข้างาน"));
const SHORTCUTS = [
	{ label: "ขอลา", icon: "calendar", run: () => go("leave", { action: "new" }) },
	{ label: "เบิกเงิน", icon: "calculator", run: () => go("advances") },
	{ label: "สลิป", icon: "file", run: () => go("pay") },
	{ label: "จองกะ", icon: "sun", run: () => go("dayoff") },
];

// เรื่องของคุณ: สิ่งที่ควรทำ → งานที่ได้รับ → รออนุมัติ
const open_task = (name) => (app.routes["todo-item"] ? go("todo-item", { name }) : (window.location.href = `/conserp/todo/todo-item/${encodeURIComponent(name)}`));
const open_tasks = () => (app.routes.todo ? go("todo") : (window.location.href = "/conserp/todo"));
const mine = computed(() => {
	const tasks = data.value.tasks || { rows: [], count: 0 };
	const rows = tasks.rows.map((t) => ({
		key: t.name,
		icon: "list-checks",
		title: t.title,
		note: `งานที่ได้รับ${t.items_total ? ` · ทำแล้ว ${t.items_done} จาก ${t.items_total}` : ""}`,
		tag: pill(t, data.value.today),
		run: () => open_task(t.name),
	}));
	if (tasks.count > rows.length) rows.push({ key: "more", icon: "list-checks", title: `งานอื่นอีก ${tasks.count - rows.length} งาน`, note: "ดูงานทั้งหมดของคุณ", run: open_tasks });
	return [
		...todos.value.filter((t) => t.run),
		...rows,
		...pending.value.map((p) => ({ ...p, key: `${p.kind}:${p.name}`, note: [p.note, p.amount != null && `${money(p.amount)} บาท`].filter(Boolean).join(" · "), tag: { label: "รอ", tone: "amber" } })),
	];
});

const week = computed(() => {
	const today = new Date(`${data.value.today}T00:00`);
	const monday = new Date(today.getFullYear(), today.getMonth(), today.getDate() - ((today.getDay() + 6) % 7));
	return Array.from({ length: 7 }, (_, i) => {
		const d = new Date(monday.getFullYear(), monday.getMonth(), monday.getDate() + i);
		const iso = iso_of(d);
		const cell = cal.value?.days?.[iso];
		return { iso, name: DOW[d.getDay()], day: d.getDate(), dot: day_dot(cell), label: cell_view(cell).label };
	});
});
</script>
