// พิมพ์หน้า Gantt: สร้าง HTML + SVG แยกจากหน้าจอแล้วสั่งพิมพ์ผ่าน iframe ที่ซ่อนไว้
// - fit:   ทั้งแผนใน 1 หน้า ย่อเฉพาะเมื่อแถวสูงเกินหน้า (ไม่ขยาย) timeline ยืดเต็มความกว้างที่เหลือ
//          งานน้อยแถว พื้นที่ timeline/S-Curve ยืดลงจนเต็มหน้า
// - pages: แต่ละช่องเวลากว้างคงที่ (PERIOD_PX) แบ่งเป็นหลายหน้า เรียงตามเวลาก่อน (ซ้ายไปขวา) แล้วจึงแถวถัดไป
//          ทุกหน้าซ้ำหัวตาราง คอลัมน์ WBS และตารางสรุปของช่วงเวลานั้น
// ช่องเวลา (วัน/สัปดาห์/เดือน/ปี) เลือกในหน้าต่างพิมพ์ ค่าเริ่มต้นตามที่ดูบนจอ
// คอลัมน์ เส้น S-Curve แถบ baseline ข้อความบนแถบ ตารางสรุป และการย่อ/ขยายกลุ่ม ใช้ตามที่แสดงบนจอ
// ความกว้างคอลัมน์ตารางในงานพิมพ์ใช้ค่าไม่เกิน PRINT_WIDTH (บนจอมักกว้างกว่าที่กระดาษต้องการ)
import { __, format_number } from "./print_env";
import {
	cell_text,
	format_money,
	format_percent,
	format_share,
	period_label,
	progress_status,
	text_width,
} from "./columns";
import {
	distribution_fits,
	floor_to,
	next_of,
	parse_distribution,
	period_shares,
	segments,
	split_dividers,
	periods,
	sample_curve,
	smooth_path,
	summary_values,
	to_day,
} from "./schedule";

const MM = 96 / 25.4; // พิกเซล CSS ต่อมิลลิเมตร
const PAPER = { A4: [210, 297], A3: [297, 420], A2: [420, 594], A1: [594, 841] };
const MARGIN_MM = 8;
const HEAD_MM = 20;

const ROW = 18;
const HEADER = 34;
const SUMMARY_ROW = 15;

const PRINT_WIDTH = {
	wbs: 40,
	item_name: 170,
	quantity: 50,
	uom: 36,
	amount: 66,
	weight: 40,
	start_date: 56,
	end_date: 56,
	duration: 34,
	baseline_start_date: 56,
	baseline_end_date: 56,
	plan_pct: 40,
	actual_qty: 50,
	actual_pct: 40,
};

// โหมดหลายหน้า: ความกว้างของ 1 ช่องเวลา (px) และจำนวนวันเฉลี่ยต่อช่อง
const PERIOD_PX = { day: 18, week: 42, mweek: 42, month: 56, quarter: 64 };
const PERIOD_DAYS = { day: 1, week: 7, mweek: 7.6, month: 30.4, quarter: 91.3 };
// ช่องที่กว้างเท่ากันทุกช่อง (เหมือนตารางบนจอ planner/time_axis.js, ตกลง 2026-11-18): สัปดาห์แบ่งในเดือน (สัปดาห์ท้ายเดือน 7-10 วัน)
// และรายเดือน ในช่องแบ่งตามจำนวนวันของช่องนั้น ตำแหน่งคิดเป็น "วันเสมือน" (vday) ห้ามคูณ ppd กับจำนวนวันจริงตรงๆ
const EQUAL_CELL_DAYS = { mweek: 7.6, month: 30.4 };

// วันจริง -> วันเสมือนของแกนเวลา (ช่องละ EQUAL_CELL_DAYS วัน) หน่วยอื่น = วันจริง
function virtual_days(range, unit) {
	const size = EQUAL_CELL_DAYS[unit];
	if (!size) return (day) => day;
	const cells = periods(range.start, range.end, unit);
	return (day) => {
		if (day <= range.start || !cells.length) return day;
		let low = 0;
		let high = cells.length - 1;
		while (low < high) {
			const mid = Math.ceil((low + high) / 2);
			if (cells[mid].start <= day) low = mid;
			else high = mid - 1;
		}
		const cell = cells[low];
		const inside = Math.min(day - cell.start, cell.end - cell.start);
		const over = Math.max(day - cell.end, 0);
		return range.start + (low + inside / (cell.end - cell.start)) * size + over;
	};
}
const CURVE_MARGIN = 8;

// สีของงานพิมพ์ใช้ค่าคงที่ (ไม่ตามธีมมืด) เส้นตาราง #BFBFBF ตามมาตรฐานเอกสารพิมพ์ของแอป
const COLOR = {
	text: "#383838",
	muted: "#6b6b6b",
	line: "#BFBFBF",
	header: "#f3f3f3",
	group_row: "#E8F0FE",
	holiday: "#f3f3f3",
	bar: "#0d8ef8",
	group: "#525252",
	today: "#e03434",
	status: "#9c45e3",
};

// สีกรอบท้ายแถบ [พื้น, ตัวอักษร] = --bg-* / --text-on-* ของ Frappe ธีมสว่าง
const PILL = {
	green: ["#e4faeb", "#14804d"],
	blue: ["#e6f4ff", "#0375d3"],
};
// กรอบสถานะของงาน (tone จาก task_status ของแอป ConsERP)
const STATUS_PILL = {
	green: PILL.green,
	blue: PILL.blue,
	teal: ["#e0f7f4", "#0f766e"],
	amber: ["#fff4e0", "#b45309"],
	rose: ["#fde8ec", "#be123c"],
	gray: ["#f0f0f0", "#6b6b6b"],
};
// กรอบสีของแบบที่กำลังสร้าง (แบบตามหน้าจอใช้ palette.pills ของแอปทับ) ตั้งที่ต้น build_print
let pill_of = { ...STATUS_PILL };
// สีแถบตามสถานะ = --green-500 / --orange-500 / --red-500 ของ Frappe
const STATUS_COLOR = { green: "#43ac79", orange: "#e86c13", red: "#e03434" };
// ฟอนต์ของงานพิมพ์ = Noto Sans Thai ทั้งตัวไทยและตัวเลข/อังกฤษ (ตกลง 2026-11-18)
// เดิมฝังเฉพาะช่วงตัวไทย ตัวเลขใช้ฟอนต์ระบบของเครื่อง: PDF ฝั่ง server ได้ DejaVu (กว้างกว่า) ตัวเลขในช่องเวลาชิดกัน
// ไม่เหมือน Preview ชื่อ family แยก ("ConsBiz Print") เพื่อไม่เปลี่ยนฟอนต์อังกฤษของหน้าแอป (Inter)
// หน้าแอปลงทะเบียน family เดียวกัน (print_font_ready) ให้ text_width วัดด้วยฟอนต์ที่พิมพ์จริง
export const PRINT_FAMILY = "ConsBiz Print";
export const PRINT_FONT = `"${PRINT_FAMILY}", "Noto Sans Thai", system-ui, -apple-system, sans-serif`;
const FONT_DIR = "/assets/consbiz/fonts/noto-sans-thai/";
const PRINT_FACES = [
	["NotoSansThai-Variable-thai.woff2", "U+02D7, U+0303, U+0331, U+0E01-0E5B, U+200C-200D, U+25CC"],
	[
		"NotoSansThai-Variable-latin.woff2",
		"U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, " +
			"U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD",
	],
];
let font_promise = null;
// โหลดฟอนต์งานพิมพ์ในหน้าแอป (ครั้งเดียว) คืน Promise ที่เสร็จเมื่อโหลดครบ (ล้มเหลว = ใช้ฟอนต์สำรอง)
export function print_font_ready() {
	if (font_promise) return font_promise;
	if (typeof FontFace === "undefined" || !document.fonts) return (font_promise = Promise.resolve());
	const faces = PRINT_FACES.map(
		([file, range]) =>
			new FontFace(PRINT_FAMILY, `url("${FONT_DIR}${file}") format("woff2")`, {
				weight: "100 900",
				unicodeRange: range,
			})
	);
	faces.forEach((face) => document.fonts.add(face));
	font_promise = Promise.all(faces.map((face) => face.load())).catch(() => null);
	return font_promise;
}

// แบบเอกสาร (options.template) ไม่ระบุ = แบบเดิมของ desk
// color = สีของแบบ, bar = ทรงแถบงาน (ไม่มี = แบบเดิม), head = ส่วนหัวกระดาษ (page_head), foot_mm = ช่องลงนามท้ายหน้า
// curve_panel = แยก S-Curve เป็นแถบล่าง สูง (px), summary = app แถวสะสมพื้นทึบตามหน้าจอแผนงาน
// สีของแบบ "ตามหน้าจอ" / "แถบข้าง" = สีกลางของแอป (options.palette จาก PlanPrint: --ss-brand/success/danger/warning
// ของธีมสว่าง ตกลง 2026-11-23 ให้งานพิมพ์เปลี่ยนตามหน้าจอเอง) ไม่ส่ง (หน้า Gantt ของ desk) = ค่าด้านล่าง
const DEFAULT_PALETTE = { brand: "#1e3a8a", brand2: "#0369a1", success: "#12a150", danger: "#e5484d", warning: "#f59e0b", today: "#1f6feb" };
const CLASSIC = { color: COLOR, head: "classic", head_mm: HEAD_MM, foot_mm: 0 };
const LIGHT = {
	...COLOR,
	text: "#1e293b",
	muted: "#64748b",
	line: "#e2e8f0",
	header: "#f1f5fb",
	group_row: "#eef2f9",
	holiday: "#f6f8fb",
	cell_grid: false,
	frame: "#cbd5e1",
};
// Baseline = แผนตามสัญญา (เส้นหลัก) แผนปัจจุบันเป็นเส้นรอง
// ช่องสีของแบบที่ตามหน้าจอ (screen: true) สร้างจาก palette ทุกครั้งที่ build_print
const screen_colors = (p) => ({
	color: { ...LIGHT, today: p.today || p.brand, status: p.warning, group: p.brand },
	bar_color: (task, metric, m) =>
		(metric.actual_pct || 0) >= 99.995 ? p.success : m.show_critical && metric.critical ? p.danger : p.brand,
	curve_colors: { baseline: p.brand, actual: p.success, plan: "#94a3b8" },
	band: `${p.brand}, ${p.brand2}`,
});
const THEMES = {
	app: {
		screen: true,
		head: "app",
		head_mm: 25,
		foot_mm: 0,
		frame_rx: 4,
		bar: {
			h: 9,
			rx: 3,
			bg: 0.34,
			stroke: 0.55,
			group: "slim",
		},
		pill_rx: 2,
		cutoff_flag: true,
		curve_dash: { plan: "4 3" },
		curve_width: 1.3,
		summary: "app",
	},
	formal: {
		color: {
			...COLOR,
			text: "#111111",
			muted: "#333333",
			line: "#8a8a8a",
			header: "#e8e8e8",
			group_row: "#f2f2f2",
			today: "#111111",
			status: "#555555",
		},
		head: "formal",
		head_mm: 27,
		foot_mm: 20,
		bar: {
			h: 8,
			rx: 0,
			bg: 0,
			stroke: 1,
			group: "bracket",
			group_color: "#111111",
			color: () => "#374151",
		},
		pill_plain: true,
		curve_colors: { baseline: "#111111", actual: "#111111", plan: "#777777" },
		curve_dash: { actual: "5 3", plan: "1.5 2.5" },
		curve_width: 1.1,
	},
	// แนวเดียวกับหน้าจอ แต่ข้อมูลโครงการอยู่แถบซ้ายของกระดาษ และแยก S-Curve ไว้ใต้แถบงาน
	sidebar: {
		screen: true,
		head: "sidebar",
		head_mm: 0,
		side_mm: 46,
		foot_mm: 0,
		frame_rx: 4,
		bar: {
			h: 9,
			rx: 4,
			bg: 0.3,
			stroke: 0.5,
			group: "slim",
		},
		pill_rx: 6,
		cutoff_flag: true,
		curve_panel: 130,
		curve_dash: { plan: "4 3" },
		curve_width: 1.6,
		curve_area: 0.08,
		curve_points: false,
		summary: "app",
	},
};
// ค่าของแบบที่กำลังสร้าง ตั้งที่ต้น build_print (สร้างแบบ sync ทีละครั้ง)
let T = CLASSIC;
let C = COLOR;
// ขนาดเส้น S-Curve (options.curve_scale %, ตกลง 2026-11-18) คูณความหนาเส้นของแบบเอกสาร + ขนาดจุด
let curve_k = 1;
const SIDE_GAP_MM = 3;
// แบบ 1 หน้า: แถบ S-Curve กินสัดส่วนตามจำนวนแถว ไม่ถูกย่อจนแบนเมื่อแผนยาว
const PANEL_SHARE = 0.4;
const panel_of = (model) => {
	if (!T.curve_panel || !model.curves.length) return 0;
	return model.fit ? Math.max(T.curve_panel, model.rows.length * ROW * PANEL_SHARE) : T.curve_panel;
};

export function open_print_dialog(get_model, saved, on_save) {
	const { scales, scale } = get_model();
	const dialog = new frappe.ui.Dialog({
		title: __("พิมพ์แผนงาน"),
		fields: [
			{
				fieldname: "mode",
				fieldtype: "Select",
				label: __("รูปแบบ"),
				options: [
					{ value: "fit", label: __("พอดี 1 หน้า") },
					{ value: "pages", label: __("แบ่งหลายหน้า") },
				],
				default: saved.mode || "fit",
			},
			{
				fieldname: "scale",
				fieldtype: "Select",
				label: __("ช่องเวลา"),
				options: Object.entries(scales).map(([value, config]) => ({
					value,
					label: config.label,
				})),
				default: scale,
			},
			{
				fieldname: "paper",
				fieldtype: "Select",
				label: __("ขนาดกระดาษ"),
				options: ["A4", "A3"],
				default: saved.paper || "A3",
			},
			{
				fieldname: "orientation",
				fieldtype: "Select",
				label: __("แนวกระดาษ"),
				options: [
					{ value: "landscape", label: __("แนวนอน") },
					{ value: "portrait", label: __("แนวตั้ง") },
				],
				default: saved.orientation || "landscape",
			},
			{
				fieldtype: "HTML",
				options: `<p class="text-muted small">${__(
					"คอลัมน์ เส้น S-Curve แถบแผนสัญญาข้อความบนแถบ ตารางสรุป และการย่อ/ขยายหัวข้อ จะพิมพ์ตามที่แสดงบนจออยู่ตอนนี้"
				)}</p>`,
			},
		],
		primary_action_label: __("พิมพ์"),
		primary_action(options) {
			dialog.hide();
			// ช่องเวลาตั้งตามจอทุกครั้ง ไม่จำ
			const { scale: _, ...remembered } = options;
			on_save(remembered);
			print_gantt(get_model(), options);
		},
	});
	dialog.show();
}

export function print_gantt(model, options) {
	const result = build_print(model, options);
	if (result.error) frappe.msgprint(result.error);
	else print_html(result.html);
}

// สร้างเอกสารพิมพ์ คืน { html, pages, size } หรือ { error } ใช้ทั้งหน้าต่างพิมพ์ของ desk และ Preview ของแอป (PlanPrint.vue)
// content_scale (%) = ย่อ/ขยายเนื้อหาทั้งหน้า, period_scale (%) = ความกว้างช่องเวลาของแบบต่อเนื่อง, margin = ระยะขอบ (มม.)
// curve_scale (%) = ขนาดเส้น S-Curve
export function build_print(model, options) {
	T = THEMES[options.template] || CLASSIC;
	if (T.screen) {
		const { color, bar_color, curve_colors, band } = screen_colors({ ...DEFAULT_PALETTE, ...options.palette });
		T = { ...T, color, curve_colors, band, bar: { ...T.bar, color: bar_color } };
	}
	pill_of = { ...STATUS_PILL, ...(T.screen && options.palette?.pills) };
	clip_seq = 0;
	curve_k = (options.curve_scale || 100) / 100;
	C = T.color;
	const size = PAPER[options.paper];
	const [short, long] = size;
	const [paper_w, paper_h] = options.orientation === "landscape" ? [long, short] : [short, long];
	const margin = options.margin ?? MARGIN_MM;
	const zoom = (options.content_scale || 100) / 100;
	const side = T.side_mm ? T.side_mm + SIDE_GAP_MM : 0;
	const page_px = (paper_w - 2 * margin - side) * MM;
	const content_w = page_px / zoom;
	const content_h = ((paper_h - 2 * margin - T.head_mm - T.foot_mm) * MM) / zoom;

	const { top, bottom } = model.scales[options.scale] || model.scales[model.scale];
	model = {
		...model,
		columns: model.columns.map((c) => ({
			...c,
			// exact_widths = แอปกำหนดความกว้างเอง (พอดีข้อความ หรือที่ผู้ใช้กรอก)
			width: model.exact_widths ? c.width : Math.min(c.width, PRINT_WIDTH[c.key] || 60),
		})),
	};
	// งานพิมพ์ใช้ช่วงเวลาเท่าที่มีงาน (บนจอปัดเป็นทั้งเดือน/ทั้งปีเผื่อเลื่อนดู)
	model = { ...with_range(model, { top, bottom }), page_px };
	model.tail = tail_width(model);
	let pages;
	let layout;
	if (options.mode === "pages") {
		model.ppd = ((PERIOD_PX[bottom] / PERIOD_DAYS[bottom]) * (options.period_scale || 100)) / 100;
		layout = new Layout(model);
		pages = layout.paginate(content_w, content_h);
		if (!pages) {
			return {
				error: __(
					"คอลัมน์ที่เลือกกว้างเกินหน้ากระดาษ ให้ลดคอลัมน์ ลดความกว้างคอลัมน์ หรือเลือกกระดาษแนวนอน/A3"
				),
			};
		}
	} else {
		model = { ...model, fit: true };
		const fit = fit_model(model, content_w, content_h);
		model = fit.model;
		layout = new Layout(model);
		pages = [
			{
				rows: [0, model.rows.length],
				days: [model.range.start, model.range.end],
				band_h: fit.band_h,
				slice_w: fit.slice_w,
			},
		];
	}

	const html = page_html(
		model,
		pages.map((page, i) => ({
			head: page_head(model, page, i, pages.length),
			svg: layout.render(page, i),
			foot: page_foot(),
		})),
		paper_w,
		paper_h,
		margin
	);
	return { html, pages: pages.length, size };
}

// พอดี 1 หน้า: ย่อ (scale) เท่าที่แถวต้องใช้ให้ลงความสูงหน้า ไม่ขยายเกินขนาดพิมพ์ปกติ
// ความกว้างที่เหลือจากคอลัมน์เป็นของ timeline ทั้งหมด และแถบงานยืดลงเต็มหน้า (S-Curve ได้ความสูงเต็ม)
function fit_model(model, content_w, content_h) {
	const grid_width = model.columns.reduce((sum, c) => sum + c.width, 0);
	const summary_h = model.summary_rows.length * SUMMARY_ROW;
	const height = HEADER + Math.max(model.rows.length, 1) * ROW + summary_h + panel_of(model);
	const scale = Math.min(content_h / height, 1);
	const days = model.vday(model.range.end) - model.vday(model.range.start);
	const tail = model.tail || 0;
	const ppd = Math.max((content_w / scale - grid_width - tail) / days, 0.3);
	return {
		model: { ...model, ppd },
		band_h: content_h / scale - HEADER - summary_h,
		slice_w: tail ? days * ppd + tail : undefined,
	};
}

function with_range(model, units) {
	const { first, last } = model.extent;
	const range = {
		start: floor_to(first - 1, units.bottom),
		end: next_of(floor_to(last + 1, units.bottom), units.bottom),
	};
	return { ...model, units, range, vday: virtual_days(range, units.bottom) };
}

class Layout {
	constructor(model) {
		this.model = model;
		this.summary_height = model.summary_rows.length
			? model.summary_rows.length * SUMMARY_ROW
			: 0;
		this.panel_height = panel_of(model);
		this.bottom_periods = periods(model.range.start, model.range.end, model.units.bottom);
		this.top_periods = periods(model.range.start, model.range.end, model.units.top);
	}

	// แบ่งหน้า: คืน [{ rows: [จาก, ถึง), days: [จาก, ถึง), columns, slice_w }] หรือ null ถ้ากระดาษแคบเกินคอลัมน์
	// หน้าแรกของแต่ละช่วงแถวแสดงทุกคอลัมน์ที่เลือก หน้าถัดไปทางขวาแสดงแค่ WBS + รายการ จะได้เห็น timeline มากขึ้น
	paginate(content_w, content_h) {
		const full = this.model.columns;
		const compact = full.filter((c) => ["wbs", "item_name"].includes(c.key));
		const width_of = (columns) => columns.reduce((sum, c) => sum + c.width, 0);
		if (content_w - width_of(full) < 150) return null;
		const rows_per_page = Math.max(
			Math.floor((content_h - HEADER - this.summary_height - this.panel_height) / ROW),
			1
		);

		// ตัดช่วงเวลาตามขอบช่องของหัวแถวล่าง ไม่ให้ช่องขาดกลางหน้า
		const slices = [];
		let columns = full;
		let from = this.model.range.start;
		const close = (to) => {
			slices.push({ days: [from, to], columns, slice_w: content_w - width_of(columns) });
			columns = compact;
			from = to;
		};
		for (const period of this.bottom_periods) {
			const slice_w = content_w - width_of(columns);
			// ช่องสุดท้ายต้องเหลือที่ว่างท้าย Timeline
			const tail = period === this.bottom_periods.at(-1) ? this.model.tail || 0 : 0;
			const { vday, ppd } = this.model;
			if ((vday(period.end) - vday(from)) * ppd + tail > slice_w && period.start > from) {
				close(period.start);
			}
		}
		close(this.model.range.end);

		const pages = [];
		const total = this.model.rows.length;
		for (let row = 0; row < Math.max(total, 1); row += rows_per_page) {
			for (const slice of slices) {
				pages.push({ rows: [row, Math.min(row + rows_per_page, total)], ...slice });
			}
		}
		return pages;
	}

	render(page, index) {
		const m = this.model;
		const [row_from, row_to] = page.rows;
		const [day_from, day_to] = page.days;
		const columns = page.columns || m.columns;
		const slice_w = page.slice_w || (m.vday(day_to) - m.vday(day_from)) * m.ppd;
		const gx = columns.reduce((sum, c) => sum + c.width, 0);
		const clip = `tl${index}`;
		const rows_h = (row_to - row_from) * ROW;
		const panel = this.panel_height;
		const band_h = Math.max(rows_h + panel, ROW, page.band_h || 0);
		const body_y = HEADER;
		const summary_y = body_y + band_h;
		const width = gx + slice_w;
		const height = summary_y + this.summary_height;
		const v_from = m.vday(day_from);
		const x = (day) => gx + (m.vday(day) - v_from) * m.ppd;
		const first_w = this.bottom_periods[0] ? x(this.bottom_periods[0].end) - x(this.bottom_periods[0].start) : 0;
		const rows = m.rows.slice(row_from, row_to);
		const out = [];
		// มุมมนคงที่บนกระดาษ ไม่ย่อตามเนื้อหา
		const frame_rx = T.frame_rx ? (T.frame_rx * width) / m.page_px : 0;

		out.push(
			`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}" preserveAspectRatio="xMidYMin meet">`,
			`<defs><clipPath id="${clip}"><rect x="${gx}" y="0" width="${slice_w}" height="${height}"/></clipPath>` +
				`<clipPath id="f${clip}"><rect width="${width}" height="${height}" rx="${frame_rx}"/></clipPath></defs>`,
			`<g clip-path="url(#f${clip})">`,
			`<rect x="0" y="0" width="${width}" height="${HEADER}" fill="${C.header}"/>`
		);

		// ---------- ตารางซ้าย ----------
		let cx = 0;
		for (const column of columns) {
			out.push(cell(cx, 0, column.width, HEADER, column.label, column.align, true, true));
			cx += column.width;
		}
		rows.forEach((task, i) => {
			const y = body_y + i * ROW;
			if (task.is_group) out.push(rect(0, y, gx, ROW, C.group_row));
			let cx = 0;
			for (const column of columns) {
				const value = cell_text(task, column.key, m.metrics);
				const indent = column.key === "item_name" ? task.indent * 10 : 0;
				out.push(
					cell(
						cx,
						y,
						column.width,
						ROW,
						value,
						column.align,
						task.is_group,
						false,
						indent
					)
				);
				cx += column.width;
			}
		});

		// ---------- timeline ----------
		out.push(`<g clip-path="url(#${clip})">`);
		for (const period of this.top_periods) {
			if (period.end <= day_from || period.start >= day_to) continue;
			const px = Math.max(x(period.start), gx);
			out.push(
				`<rect x="${x(period.start)}" y="0" width="${
					x(period.end) - x(period.start)
				}" height="${HEADER / 2}" fill="none" stroke="${C.line}" stroke-width="0.5"/>`,
				text(px + 4, HEADER / 2 - 6, fitted_top_label(period, m, Math.min(x(period.end), gx + slice_w) - px - 6), {
					size: 9,
					weight: 600,
				})
			);
		}
		const narrow = first_w < 18;
		for (const period of this.bottom_periods) {
			if (period.end <= day_from || period.start >= day_to) continue;
			const w = x(period.end) - x(period.start);
			out.push(
				`<rect x="${x(period.start)}" y="${HEADER / 2}" width="${w}" height="${
					HEADER / 2
				}" fill="none" stroke="${C.line}" stroke-width="0.5"/>`
			);
			if (!narrow) {
				out.push(
					text(
						x(period.start) + w / 2,
						HEADER - 6,
						period_label(period, m.units.bottom, false),
						{
							size: 8,
							anchor: "middle",
						}
					)
				);
			}
			out.push(line(x(period.start), body_y, x(period.start), summary_y, C.line, "2 3"));
		}
		for (const day of m.holidays) {
			if (day >= day_from && day < day_to && x(day + 1) - x(day) >= 3) {
				out.push(rect(x(day), body_y, x(day + 1) - x(day), band_h, C.holiday));
			}
		}

		rows.forEach((task, i) => {
			const y = body_y + i * ROW;
			out.push(line(gx, y + ROW, gx + slice_w, y + ROW, C.line));
			const start = to_day(task.start_date);
			const end = to_day(task.end_date);
			const base_start = to_day(task.baseline_start_date);
			const base_end = to_day(task.baseline_end_date);
			if (m.show_baseline_bars && base_start !== null && base_end !== null) {
				out.push(
					rect(
						x(base_start),
						y + ROW - 6,
						x(base_end + 1) - x(base_start),
						3,
						m.colors.baseline
					)
				);
			}
			if (start === null || end === null) return;
			const w = Math.max(x(end + 1) - x(start), 1.5);
			const top = m.show_baseline_bars ? 4 : 5;
			const h = m.show_baseline_bars ? 9 : ROW - 10;
			if (T.bar) {
				out.push(...themed_bar(task, x(start), w, y, m, start, end, x));
				out.push(...placed_end_texts(task, x(start), x(end + 1), y, m, gx, gx + slice_w));
				return;
			}
			const status_color = bar_status_color(task, m);
			if (task.is_group) {
				const fill = status_color || C.group;
				out.push(
					rect(x(start), y + top + 1, w, 5, fill),
					rect(x(start), y + top + 1, 3, 9, fill),
					rect(x(start) + w - 3, y + top + 1, 3, 9, fill)
				);
			} else {
				const fill = status_color || C.bar;
				const actual = Math.min(m.metrics.get(task.name)?.actual_pct || 0, 100);
				out.push(
					`<rect x="${x(start)}" y="${
						y + top
					}" width="${w}" height="${h}" rx="2" fill="${fill}" fill-opacity="0.45"/>`
				);
				if (actual) {
					out.push(
						`<rect x="${x(start)}" y="${y + top}" width="${
							(w * actual) / 100
						}" height="${h}" rx="2" fill="${fill}"/>`
					);
				}
				out.push(...split_texts(task, start, end, x, y + top + h / 2 + 3, m));
			}
			out.push(...end_texts(task, x(end + 1) + 4, y, m));
		});

		for (const [day, color] of [
			[m.today + 1, C.today],
			[m.status_day + 1, C.status],
		]) {
			if (day >= day_from && day < day_to) {
				out.push(
					line(
						x(day),
						body_y,
						x(day),
						summary_y,
						color,
						day === m.today + 1 ? "" : "6 3",
						1.2
					)
				);
				if (T.cutoff_flag && color === C.status) {
					out.push(
						`<rect x="${x(day) - 14}" y="${HEADER - 10}" width="28" height="10" rx="2" fill="${color}"/>`,
						text(x(day), HEADER - 2.5, "Cut-off", { size: 6, anchor: "middle", weight: 600, fill: "#fff" })
					);
				}
			}
		}

		// S-Curve สเกลตามความสูงของแถวในหน้านั้น
		if (m.curves.length) {
			// แยกแถบ S-Curve: อยู่ใต้แถวงาน ไม่ทับแถบงาน
			const curve_top = body_y + (panel ? rows_h : 0);
			const curve_h = panel ? band_h - rows_h : band_h;
			const cy = (value) =>
				curve_top + CURVE_MARGIN + (1 - value / 100) * (curve_h - 2 * CURVE_MARGIN);
			if (panel) out.push(line(gx, curve_top, gx + slice_w, curve_top, C.frame || C.line, "", 0.8));
			for (const tick of [0, 25, 50, 75, 100]) {
				out.push(line(gx, cy(tick), gx + slice_w, cy(tick), "#999999", "4 4", 0.4));
			}
			for (const curve of m.curves) {
				const points = sample_curve(curve.curve, this.bottom_periods);
				if (!points.length) continue;
				const d = smooth_path(points.map((p) => [x(p.day + 1), cy(p.value)]));
				const color = T.curve_colors?.[curve.key] || curve.color;
				const dash = T.curve_dash?.[curve.key];
				if (T.curve_area) {
					const floor = cy(0);
					const area = `${d} L${x(points.at(-1).day + 1)} ${floor} L${x(points[0].day + 1)} ${floor} Z`;
					out.push(`<path d="${area}" fill="${color}" fill-opacity="${T.curve_area}"/>`);
				}
				out.push(
					`<path d="${d}" fill="none" stroke="${color}" stroke-width="${+((T.curve_width || 1.6) * curve_k).toFixed(2)}"${
						dash ? ` stroke-dasharray="${dash}"` : ""
					}/>`
				);
				// ช่องเวลาแคบ (พิมพ์แผนยาวใน 1 หน้า) จุดจะถี่จนทึบ แสดงแต่เส้น
				if (T.curve_points === false || (T.bar && first_w < 14)) continue;
				for (const p of points) {
					out.push(
						`<circle cx="${x(p.day + 1)}" cy="${cy(
							p.value
						)}" r="${+(2 * Math.sqrt(curve_k)).toFixed(2)}" fill="#fff" stroke="${color}" stroke-width="${+(1.2 * curve_k).toFixed(2)}"/>`
					);
				}
			}
			for (const tick of [0, 25, 50, 75, 100]) {
				out.push(
					text(gx + slice_w - 3, cy(tick) + 3, `${tick}%`, {
						size: 8,
						anchor: "end",
						weight: 600,
						halo: true,
					})
				);
			}
		}

		// ตารางสรุปของช่วงเวลาในหน้านี้
		if (this.summary_height) {
			m.summary_rows.forEach((row, i) => {
				const y = summary_y + i * SUMMARY_ROW;
				out.push(summary_band(gx, y, slice_w, row));
			});
			for (const period of this.bottom_periods) {
				if (period.end <= day_from || period.start >= day_to) continue;
				const w = x(period.end) - x(period.start);
				const values = summary_values(period, m.all_curves, m.total_amount);
				m.summary_rows.forEach((row, i) => {
					const y = summary_y + i * SUMMARY_ROW;
					const value = row.money
						? format_money(values[row.key], w < 70)
						: format_percent(values[row.key]);
					out.push(
						`<rect x="${x(
							period.start
						)}" y="${y}" width="${w}" height="${SUMMARY_ROW}" fill="none" stroke="${
							C.line
						}" stroke-width="0.5"/>`
					);
					// ช่องที่แคบกว่าตัวเลขไม่แสดง ไม่ให้ตัวเลขล้นทับช่องข้างๆ (เหมือนหน้าจอ)
					if (value && text_width(value, `7px ${PRINT_FONT}`) <= w - 2) {
						out.push(
							text(x(period.start) + w / 2, y + SUMMARY_ROW - 5, value, {
								size: 7,
								anchor: "middle",
							})
						);
					}
				});
			}
		}
		out.push(`</g>`);

		if (this.summary_height) {
			m.summary_rows.forEach((row, i) => {
				const y = summary_y + i * SUMMARY_ROW;
				if (T.summary && is_cumulative(row)) {
					out.push(
						rect(0, y, gx, SUMMARY_ROW, row_color(row)),
						text(gx - 6, y + SUMMARY_ROW - 5, row.label, { size: 8, weight: 600, anchor: "end", fill: "#fff" })
					);
					return;
				}
				out.push(
					summary_band(0, y, gx, row),
					`<rect x="0" y="${y}" width="${gx}" height="${SUMMARY_ROW}" fill="none" stroke="${C.line}" stroke-width="0.5"/>`,
					T.summary ? "" : `<circle cx="9" cy="${y + SUMMARY_ROW / 2}" r="3" fill="${row.color}"/>`,
					text(T.summary ? gx - 6 : 16, y + SUMMARY_ROW - 5, row.label, {
						size: 8,
						weight: 600,
						anchor: T.summary ? "end" : "start",
					})
				);
			});
		}

		// แถบ S-Curve: ชื่อและคำอธิบายเส้นในช่องตาราง
		if (panel && m.curves.length) {
			const top = body_y + rows_h;
			out.push(
				line(0, top, gx, top, C.frame || C.line, "", 0.8),
				text(8, top + 16, "S-Curve", { size: 10, weight: 700 })
			);
			m.curves.forEach((curve, i) => {
				const ly = top + 32 + i * 14;
				out.push(
					`<circle cx="12" cy="${ly - 3}" r="3" fill="${T.curve_colors?.[curve.key] || curve.color}"/>`,
					text(20, ly, curve.label, { size: 8 })
				);
			});
		}
		const frame = C.frame || C.text;
		out.push(
			line(gx, 0, gx, height, frame, "", 0.8),
			line(0, HEADER, width, HEADER, frame, "", 0.8),
			`</g>`,
			`<rect x="0" y="0" width="${width}" height="${height}" rx="${frame_rx}" fill="none" stroke="${frame}" stroke-width="0.8"/>`,
			`</svg>`
		);
		return out.join("");
	}
}

// ชื่อช่วงเวลาแถวบน: ยาวเกินช่องใช้ชื่อย่อ ยังเกินไม่แสดง (ไม่ให้ซ้อนช่องข้างๆ)
function fitted_top_label(period, m, room) {
	const font = `600 9px ${PRINT_FONT}`;
	const full = period_label(period, m.units.top, true);
	if (text_width(String(full), font) <= room) return full;
	const short = period_label(period, m.units.top, false);
	return text_width(String(short), font) <= room ? short : "";
}

// แถบงานของแบบเอกสาร (T.bar): พื้นจางแล้วทับด้วยส่วนที่ทำจริง กลุ่ม = เส้นบางมีขีดปิดหัวท้าย
function themed_bar(task, x0, w, y, m, start, end, x) {
	const style = T.bar;
	const metric = m.metrics.get(task.name) || {};
	const done = (w * Math.min(metric.actual_pct || 0, 100)) / 100;
	const color = style.color(task, metric, m);
	if (task.is_group) {
		const mid = y + ROW / 2 - (m.show_baseline_bars ? 2 : 0);
		const ink = style.group_color || color;
		const caps = [rect(x0, mid - 4, 1.5, 8, ink), rect(x0 + w - 1.5, mid - 4, 1.5, 8, ink)];
		if (style.group === "bracket") return [rect(x0, mid - 1.5, w, 3, ink), ...caps];
		return [
			`<rect x="${x0}" y="${mid - 1.5}" width="${w}" height="3" rx="1.5" fill="${ink}" fill-opacity="0.25"/>`,
			`<rect x="${x0}" y="${mid - 1.5}" width="${done}" height="3" rx="1.5" fill="${ink}"/>`,
			...caps,
		];
	}
	const h = m.show_baseline_bars ? style.h : style.h + 2;
	const top = m.show_baseline_bars ? y + 3 : y + (ROW - h) / 2;
	const shape = `x="${x0}" y="${top}" height="${h}" rx="${style.rx}"`;
	const out = [
		`<rect ${shape} width="${w}" fill="${style.bg ? color : "#fff"}" fill-opacity="${style.bg || 1}"${
			style.stroke ? ` stroke="${color}" stroke-opacity="${style.stroke}" stroke-width="0.7"` : ""
		}/>`,
	];
	// % ที่แบ่ง แบบหน้าแผนงาน: ตัวเข้มบนพื้นอ่อน ตัวขาวบนส่วนที่ทำจริง ตัดไม่ให้ล้นแถบ
	const shares = bar_shares(task, start, end, x, m);
	const mid = top + h / 2 + SHARE_FONT * 0.36;
	const labels = (fill) =>
		shares.labels.map((part) => text(part.x, mid, part.text, { size: SHARE_FONT, anchor: "middle", weight: 600, fill }));
	const clip = (width, content) => {
		const id = `s${++clip_seq}`;
		return `<clipPath id="${id}"><rect ${shape} width="${width}"/></clipPath><g clip-path="url(#${id})">${content}</g>`;
	};
	if (shares.labels.length) out.push(clip(w, labels(C.text).join("")));
	if (done) out.push(`<rect ${shape} width="${done}" fill="${color}"/>`);
	if (done && shares.labels.length) out.push(clip(done, labels("#fff").join("")));
	for (const left of shares.dividers) {
		out.push(`<rect x="${left - 0.25}" y="${top}" width="0.5" height="${h}" fill="#fff" fill-opacity="0.8"/>`);
	}
	return out;
}

const SHARE_FONT = 6.5;
let clip_seq = 0;

// เส้นแบ่งช่วงและ % ของแต่ละช่อง (ตรงกับ splits ใน PlanSheet.vue) แสดงเฉพาะช่องที่ตัวเลขลงพอดี
function bar_shares(task, start, end, x, m) {
	const none = { labels: [], dividers: [] };
	const distribution = parse_distribution(task.plan_distribution);
	if (!distribution || !distribution_fits(start, end, distribution)) return none;
	const font = `600 ${SHARE_FONT}px ${PRINT_FONT}`;
	return {
		dividers: split_dividers(start, end, distribution, m.units.bottom).map((day) => x(day)),
		labels: m.show_split
			? period_shares(start, end, distribution, m.counting_holidays, m.units.bottom)
					.map((part) => ({
						x: (x(part.start) + x(part.end + 1)) / 2,
						width: x(part.end + 1) - x(part.start),
						text: format_share(part.percent),
					}))
					.filter((part) => text_width(part.text, font) <= part.width - 2)
			: [],
	};
}

const is_cumulative = (row) => !row.key.endsWith("_period");
const row_color = (row) => T.curve_colors?.[row.curve] || row.color;
function summary_band(x, y, width, row) {
	if (!T.summary) return rect(x, y, width, SUMMARY_ROW, C.header);
	const opacity = is_cumulative(row) ? 0.2 : 0.07;
	return `<rect x="${x}" y="${y}" width="${width}" height="${SUMMARY_ROW}" fill="${row_color(row)}" fill-opacity="${opacity}"/>`;
}

// % ที่กำหนดเองบนแถบ ตามช่องเวลาของงานพิมพ์ (เฉพาะช่องที่กว้างพอ)
function split_texts(task, start, end, x, y, m) {
	const distribution = m.show_split ? parse_distribution(task.plan_distribution) : null;
	if (!distribution || !distribution_fits(start, end, distribution)) return [];
	return period_shares(start, end, distribution, m.counting_holidays, m.units.bottom)
		.filter((part) => x(part.end + 1) - x(part.start) >= 22)
		.map((part) =>
			text((x(part.start) + x(part.end + 1)) / 2, y, format_share(part.percent), {
				size: 7,
				anchor: "middle",
				weight: 600,
				halo: true,
			})
		);
}

// สีแถบตามสถานะ (ปุ่ม "สี Status" บนจอ): เสร็จ = เขียว, ช้าไม่เกินเกณฑ์ = ส้ม, ช้าเกินเกณฑ์ = แดง
function bar_status_color(task, m) {
	const metrics = m.show_status && m.metrics.get(task.name);
	if (!metrics) return null;
	return STATUS_COLOR[progress_status(metrics.plan_pct, metrics.actual_pct).color] || null;
}

// ท้ายแถบ: ชื่องาน แล้วตามด้วยกรอบ 2 ช่อง % แผน (ฟ้า) | % จริง (เขียว) เหมือนบนจอ
function end_items(task, m) {
	const metrics = m.metrics.get(task.name);
	const weight = task.is_group ? 600 : 400;
	const name = m.show_labels ? `${task.wbs || ""} ${task.item_name || ""}`.trim() : "";
	const pills = [];
	if (metrics) {
		// show_plan / show_actual / show_status_text: แอปเปิด-ปิดแยกได้ desk ใช้ show_progress
		if (m.show_status_text && metrics.status) {
			pills.push(["status", metrics.status.label, pill_of[metrics.status.tone] || pill_of.gray]);
		}
		if (m.show_plan ?? m.show_progress) {
			pills.push(["plan", `${__("แผน")} ${format_number(metrics.plan_pct, null, 1)}%`, pill_of.plan || pill_of.blue]);
		}
		if (m.show_actual ?? m.show_progress) {
			// แบบตามหน้าจอ: ช่องจริงสีตามสถานะ (.pl-pill .is-actual) แบบอื่นเขียวเสมอ
			const tone = T.screen && metrics.status ? pill_of[metrics.status.tone] : null;
			pills.push(["actual", `${__("จริง")} ${format_number(metrics.actual_pct, null, 1)}%`, tone || pill_of.green]);
		}
	}
	return {
		name,
		weight,
		pills: pills.map(([key, value, [fill, ink]]) => ({ key, value, fill, ink, width: pill_width(value) })),
	};
}

const pill_width = (value) => text_width(value, `600 ${T.screen ? 6.5 : 7}px ${PRINT_FONT}`) + (T.screen ? 8 : 10);
const name_font = (weight) => `${weight} 8px ${PRINT_FONT}`;
const total_width = (pills) => pills.reduce((sum, pill) => sum + pill.width, 0);

function draw_end(x0, y, name, weight, pills) {
	const out = [];
	let pill_x = x0;
	if (name) {
		out.push(text(x0, y + ROW / 2 + 3, name, { size: 8, weight }));
		pill_x += text_width(name, name_font(weight)) + NAME_GAP;
	}
	// แบบตามหน้าจอ: กล่องเดียวแบ่งช่อง สูงเท่าแถบงาน (.pl-pill) แบบอื่น = กรอบละช่องแบบเดิม
	const joined = T.screen && pills.length > 1;
	const pill_h = T.screen ? T.bar.h + 1 : 12;
	const pill_y = y + ROW / 2 - pill_h / 2;
	const pill_font = T.screen ? 6.5 : 7;
	const start_x = pill_x;
	const boxes = [];
	const labels = [];
	for (const { value, fill, ink, width } of pills) {
		if (!T.pill_plain) {
			boxes.push(
				`<rect x="${pill_x}" y="${pill_y}" width="${width}" height="${pill_h}" rx="${joined ? 0 : T.pill_rx || 0}" fill="${fill}"/>`
			);
		}
		labels.push(
			`<text x="${pill_x + width / 2}" y="${y + ROW / 2 + pill_font * 0.36}" font-size="${pill_font}" font-weight="600" text-anchor="middle" fill="${
				T.pill_plain ? C.text : ink
			}">${escape(value)}</text>`
		);
		pill_x += width;
	}
	if (joined && boxes.length) {
		const id = `p${++clip_seq}`;
		out.push(
			`<clipPath id="${id}"><rect x="${start_x}" y="${pill_y}" width="${pill_x - start_x}" height="${pill_h}" rx="${T.pill_rx || 0}"/></clipPath>`,
			`<g clip-path="url(#${id})">${boxes.join("")}</g>`
		);
	} else {
		out.push(...boxes);
	}
	out.push(...labels);
	return out;
}

// ท้ายแถบ: ชื่องาน แล้วตามด้วยกรอบ % เหมือนบนจอ (แบบเดิมของ desk ไม่จัดตำแหน่ง)
function end_texts(task, x0, y, m) {
	const { name, weight, pills } = end_items(task, m);
	return draw_end(x0, y, name, weight, pills);
}

// แบบเอกสารของแอป: ขวาพอ = ขวา, ไม่พอ = ซ้ายของแถบ, ไม่พอทั้งสองด้าน = ฝั่งที่กว้างกว่า ตัดชื่อด้วย …
// แล้วตัด % แผน กับ % จริง ตามลำดับ สถานะอยู่ท้ายสุด
const LABEL_GAP = 4;
const LABEL_EDGE = 2;
const NAME_GAP = 6;
const MIN_NAME = 24;
const DROP_ORDER = ["plan", "actual", "status"];

function placed_end_texts(task, bar_x, bar_end, y, m, left, right) {
	// ปลายแถบอยู่หน้าอื่น (แบบต่อเนื่อง) ป้ายไปอยู่หน้านั้น
	if (bar_end > right || bar_end <= left) return [];
	const { name, weight, pills } = end_items(task, m);
	const name_w = name ? text_width(name, name_font(weight)) : 0;
	const width_of = (text_w, list) => text_w + (text_w && list.length ? NAME_GAP : 0) + total_width(list);
	const right_room = right - bar_end - LABEL_GAP - LABEL_EDGE;
	const left_room = bar_x - left - LABEL_GAP - LABEL_EDGE;
	const full = width_of(name_w, pills);
	if (full <= right_room) return draw_end(bar_end + LABEL_GAP, y, name, weight, pills);
	if (full <= left_room) return draw_end(bar_x - LABEL_GAP - full, y, name, weight, pills);

	const on_right = right_room >= left_room;
	const room = Math.max(right_room, left_room);
	let kept = pills;
	for (const key of DROP_ORDER) {
		if (total_width(kept) > room) kept = kept.filter((pill) => pill.key !== key);
	}
	const name_room = room - total_width(kept) - (kept.length ? NAME_GAP : 0);
	const short_name = name && name_room >= MIN_NAME ? shorten(name, name_font(weight), name_room) : "";
	if (!short_name && !kept.length) return [];
	const used = width_of(short_name ? text_width(short_name, name_font(weight)) : 0, kept);
	return draw_end(on_right ? bar_end + LABEL_GAP : bar_x - LABEL_GAP - used, y, short_name, weight, kept);
}

// ตัดข้อความให้พอดีความกว้าง ตัดทีละตัวอักษรรวมสระ/วรรณยุกต์ ไม่ให้สระลอยแยกจากพยัญชนะ
function shorten(value, font, room) {
	if (text_width(value, font) <= room) return value;
	const letters = [...new Intl.Segmenter("th", { granularity: "grapheme" }).segment(value)].map((s) => s.segment);
	let low = 0;
	let high = letters.length;
	while (low < high) {
		const mid = Math.ceil((low + high) / 2);
		if (text_width(`${letters.slice(0, mid).join("")}…`, font) <= room) low = mid;
		else high = mid - 1;
	}
	return low ? `${letters.slice(0, low).join("").trimEnd()}…` : "";
}

// ที่ว่างท้าย Timeline พอดีป้ายสถานะ (ปิดสถานะ = ป้ายแรกที่เปิดอยู่) งานที่จบท้ายแผนจึงยังเห็นป้าย
function tail_width(model) {
	if (!T.bar) return 0;
	const widest = model.rows.reduce((max, task) => {
		const first = end_items(task, model).pills[0];
		return Math.max(max, first ? first.width : 0);
	}, 0);
	return widest ? widest + LABEL_GAP + LABEL_EDGE : 0;
}

// ---------- ชิ้นส่วน SVG ----------

function escape(value) {
	return String(value ?? "")
		.replace(/&/g, "&amp;")
		.replace(/</g, "&lt;")
		.replace(/>/g, "&gt;")
		.replace(/"/g, "&quot;");
}

function rect(x, y, w, h, fill) {
	return `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}"/>`;
}

function line(x1, y1, x2, y2, color, dash = "", width = 0.5) {
	const dasharray = dash ? ` stroke-dasharray="${dash}"` : "";
	return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${color}" stroke-width="${width}"${dasharray}/>`;
}

function text(x, y, value, { size = 9, anchor = "start", weight = 400, halo = false, fill = C.text } = {}) {
	const outline = halo ? ` paint-order="stroke" stroke="#fff" stroke-width="3"` : "";
	return `<text x="${x}" y="${y}" font-size="${size}" font-weight="${weight}" text-anchor="${anchor}" fill="${fill}"${outline}>${escape(
		value
	)}</text>`;
}

// ช่องตาราง: svg ซ้อนเพื่อตัดข้อความที่ยาวเกินช่อง
function cell(x, y, w, h, value, align, bold, header, indent = 0) {
	const right = align === "right";
	const tx = right ? w - 4 : 4 + indent;
	const ty = header ? h - 6 : h - 6;
	return (
		(C.cell_grid === false
			? line(x, y + h, x + w, y + h, C.line)
			: `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="none" stroke="${C.line}" stroke-width="0.5"/>`) +
		`<svg x="${x}" y="${y}" width="${w}" height="${h}">` +
		`<text x="${tx}" y="${ty}" font-size="${header ? 7 : 8}" font-weight="${
			bold ? 600 : 400
		}" text-anchor="${right ? "end" : "start"}" fill="${
			header ? C.muted : C.text
		}">${escape(value)}</text></svg>`
	);
}

// ---------- หน้า HTML ----------

// ช่องลงนาม (แบบทางการ)
function page_foot() {
	if (!T.foot_mm) return "";
	const box = (role) => `<div class="sign"><i></i><span>(........................................)</span><b>${__(role)}</b></div>`;
	return `<div class="foot">${box("ผู้จัดทำ")}${box("ผู้ตรวจสอบ")}${box("ผู้อนุมัติ")}</div>`;
}

function page_head(model, page, index, total) {
	if (T.head !== "classic") return themed_head(model, page, index, total);
	const legend = model.curves
		.map((c) => `<span><i style="background:${c.color}"></i>${escape(c.label)}</span>`)
		.join("");
	const detail =
		total > 1
			? ` · ${__("แถว {0}-{1}", [page.rows[0] + 1, page.rows[1]])} · ${escape(
					model.format_day(page.days[0])
			  )} - ${escape(model.format_day(page.days[1] - 1))}`
			: "";
	// ข้อมูลสัญญาจาก CM (กรอกเองในฟอร์ม) ช่องที่ว่างแสดง -
	const value = (text) => escape(text || "-");
	return `
		<div class="head">
			<div class="title">
				<h1>${__("แผนงานก่อสร้าง")}</h1>
				<div class="project">${escape(model.project_name)}</div>
				<div class="legend">${legend}</div>
			</div>
			<table class="info">
				<tr><th>${__("ผู้ว่าจ้าง")}</th><td>${value(model.employer)}</td>
					<th>${__("ระยะเวลาสัญญา")}</th><td>${value(model.contract_text)}</td></tr>
				<tr><th>${__("ผู้รับจ้าง")}</th><td>${value(model.contractor)}</td>
					<th>${__("ความคืบหน้า")}</th><td>${escape(model.status_text)}</td></tr>
				<tr><th>${__("ผู้ควบคุมงาน")}</th><td>${value(model.supervisor)}</td>
					<th>${__("หน้า")}</th><td>${index + 1}/${total}${detail}</td></tr>
			</table>
		</div>`;
}

function themed_head(model, page, index, total) {
	const value = (text) => escape(text || "-");
	const k = model.kpi || {};
	const pct = (number) => (number === null || number === undefined ? "-" : `${format_number(number, null, 3)}%`);
	const diff_text = (number) => `${number > 0 ? "+" : ""}${format_number(number, null, 3)}%`;
	// ตัวเทียบหลัก = Baseline (แผนตามสัญญา) ยังไม่มี Baseline ใช้แผนปัจจุบัน
	const has_baseline = k.baseline !== null && k.baseline !== undefined;
	const base = has_baseline ? k.baseline : k.plan;
	const base_label = has_baseline ? "แผนสัญญา" : __("แผน");
	const diff = (k.actual || 0) - (base || 0);
	const detail =
		total > 1
			? ` · ${__("แถว {0}-{1}", [page.rows[0] + 1, page.rows[1]])} · ${escape(
					model.format_day(page.days[0])
			  )} - ${escape(model.format_day(page.days[1] - 1))}`
			: "";
	const page_no = `${__("หน้า")} ${index + 1}/${total}${detail}`;
	if (T.head === "formal") {
		return `<div class="head head-formal"><table>
			<tr><td class="ttl" rowspan="3"><h1>${__("แผนการดำเนินงานก่อสร้าง")}</h1><div>${escape(model.project_name)}</div></td>
				<th>${__("ผู้ว่าจ้าง")}</th><td>${value(model.employer)}</td><th>${__("ระยะเวลาสัญญา")}</th><td>${value(model.contract_text)}</td></tr>
			<tr><th>${__("ผู้รับจ้าง")}</th><td>${value(model.contractor)}</td><th>${__("ความคืบหน้า")}</th><td>${escape(model.status_text)}</td></tr>
			<tr><th>${__("ผู้ควบคุมงาน")}</th><td>${value(model.supervisor)}</td><th>${__("หน้า")}</th><td>${index + 1}/${total}${detail}</td></tr>
		</table></div>`;
	}
	if (T.head === "sidebar") {
		const fact = (label, text) => `<div class="fact"><span>${label}</span><b>${text}</b></div>`;
		const legend = model.curves
			.map((c) => `<span><i style="background:${T.curve_colors?.[c.key] || c.color}"></i>${escape(c.label)}</span>`)
			.join("");
		return `<aside class="head head-side">
			<h1>${__("แผนงานก่อสร้าง")}</h1>
			<div class="project">${escape(model.project_name)}</div>
			<div class="big"><span>${__("ความคืบหน้าจริง")}</span><b>${pct(k.actual)}</b>
				<div class="track"><i style="width:${Math.min(k.actual || 0, 100)}%"></i><u style="left:${Math.min(base || 0, 100)}%"></u></div></div>
			${fact(base_label, pct(base))}
			${fact(__("ส่วนต่าง"), diff_text(diff))}
			${fact(__("ณ วันที่"), escape(k.cutoff || "-"))}
			<hr>
			${fact(__("ผู้ว่าจ้าง"), value(model.employer))}
			${fact(__("ผู้รับจ้าง"), value(model.contractor))}
			${fact(__("ผู้ควบคุมงาน"), value(model.supervisor))}
			${fact(__("ระยะเวลาสัญญา"), value(model.contract_text))}
			<div class="side-foot"><div class="legend">${legend}</div><div>${page_no}</div></div>
		</aside>`;
	}
	const chip = (label, number) => `<span><b>${number}</b>${label}</span>`;
	const legend = model.curves
		.map((c) => `<span><i style="background:${T.curve_colors?.[c.key] || c.color}"></i>${escape(c.label)}</span>`)
		.join("");
	return `<div class="head head-app">
		<div class="band"><div><h1>${__("แผนงานก่อสร้าง")}</h1><div class="project">${escape(model.project_name)}</div></div>
			<div class="chips">${chip(base_label, pct(base))}${chip(__("จริง"), pct(k.actual))}${chip(__("ส่วนต่าง"), diff_text(diff))}</div></div>
		<div class="meta"><span>${__("ผู้ว่าจ้าง")} <b>${value(model.employer)}</b></span><span>${__("ผู้รับจ้าง")} <b>${value(model.contractor)}</b></span><span>${__("ผู้ควบคุมงาน")} <b>${value(model.supervisor)}</b></span><span>${__("สัญญา")} <b>${value(model.contract_text)}</b></span><span class="legend">${legend}</span><span class="pg">${page_no}</span></div>
	</div>`;
}

function page_html(model, pages, paper_w, paper_h, margin) {
	const faces = PRINT_FACES.map(
		([file, range]) => `@font-face {
	font-family: "${PRINT_FAMILY}";
	font-weight: 100 900;
	src: url("${window.location.origin}${FONT_DIR}${file}") format("woff2");
	unicode-range: ${range};
}`
	).join("\n");
	const body = pages
		.map((page) => `<section class="page${T.side_mm ? " page-side" : ""}">${page.head}${page.svg}${page.foot || ""}</section>`)
		.join("");
	return `<!doctype html>
<html><head><meta charset="utf-8"><title>${escape(model.title)}</title>
<style>
${faces}
@page { size: ${paper_w}mm ${paper_h}mm; margin: ${margin}mm; }
html, body { margin: 0; padding: 0; }
/* geometricPrecision: Chrome PDF (ปุ่มดู PDF/ดาวน์โหลด) ใช้ font hinting ปัดความกว้างตัวอักษร
   ตัวไทยใน PDF ห่างไม่เท่ากัน สระ/วรรณยุกต์เลื่อน ("งานเจาะสํารวจ") ปิด hinting แล้วตรงกับที่เห็นบนจอ */
body {
	font-family: ${PRINT_FONT};
	text-rendering: geometricPrecision;
	color: ${C.text};
	-webkit-print-color-adjust: exact;
	print-color-adjust: exact;
}
svg text { font-family: ${PRINT_FONT}; }
.page {
	width: ${paper_w - 2 * margin}mm;
	height: ${paper_h - 2 * margin}mm;
	display: flex;
	flex-direction: column;
	overflow: hidden;
	break-after: page;
}
.page:last-child { break-after: auto; }
/* Preview ของแอป: แสดงแผ่นกระดาษเต็มขนาด ไม่มีผลตอนพิมพ์ ช่องว่าง 16px ตรงกับ GUTTER ใน PlanPrint.vue */
@media screen {
	html { background: #dfe3ea; overflow: hidden; }
	body { box-sizing: border-box; width: calc(${paper_w}mm + 32px); padding: 16px; }
	.page { box-sizing: content-box; padding: ${margin}mm; margin-bottom: 16px; background: #fff; box-shadow: 0 1px 6px rgba(0, 0, 0, 0.25); }
	.page:last-child { margin-bottom: 0; }
}
.head {
	flex: 0 0 ${T.side_mm || T.head_mm}mm;
	box-sizing: border-box;
	display: flex;
	justify-content: space-between;
	align-items: flex-end;
	gap: 8mm;
	padding-bottom: 1.5mm;
	font-size: 9px;
}
.head h1 { margin: 0; font-size: 18px; font-weight: 700; }
.head .project { font-size: 11px; font-weight: 600; }
.head .legend { margin-top: 2px; }
.info { border-collapse: collapse; font-size: 8.5px; }
.info th { padding: 1px 6px 1px 12px; text-align: left; font-weight: 600; color: #6b6b6b; white-space: nowrap; }
.info td { padding: 1px 0; max-width: 70mm; }
.legend span { margin-right: 10px; white-space: nowrap; }
.legend i { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 4px; }
.page > svg { flex: 1 1 auto; min-height: 0; width: 100%; height: 100%; }
.head-app, .head-exec { display: block; padding: 0 0 1.5mm; }
.head-app .band { display: flex; justify-content: space-between; align-items: center; padding: 2mm 4mm; border-radius: 2mm; background: linear-gradient(90deg, ${T.band || "#1e3a8a, #0369a1"}); color: #fff; }
.head-app h1 { font-size: 16px; }
.head-app .project { font-size: 10px; font-weight: 500; opacity: 0.9; }
.head-app .chips { display: flex; gap: 7mm; }
.head-app .chips span { display: flex; flex-direction: column; align-items: flex-end; font-size: 8px; opacity: 0.95; }
.head-app .chips b { font-size: 14px; font-weight: 700; line-height: 1.15; }
.head-app .meta { display: flex; flex-wrap: wrap; gap: 1mm 5mm; margin-top: 1.5mm; font-size: 8px; color: #64748b; }
.head-app .meta b { color: #1e293b; font-weight: 600; }
.head-app .legend { display: inline-flex; gap: 3mm; margin-top: 0; }
.head-app .legend span { margin: 0; }
.head-app .pg { margin-left: auto; }
.head-formal { display: block; padding: 0 0 1.5mm; }
.head-formal table { width: 100%; height: 100%; border-collapse: collapse; font-size: 9px; }
.head-formal th, .head-formal td { padding: 1px 5px; border: 0.6px solid #111; text-align: left; }
.head-formal th { width: 18mm; background: #e8e8e8; font-weight: 600; white-space: nowrap; }
.head-formal .ttl { width: 34%; text-align: center; font-size: 11px; font-weight: 600; }
.head-formal h1 { font-size: 16px; margin: 0; }
.page-side { flex-direction: row; }
.page-side > svg { flex: 1 1 0; min-width: 0; width: auto; }
.head-side { display: flex; flex-direction: column; align-items: stretch; justify-content: flex-start; gap: 0; margin-right: ${SIDE_GAP_MM}mm; padding: 5mm 4mm; border-radius: 3mm; background: linear-gradient(180deg, ${T.band || "#1e3a8a, #0369a1"}); color: #fff; font-size: 8.5px; }
.head-side h1 { font-size: 15px; }
.head-side .project { margin-top: 1mm; font-size: 9.5px; line-height: 1.35; opacity: 0.92; }
.head-side .big { margin: 5mm 0 3mm; }
.head-side .big span { font-size: 8.5px; opacity: 0.85; }
.head-side .big b { display: block; font-size: 25px; font-weight: 700; line-height: 1.15; }
.head-side .track { position: relative; height: 4px; margin-top: 1mm; border-radius: 2px; background: rgba(255, 255, 255, 0.28); }
.head-side .track i { position: absolute; top: 0; bottom: 0; left: 0; border-radius: 2px; background: #5eead4; }
.head-side .track u { position: absolute; top: -2px; bottom: -2px; width: 1.5px; background: #fff; }
.head-side .fact { margin-top: 2mm; }
.head-side .fact span { display: block; font-size: 7.5px; opacity: 0.8; }
.head-side .fact b { font-size: 10px; font-weight: 600; }
.head-side hr { width: 100%; margin: 4mm 0 2mm; border: 0; border-top: 0.6px solid rgba(255, 255, 255, 0.35); }
.head-side .side-foot { margin-top: auto; font-size: 7.5px; opacity: 0.9; }
.head-side .legend { display: flex; flex-wrap: wrap; gap: 1mm 3mm; margin: 0 0 1.5mm; }
.head-side .legend span { margin: 0; }
.head-side .legend i { outline: 0.6px solid rgba(255, 255, 255, 0.7); }
.foot { flex: 0 0 ${T.foot_mm}mm; display: flex; justify-content: space-around; align-items: flex-end; box-sizing: border-box; padding-top: 2mm; font-size: 9px; }
.sign { display: flex; flex-direction: column; align-items: center; gap: 0.6mm; }
.sign i { display: block; width: 45mm; border-bottom: 0.6px dotted #111; }
.sign b { font-weight: 600; }
</style></head><body>${body}</body></html>`;
}

function print_html(html) {
	const iframe = document.createElement("iframe");
	iframe.style.cssText = "position:fixed;right:0;bottom:0;width:0;height:0;border:0;";
	document.body.appendChild(iframe);
	const win = iframe.contentWindow;
	win.document.open();
	win.document.write(html);
	win.document.close();

	const cleanup = () => setTimeout(() => iframe.remove(), 1000);
	win.addEventListener("afterprint", cleanup, { once: true });
	// รอฟอนต์ไทยโหลดก่อนสั่งพิมพ์ ไม่งั้นหน้าแรกอาจใช้ฟอนต์สำรอง
	Promise.all([
		win.document.fonts.load(`10px "${PRINT_FAMILY}"`, "ก"),
		win.document.fonts.load(`10px "${PRINT_FAMILY}"`, "0"),
	]).finally(() => {
		win.focus();
		win.print();
	});
}
