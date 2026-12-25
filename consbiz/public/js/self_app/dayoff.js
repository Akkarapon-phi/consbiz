// จองกะ (Weekly Day Off) ใช้ร่วมกัน: DayOff.vue (จอใหญ่/แบบเดิม) และ mobile/StaffDayOff.vue
import { computed, ref, watch } from "vue";
import { call, post, show_error, thai_date, toast, today } from "../shared/api.js";
import { iso_of } from "./attendance.js";

const API = "consbiz.self_service.";
export const DAYS = ["Saturday", "Sunday"];
export const LABEL = { Saturday: "เสาร์", Sunday: "อาทิตย์" };
// วันที่มาทำงาน → วันหยุดที่บันทึก (Weekly Day Off.day_off)
export const OFF = { Saturday: "Sunday", Sunday: "Saturday" };
export const TABS = [
	{ value: "mine", label: "ของฉัน" },
	{ value: "team", label: "ทีม" },
];

// บรรทัดใต้ชื่อในตารางทีม: ใครกดขอก่อน
export const asked_text = (p) => (p.requested_on ? `ขอ ${thai_date(p.requested_on)} ${String(p.requested_on).slice(11, 16)} น.${p.pending ? " · รออนุมัติ" : ""}` : p.designation || "");

export function use_day_off() {
	const tab = ref("mine");
	const mine = ref(null);
	const team = ref(null);
	const loading = ref(false);
	const busy = ref("");

	function add_days(value, n) {
		const [y, m, d] = String(value).slice(0, 10).split("-").map(Number);
		return iso_of(new Date(y, m - 1, d + n));
	}
	function monday_of(value) {
		const [y, m, d] = String(value).slice(0, 10).split("-").map(Number);
		const day = new Date(y, m - 1, d).getDay();
		return add_days(value, -((day + 6) % 7));
	}
	const week_label = (start) => `${thai_date(start)} – ${thai_date(add_days(start, 6), { year: true })}`;
	const any_open = (w) => DAYS.some((d) => w.days[d].open);

	// คนในทีมที่มาทำงานวันนั้น = คนที่หยุดอีกวัน (ไม่จำกัดจำนวน หัวหน้าอนุมัติ)
	function slot_text(w, day) {
		const off = w.days[OFF[day]];
		if (!off.open) return "ผ่านไปแล้ว";
		return off.taken ? `ทีมมา ${off.taken} คน` : "ยังไม่มีใครลง";
	}
	// สถานะของสัปดาห์ {label, tone, note} ยังไม่ลง = null
	function week_status(w) {
		if (!w.mine) return null;
		const asked = w.requested_on ? `ขอเมื่อ ${thai_date(w.requested_on)} ${String(w.requested_on).slice(11, 16)} น.` : "";
		if (w.pending) return { label: "รออนุมัติ", tone: "amber", note: asked };
		return { label: "อนุมัติแล้ว", tone: "green", note: w.changed ? "หัวหน้าเปลี่ยนวันให้" : asked };
	}

	async function load_mine() {
		loading.value = true;
		try {
			mine.value = await call(`${API}get_day_off`);
		} catch (error) {
			show_error(error);
			mine.value ??= { weeks: [] };
		} finally {
			loading.value = false;
		}
	}

	async function pick(w, day) {
		if (day === w.mine) return;
		busy.value = w.week_start;
		try {
			const result = await post(`${API}book_day_off`, { week_start: w.week_start, day_off: day || "" });
			const at = mine.value.weeks.findIndex((x) => x.week_start === w.week_start);
			if (at >= 0) mine.value.weeks[at] = result;
			toast(
				day ? `ส่งขอมาทำงาน${LABEL[OFF[day]]} ${thai_date(result.days[OFF[day]].date)} แล้ว รอหัวหน้าอนุมัติ` : "ยกเลิกคำขอแล้ว",
				"success"
			);
		} catch (error) {
			show_error(error);
			// หัวหน้าอาจอนุมัติไประหว่างนั้น: โหลดของล่าสุด
			load_mine();
		} finally {
			busy.value = "";
		}
	}

	// ---------------------------------------------------------------- ทีม

	const team_week = ref(monday_of(today()));
	async function load_team() {
		team.value = null;
		loading.value = true;
		try {
			team.value = await call(`${API}get_team_day_off`, { week_start: team_week.value });
		} catch (error) {
			show_error(error);
			team.value = { project: null };
		} finally {
			loading.value = false;
		}
	}
	function move(n) {
		team_week.value = add_days(team_week.value, 7 * n);
	}
	const team_groups = computed(() => {
		const t = team.value || {};
		return [
			// ทำงานเสาร์ = คนที่หยุดอาทิตย์ (และกลับกัน)
			{ key: "Saturday", label: `ทำงานเสาร์ ${thai_date(add_days(team_week.value, 5))}`, tone: "green", people: t.Sunday || [], count: (t.Sunday || []).length },
			{ key: "Sunday", label: `ทำงานอาทิตย์ ${thai_date(add_days(team_week.value, 6))}`, tone: "teal", people: t.Saturday || [], count: (t.Saturday || []).length },
			{ key: "none", label: "ยังไม่ได้จอง", tone: "amber", people: t.none || [], count: (t.none || []).length },
		];
	});

	function reload() {
		if (tab.value === "mine") load_mine();
		else load_team();
	}
	watch(tab, reload);
	watch(team_week, load_team);
	load_mine();
	return { tab, mine, team, loading, busy, week_label, any_open, slot_text, week_status, pick, team_week, move, team_groups, reload };
}
