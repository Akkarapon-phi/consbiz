// รอบลงเวลาคนงานทั้งหมด (KindList หน้า labour-periods, API consbiz/labour.get_list)
// ไม่เลือกโครงการ = ทุกโครงการ (ผู้อนุมัติดูรอบค้าง) กดแถว = เลือกโครงการของแถวแล้วเปิดตารางของรอบนั้น
import { money, thai_date } from "../../../shared/api.js";

// 16–30 พ.ย. (เดือนเดียวกัน) / 16 พ.ย.–15 ธ.ค. ไม่ตัดบรรทัด (word joiner รอบขีด + nbsp)
const NB = "\u00a0";
const JOIN = "\u2060–\u2060";
function period_text(r) {
	const [d1, m1] = thai_date(r.from_date).split(" ");
	const [d2, m2] = thai_date(r.to_date).split(" ");
	return m1 === m2 ? `${d1}${JOIN}${d2}${NB}${m2}` : `${d1}${NB}${m1}${JOIN}${d2}${NB}${m2}`;
}

export const LABOUR_KINDS = {
	"labour-periods": {
		api: "consbiz.labour",
		boot: "labour",
		label: "รอบลงเวลา",
		icon: "calendar",
		// คอลัมน์กว้าง = โครงการ (มีรหัสใต้ชื่อ) คอลัมน์แคบ = ช่วงวันของรอบ (ปีอยู่ในคอลัมน์สิ้นรอบ)
		title: (r) => r.project_name,
		title_label: "โครงการ",
		party: period_text,
		party_label: "รอบ",
		date: "to_date",
		date_label: "สิ้นรอบ",
		amount: "total_gross",
		amount_label: "ค่าแรงรวม",
		// 2026-12-19: สถานะใต้เลขที่ (table_pair) + จำนวนคนงาน / ประกันสังคม, ความคิดเห็น/ถูกใจข้างแก้ไขล่าสุด
		table_pair: {
			project: true,
			fields: [{ key: "worker_count", label: "คนงาน", format: (r) => (r.worker_count ? `${r.worker_count} คน` : "") }],
			after_date: [{ key: "total_sso", label: "ประกันสังคม", format: (r) => (r.total_sso ? money(r.total_sso) : "") }],
		},
		// กดแถว: เปลี่ยนโครงการที่เลือกเป็นของแถว (KindList เรียก choose_project) ก่อนเปิดตาราง
		project_of: (r) => ({ name: r.project, project_name: r.project_name, company: r.company, custom_abbr: r.custom_abbr }),
		search: ["name", "project", "project_name"],
		filters: [
			{ value: "all", label: "ทั้งหมด", test: (r) => r.docstatus < 2 },
			{ value: "draft", label: "ยังไม่อนุมัติ", test: (r) => r.docstatus === 0 },
			{ value: "approved", label: "อนุมัติแล้ว", test: (r) => r.docstatus === 1 },
			{ value: "cancelled", label: "ยกเลิก", test: (r) => r.docstatus === 2 },
		],
		open: (r) => ["labour", { day: r.from_date }],
		create: () => ["labour"],
	},
};
