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

	// ที่ว่างของวันทำงาน = โควตาวันหยุดของอีกวัน (ทำงานเสาร์ = หยุดอาทิตย์)
	function slot_text(w, day) {
		const off = OFF[day];
		const info = w.days[off];
		const rest = `หยุด${LABEL[off]} ${thai_date(info.date)}`;
		if (!info.open) return "ผ่านไปแล้ว";
		if (info.limit == null) return w.mine === off ? `กะของฉัน · ${rest}` : rest;
		const used = info.taken + (w.mine === off ? 1 : 0);
		if (w.mine === off) return `กะของฉัน · ${used}/${info.limit} · ${rest}`;
		return info.full ? `เต็ม ${info.limit}/${info.limit}` : `ว่าง ${info.limit - info.taken} จาก ${info.limit} · ${rest}`;
	}

	async function load_mine() {
		loading.value = true;
		try {
			mine.value = await call(`${API}get_day_off`);
		} catch (error) {
			show_error(error);
			mine.value ??= { weeks: [], capacity: {} };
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
				day ? `จองกะทำงาน${LABEL[OFF[day]]} ${thai_date(result.days[OFF[day]].date)} หยุด${LABEL[day]}` : "ยกเลิกการจองแล้ว",
				"success"
			);
		} catch (error) {
			show_error(error);
			// อาจมีคนลงไปก่อน: โหลดที่ว่างล่าสุด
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
		const cap = t.capacity || {};
		return [
			// ทำงานเสาร์ = คนที่หยุดอาทิตย์ (และกลับกัน)
			{ key: "Saturday", label: `ทำงานเสาร์ ${thai_date(add_days(team_week.value, 5))}`, tone: "green", people: t.Sunday || [], count: `${(t.Sunday || []).length}/${cap.Sunday ?? "-"}` },
			{ key: "Sunday", label: `ทำงานอาทิตย์ ${thai_date(add_days(team_week.value, 6))}`, tone: "teal", people: t.Saturday || [], count: `${(t.Saturday || []).length}/${cap.Saturday ?? "-"}` },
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
	return { tab, mine, team, loading, busy, week_label, any_open, slot_text, pick, team_week, move, team_groups, reload };
}
