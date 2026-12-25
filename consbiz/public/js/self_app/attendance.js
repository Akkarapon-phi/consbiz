// การลงเวลาและปฏิทินของพนักงาน (API self_service.py + self_home.py) ใช้ร่วมกัน: Checkin.vue (จอใหญ่/แบบเดิม) และหน้าของแอพพนักงาน (self_app/mobile/)
// แผ่นรายละเอียดวัน แจ้งมาทำงาน ลืมลงเวลาออก อยู่ใน AttendanceSheets.vue (รับผลของ use_attendance)
import { computed, inject, onBeforeUnmount, ref } from "vue";
import { call, celebrate, go, num, post, relative_date, show_error, thai_date, toast, vibrate } from "../shared/api.js";
import { TYPE } from "../shared/approvals/status.js";
import { REQUEST_REASON } from "../shared/approvals/kinds.js";

export const API = "consbiz.self_service.";
export const HOME = "consbiz.self_home.";
// เซลฟี่: ด้านยาว 480px คุณภาพ 0.6 (~30-50 KB) ตกลงกับผู้ใช้ 2026-11-11
export const SELFIE_MAX = 480;
export const SELFIE_QUALITY = 0.6;
export const APPROVAL = {
	Pending: { label: "รอยืนยัน", tone: "amber" },
	Approved: { label: "ยืนยันแล้ว", tone: "green" },
	Rejected: { label: "ไม่ยืนยัน", tone: "rose" },
};
export const THAI_DAYS = ["อาทิตย์", "จันทร์", "อังคาร", "พุธ", "พฤหัสบดี", "ศุกร์", "เสาร์"];
export const MONTHS = ["มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน", "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม"];
export const DOW = ["อา", "จ", "อ", "พ", "พฤ", "ศ", "ส"];
// โทนของช่องปฏิทิน → สีป้าย (ss-tag)
export const TAG_TONE = { green: "green", orange: "amber", blue: "blue", red: "rose", amber: "amber", gray: "gray" };
export const REASON_OPTIONS = Object.entries(REQUEST_REASON).map(([value, label]) => ({ value, label }));

export const pad = (n) => String(n).padStart(2, "0");
export const long_date = (d) =>
	`วัน${THAI_DAYS[d.getDay()]}ที่ ${thai_date(`${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`, { year: true })}`;
export const time_of = (value) => String(value || "").slice(11, 16);
export const selfie_url = (name) => `/api/method/${API}selfie?name=${encodeURIComponent(name)}`;
export const days_text = (value) => {
	const n = Number(value) || 0;
	return Number.isInteger(n) ? String(n) : n.toFixed(1);
};

// สถานะของช่อง (ตรงกับ cell_of ใน HrAttendance.vue แต่ข้อความสำหรับพนักงาน)
export function cell_view(c) {
	const v = (tone, glyph, label) => ({ tone, glyph, label });
	if (!c) return v("none", "", "");
	switch (c.s) {
		case "marked": {
			const waived = c.waived ? " (ไม่หักเงิน)" : "";
			if (c.status === "Half Day")
				return c.leave_type ? v("blue", "½", `ลาครึ่งวัน (${c.leave_type})`) : v("orange", "½", `ครึ่งวัน${waived}`);
			if (c.status === "Absent") return v("red", "ข", `ขาดงาน${waived}`);
			if (c.status === "On Leave") return v("blue", "ล", `ลา${c.leave_type ? ` (${c.leave_type})` : ""}`);
			if (c.status === "Work From Home") return v("green", "✓", "ทำงานที่บ้าน");
			return v("green", "✓", "มาทำงาน");
		}
		case "present":
			return v("green", "✓", "มาทำงาน");
		case "absent":
			return v("red", "ข", "ขาดงาน (ไม่มีการลงเวลา)");
		case "flag":
			return v("amber", "!", "รอตรวจสอบ");
		case "holiday":
			return v("gray", "ห", c.worked ? "วันหยุด (มาทำงาน)" : "วันหยุด");
		case "day_off":
			return v("gray", "ย", c.worked ? "วันหยุดประจำสัปดาห์ (มาทำงาน)" : "วันหยุดประจำสัปดาห์");
		default:
			return v("none", "", c.s === "future" ? "ยังไม่ถึงวัน" : "");
	}
}

// จุดสีของวันในแอพพนักงาน: ok / late (สาย ครึ่งวัน รอตรวจ) / leave / absent / off / none
export function day_dot(cell) {
	const tone = cell_view(cell).tone;
	if (tone === "green") return cell.late ? "late" : "ok";
	return { orange: "late", amber: "late", blue: "leave", red: "absent", gray: "off" }[tone] || "none";
}
export const iso_of = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;

export function request_status(r) {
	if (r.docstatus === 1) return { label: "อนุมัติแล้ว", tone: "green" };
	if (r.approval === "Rejected") return { label: "ไม่อนุมัติ", tone: "rose" };
	return { label: "รออนุมัติ", tone: "amber" };
}

export function distance_m(a, b) {
	// สูตรเดียวกับ hrms.hr.utils.get_distance_between_coordinates (แสดงผลเท่านั้น server ตรวจซ้ำ)
	const p = Math.PI / 180;
	const x =
		0.5 -
		Math.cos((b.latitude - a.latitude) * p) / 2 +
		(Math.cos(a.latitude * p) * Math.cos(b.latitude * p) * (1 - Math.cos((b.longitude - a.longitude) * p))) / 2;
	return 2 * 6371 * Math.asin(Math.sqrt(x)) * 1000;
}

let last_offset = 0;
let last = null; // ข้อมูลหน้าแรกล่าสุด (ผู้ใช้เดิมจนกว่าจะโหลดหน้าเว็บใหม่)

// light = แอพพนักงาน/มือถือแบบใหม่: ไม่คิดสรุปปี (ช้า) ใช้ข้อมูลเดิมระหว่างโหลด และลงเวลาในหน้าของตัวเอง (StaffClock.vue)
export function use_attendance({ light = false } = {}) {
	const reload_summary = inject("reload_summary");
	// เปิดหน้าอื่นแล้วกลับมาเห็นของเดิมทันที แล้วโหลดใหม่ทับ (เฉพาะแบบ light ที่มีหลายหน้า)
	const data = ref(light ? last : null);
	const loading = ref(false);
	const busy = ref(false);
	const camera_open = ref(false);
	const draft = ref(null);
	const viewing = ref(null);

	// นาฬิกา: เวลาของเครื่อง ปรับตามส่วนต่างกับ server (เวลาที่บันทึกจริงใช้ของ server)
	const offset = ref(last_offset);
	const clock = ref(new Date(Date.now() + offset.value));
	const timer = setInterval(() => (clock.value = new Date(Date.now() + offset.value)), 1000);
	onBeforeUnmount(() => clearInterval(timer));
	const clock_text = computed(() => `${pad(clock.value.getHours())}:${pad(clock.value.getMinutes())}`);
	const greeting = computed(() => {
		const h = clock.value.getHours();
		return h < 12 ? "สวัสดีตอนเช้า" : h < 17 ? "สวัสดีตอนบ่าย" : "สวัสดีตอนเย็น";
	});

	const today_summary = computed(() => {
		const today = data.value?.today;
		const logs = (data.value?.logs || [])
			.filter((l) => String(l.time).slice(0, 10) === today && l.approval !== "Rejected")
			.reverse();
		const ins = logs.filter((l) => l.log_type === "IN");
		const outs = logs.filter((l) => l.log_type === "OUT");
		// ชั่วโมง = ผลรวมช่วงเข้า → ออกถัดไป (ช่วงที่ยังไม่ออกนับถึงตอนนี้)
		let ms = 0;
		let since = null;
		for (const log of logs) {
			const t = new Date(String(log.time).replace(" ", "T")).getTime();
			if (log.log_type === "IN") since ??= t;
			else if (since != null) {
				ms += t - since;
				since = null;
			}
		}
		if (since != null) ms += clock.value.getTime() - since;
		const minutes = Math.max(0, Math.floor(ms / 60000));
		return {
			first_in: ins.length ? time_of(ins[0].time) : "",
			last_out: outs.length ? time_of(outs[outs.length - 1].time) : "",
			hours: minutes ? `${Math.floor(minutes / 60)}:${pad(minutes % 60)}` : "—",
			pending: logs.some((l) => l.approval === "Pending"),
		};
	});
	const today_status = computed(() => {
		const cell = data.value?.calendar?.days?.[data.value.today];
		if (cell?.s === "day_off" || cell?.s === "holiday") return "วันหยุด";
		if (today_summary.value.pending) return "รอหัวหน้ายืนยัน";
		if (!today_summary.value.first_in) return "ยังไม่ลงเวลา";
		return data.value.next_log_type === "OUT" ? "อยู่ระหว่างทำงาน" : "ออกงานแล้ว";
	});

	async function load() {
		loading.value = true;
		try {
			data.value = await call(`${HOME}get_home`, { month: cal.value?.month, year: light ? 0 : 1 });
			cal.value = data.value.calendar;
			last = data.value;
			offset.value = last_offset = new Date(String(data.value.now).replace(" ", "T")).getTime() - Date.now();
			reload_summary?.("self");
		} catch (error) {
			show_error(error);
			data.value ??= {
				logs: [],
				location: null,
				next_log_type: "IN",
				missing_out: [],
				calendar: { month: this_month, days: {}, totals: {}, logs: [], requests: [] },
				year: {},
				pending: [],
				suggestions: [],
				today: this_month + "-01",
				request_days: 7,
			};
			cal.value ??= data.value.calendar;
		} finally {
			loading.value = false;
		}
	}

	// ---------------------------------------------------------------- ปฏิทินเดือน

	const now = new Date();
	const this_month = `${now.getFullYear()}-${pad(now.getMonth() + 1)}`;
	const cal = ref(light && last ? last.calendar : null);
	const month_loading = ref(false);
	const totals = computed(() => ({ present: 0, half: 0, off: 0, leave: 0, absent: 0, flag: 0, late_count: 0, late_min: 0, ...(cal.value?.totals || {}) }));
	const month_label = computed(() => {
		const [y, m] = (cal.value?.month || this_month).split("-").map(Number);
		return `${MONTHS[m - 1]} ${y + 543}`;
	});
	const cal_days = computed(() => {
		const [y, m] = (cal.value?.month || this_month).split("-").map(Number);
		const count = new Date(y, m, 0).getDate();
		return Array.from({ length: count }, (_, i) => {
			const iso = `${y}-${pad(m)}-${pad(i + 1)}`;
			const cell = cal.value?.days?.[iso];
			return { iso, day: i + 1, cell, view: cell_view(cell) };
		});
	});
	const lead_blanks = computed(() => {
		const [y, m] = (cal.value?.month || this_month).split("-").map(Number);
		return new Date(y, m - 1, 1).getDay();
	});

	const legend = computed(() => [
		{ key: "present", tone: "green", glyph: "✓", label: "มาทำงาน", count: totals.value.present },
		{ key: "half", tone: "orange", glyph: "½", label: "ครึ่งวัน", count: totals.value.half },
		{ key: "off", tone: "gray", glyph: "ย", label: "หยุด", count: totals.value.off },
		{ key: "leave", tone: "blue", glyph: "ล", label: "ลา", count: totals.value.leave },
		{ key: "absent", tone: "red", glyph: "ข", label: "ขาด", count: totals.value.absent },
		{ key: "flag", tone: "amber", glyph: "!", label: "รอตรวจสอบ", count: totals.value.flag },
	]);

	async function load_month(month) {
		month_loading.value = true;
		try {
			cal.value = await call(`${HOME}get_month`, { month });
		} catch (error) {
			show_error(error);
		} finally {
			month_loading.value = false;
		}
	}
	function move_month(step) {
		const [y, m] = cal.value.month.split("-").map(Number);
		const d = new Date(y, m - 1 + step, 1);
		load_month(`${d.getFullYear()}-${pad(d.getMonth() + 1)}`);
	}

	// ---------------------------------------------------------------- รายละเอียดวัน

	const day = ref(null);
	async function open_day(iso) {
		if (cal.value?.month !== iso.slice(0, 7)) await load_month(iso.slice(0, 7));
		const cell = cal.value?.days?.[iso];
		day.value = {
			iso,
			cell,
			view: cell_view(cell),
			logs: (cal.value?.logs || []).filter((l) => String(l.time).slice(0, 10) === iso).reverse(),
			requests: (cal.value?.requests || []).filter((r) => r.from_date <= iso && iso <= r.to_date),
			missing: (data.value?.missing_out || []).find((m) => m.date === iso),
		};
	}

	// ---------------------------------------------------------------- สิ่งที่ควรทำ / รออนุมัติ

	const todos = computed(() =>
		(data.value?.suggestions || []).map((s, i) => {
			const key = `${s.kind}:${i}`;
			switch (s.kind) {
				case "missing_out":
					return { key, tone: "amber", icon: "alert", title: `ยังไม่ได้ลงเวลาออก ${relative_date(s.date)}`, note: `เข้างาน ${time_of(s.check_in)} น. · แตะเพื่อแจ้งเวลาออก`, run: () => open_missing(s) };
				case "absent":
					return {
						key,
						tone: "rose",
						icon: "clipboard-check",
						title: `ขาดงาน ${s.dates.length} วัน ที่ยังแจ้งมาทำงานได้`,
						note: `${s.dates.map((d) => thai_date(d)).join(", ")} · มาทำงานแต่ไม่ได้ลงเวลา แจ้งได้ภายใน ${data.value.request_days} วัน`,
						run: () => open_request(s.dates[0]),
					};
				case "overdue_clearing":
					return { key, tone: "rose", icon: "calculator", title: `เงินทดรองจ่ายเลยกำหนดเคลียร์ ${s.count} ใบ`, note: `กำหนด ${thai_date(s.due_date, { year: true })} · ส่งบิลเคลียร์`, run: () => go("advances") };
				case "book_shift":
					return { key, tone: "blue", icon: "sun", title: "ยังไม่ได้จองกะสัปดาห์หน้า", note: `สัปดาห์ ${thai_date(s.week_start)} · เลือกวันเสาร์หรืออาทิตย์ที่มาทำงาน`, run: () => go("dayoff") };
				case "leave_expiring":
					return { key, tone: "blue", icon: "calendar", title: `${s.leave_type} เหลือ ${days_text(s.remaining)} วัน`, note: `ใช้ได้ถึง ${thai_date(s.to_date, { year: true })}`, run: () => go("leave", { action: "new" }) };
				default:
					return { key, tone: "rose", icon: "pin", title: "ยังลงเวลาไม่ได้", note: s.text };
			}
		})
	);
	const pending = computed(() =>
		(data.value?.pending || []).map((p) => {
			const base = { kind: p.kind, name: p.name, amount: null };
			const range = p.to_date && p.to_date !== String(p.date).slice(0, 10) ? `${thai_date(p.date)} – ${thai_date(p.to_date, { year: true })}` : thai_date(p.date, { year: true });
			switch (p.kind) {
				case "leave":
					return { ...base, icon: "calendar", title: `ลา${p.title}`, note: `${range} · ${days_text(p.days)} วัน`, run: () => go("leave") };
				case "checkin":
					return {
						...base,
						icon: "clock",
						title: p.manual ? "แจ้งลืมลงเวลาออก" : "ลงเวลานอกพื้นที่",
						note: `${p.log_type === "IN" ? "เข้า" : "ออก"} ${thai_date(p.date)} ${time_of(p.date)} น.`,
						run: () => open_day(String(p.date).slice(0, 10)),
					};
				case "attendance":
					return { ...base, icon: "clipboard-check", title: `แจ้งมาทำงาน · ${REQUEST_REASON[p.reason] || ""}`, note: range, run: () => open_day(String(p.date).slice(0, 10)) };
				case "advance":
					return { ...base, icon: "wallet", title: TYPE[p.advance_type] || "ใบเบิก", note: thai_date(p.date, { year: true }), amount: p.amount, run: () => go("advances") };
				default:
					return { ...base, icon: "receive", title: p.clearing ? "เคลียร์เงินทดรองจ่าย" : "เบิกสำรองจ่าย", note: thai_date(p.date, { year: true }), amount: p.amount, run: () => go("advances", {}) };
			}
		})
	);

	// ---------------------------------------------------------------- แจ้งมาทำงาน

	const request = ref(null);
	const request_min = computed(() => {
		const d = new Date(`${data.value?.today}T00:00:00`);
		d.setDate(d.getDate() - (data.value?.request_days || 7));
		return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
	});
	const can_send_request = computed(() => {
		const r = request.value;
		return r && r.reason && r.from_date && r.to_date && r.to_date >= r.from_date && r.explanation?.trim();
	});
	function open_request(date) {
		const iso = date || data.value?.today;
		day.value = null;
		request.value = { reason: "On Duty", from_date: iso, to_date: iso, half_day: false, half_day_date: iso, explanation: "" };
	}
	function on_request_from(value) {
		if (!request.value.to_date || request.value.to_date < value) request.value.to_date = value;
		request.value.half_day_date = value;
	}
	async function send_request() {
		const r = request.value;
		busy.value = true;
		try {
			await post(`${HOME}request_attendance`, {
				from_date: r.from_date,
				to_date: r.to_date,
				reason: r.reason,
				explanation: r.explanation,
				half_day: r.half_day ? 1 : 0,
				half_day_date: r.from_date === r.to_date ? r.from_date : r.half_day_date,
			});
			request.value = null;
			celebrate("ส่งแจ้งมาทำงานแล้ว", "รอหัวหน้าอนุมัติ");
			await load();
		} catch (error) {
			show_error(error);
		} finally {
			busy.value = false;
		}
	}
	async function withdraw_request(r) {
		busy.value = true;
		try {
			await post(`${HOME}delete_attendance_request`, { name: r.name });
			day.value = null;
			toast("ถอนคำขอแล้ว", "success");
			await load();
		} catch (error) {
			show_error(error);
		} finally {
			busy.value = false;
		}
	}


	// ---------------------------------------------------------------- ลงเวลา


	// เหตุที่ต้องให้หัวหน้ายืนยัน (ตรงกับ needs_approval_reason ใน self_service.py, server ตรวจซ้ำ)
	const problem = computed(() => {
		const d = draft.value;
		const location = data.value?.location;
		if (!d?.position || !location) return "";
		if (d.distance > location.radius)
			return `อยู่นอกพื้นที่ลงเวลา ห่าง ${num(Math.round(d.distance))} ม. (ไม่เกิน ${num(location.radius)} ม.)`;
		if (d.position.accuracy > data.value.accuracy_limit)
			return `GPS คลาดเคลื่อน ±${num(Math.round(d.position.accuracy))} ม.`;
		return "";
	});
	const outside = computed(() => !!problem.value);

	function start() {
		draft.value = { log_type: data.value.next_log_type, photo: null, position: null, gps_error: "", reason: "" };
		camera_open.value = !light;
		locate();
	}

	function locate() {
		if (!draft.value) return;
		draft.value.gps_error = "";
		draft.value.position = null;
		if (!navigator.geolocation) {
			draft.value.gps_error = "อุปกรณ์นี้ไม่รองรับ GPS";
			return;
		}
		navigator.geolocation.getCurrentPosition(
			(pos) => {
				if (!draft.value) return;
				const position = {
					latitude: pos.coords.latitude,
					longitude: pos.coords.longitude,
					accuracy: pos.coords.accuracy,
				};
				draft.value.position = position;
				draft.value.distance = distance_m(data.value.location, position);
			},
			(error) => {
				if (!draft.value) return;
				draft.value.gps_error =
					error.code === error.PERMISSION_DENIED
						? "ไม่ได้รับอนุญาตให้ใช้ตำแหน่ง เปิดสิทธิ์ตำแหน่งของเบราว์เซอร์แล้วลองใหม่"
						: "หาตำแหน่งไม่ได้ ลองออกไปที่โล่งแล้วลองใหม่";
			},
			{ enableHighAccuracy: true, timeout: 20000, maximumAge: 0 }
		);
	}

	function on_capture(photo) {
		camera_open.value = false;
		if (draft.value) draft.value.photo = photo;
	}

	function cancel() {
		if (busy.value) return;
		draft.value = null;
		camera_open.value = false;
	}

	async function submit() {
		const d = draft.value;
		busy.value = true;
		try {
			const result = await post(`${API}check_in`, {
				log_type: d.log_type,
				latitude: d.position.latitude,
				longitude: d.position.longitude,
				accuracy: d.position.accuracy,
				photo: d.photo,
				reason: problem.value ? d.reason : undefined,
			});
			draft.value = null;
			vibrate(30);
			if (light) {
				load();
				return result;
			}
			celebrate(
				d.log_type === "IN" ? "ลงเวลาเข้างานแล้ว" : "ลงเวลาออกงานแล้ว",
				result.pending ? `${time_of(result.time)} น. · รอหัวหน้ายืนยัน` : `${time_of(result.time)} น.`
			);
			await load();
		} catch (error) {
			show_error(error);
		} finally {
			busy.value = false;
		}
	}

	// ---------------------------------------------------------------- ลืมลงเวลาออก

	const missing = ref(null);
	function open_missing(m) {
		day.value = null;
		missing.value = { ...m, time: "17:00", reason: "" };
	}
	async function send_missing() {
		busy.value = true;
		try {
			await post(`${API}request_checkout`, {
				date: missing.value.date,
				time: missing.value.time,
				reason: missing.value.reason,
			});
			missing.value = null;
			toast("ส่งแจ้งเวลาออกให้หัวหน้ายืนยันแล้ว", "success");
			await load();
		} catch (error) {
			show_error(error);
		} finally {
			busy.value = false;
		}
	}

	return {
		reload_summary,
		data,
		loading,
		busy,
		camera_open,
		draft,
		viewing,
		clock,
		clock_text,
		greeting,
		today_summary,
		today_status,
		load,
		this_month,
		cal,
		month_loading,
		totals,
		month_label,
		cal_days,
		lead_blanks,
		legend,
		load_month,
		move_month,
		day,
		open_day,
		todos,
		pending,
		request,
		request_min,
		can_send_request,
		open_request,
		on_request_from,
		send_request,
		withdraw_request,
		problem,
		outside,
		start,
		locate,
		on_capture,
		cancel,
		submit,
		missing,
		open_missing,
		send_missing,
	};
}
