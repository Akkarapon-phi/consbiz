// เงินเดือนและสลิปของตัวเอง ใช้ร่วมกัน: Pay.vue (จอใหญ่/แบบเดิม) และ mobile/StaffPay.vue แผ่นรายละเอียดสลิป = views/SlipSheet.vue
import { ref } from "vue";
import { lab_on } from "../shared/mobile/lab.js";
import { call, money, show_error, thai_date } from "../shared/api.js";
import { MONTHS } from "./attendance.js";

const API = "consbiz.self_service.";
const HIDE_KEY = "consbiz.self.pay.hidden";

export function use_pay() {
	const data = ref(null);
	const hidden = ref(read_hidden());

	function read_hidden() {
		try {
			// มือถือแบบใหม่ / แอพพนักงาน: ยังไม่เคยเลือก = ซ่อนไว้ก่อน
			const saved = localStorage.getItem(HIDE_KEY);
			return saved ? saved === "1" : lab_on.value;
		} catch {
			return false;
		}
	}
	function toggle_hidden() {
		hidden.value = !hidden.value;
		try {
			localStorage.setItem(HIDE_KEY, hidden.value ? "1" : "0");
		} catch {
			// เก็บในเครื่องไม่ได้ = ใช้ได้เฉพาะรอบนี้
		}
	}
	const amount = (value, short = false) => (hidden.value ? "•••••" : money(value, { short }));
	const change_text = (diff) => {
		const pct = data.value?.current?.base ? (diff / (data.value.current.base - diff)) * 100 : 0;
		return `${diff >= 0 ? "+" : "−"}${money(Math.abs(diff))}${pct ? ` (${Math.abs(pct).toFixed(1)}%)` : ""}`;
	};
	const loading = ref(false);
	const slip = ref(null);

	// งวดเต็มเดือน = "พฤศจิกายน 2569" ไม่เต็มเดือน = ช่วงวันที่
	function period(row) {
		const [y, m, d] = String(row.start_date).split("-").map(Number);
		const end = new Date(y, m, 0).getDate();
		if (d === 1 && row.end_date === `${y}-${String(m).padStart(2, "0")}-${end}`)
			return `${MONTHS[m - 1]} ${y + 543}`;
		return `${thai_date(row.start_date)} – ${thai_date(row.end_date, { year: true })}`;
	}

	async function load() {
		loading.value = true;
		try {
			data.value = await call("consbiz.self_home.get_pay");
		} catch (error) {
			show_error(error);
			data.value ??= { current: null, previous: null, upcoming: [], ytd: {}, last_year: {}, slips: [], year: new Date().getFullYear() };
		} finally {
			loading.value = false;
		}
	}
	load();

	async function open(row) {
		slip.value = { ...row };
		try {
			const detail = await call(`${API}get_slip`, { name: row.name });
			if (slip.value?.name === row.name) slip.value = detail;
		} catch (error) {
			show_error(error);
			slip.value = null;
		}
	}
	return { data, hidden, toggle_hidden, amount, change_text, loading, slip, period, load, open };
}
