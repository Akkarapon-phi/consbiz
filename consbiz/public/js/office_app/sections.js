// หมวดงานของแอปออฟฟิศ (/conserp/purchase, /conserp/sales: /conserp/<หมวด>/<หน้า>/<params...>) ตั้งค่าแอปที่ office_app.bundle.js (configure)
// งานออฟฟิศบนจอใหญ่: จัดซื้อ (ขอซื้อ → สั่งซื้อ → แจ้งหนี้) / ขาย (เสนอราคา → สั่งขาย → แจ้งหนี้)
// บัญชี: รับ/จ่ายชำระ ภาษี หัก ณ ที่จ่าย + เงินประกันผลงาน (หมวดขาย/จัดซื้อมีเมนูเงินประกันของฝั่งตัวเองด้วย) เพิ่มหมวดใหม่: SECTIONS + ROUTES + views.js + สิทธิ์ใน site_app.office_sections
// ชื่อหน้า (view) ห้ามซ้ำข้ามหมวด เพราะ go("<view>") หาหมวดจากชื่อหน้า

import { boot, scope_args } from "../shared/api.js";
import { ACCOUNTING_INVOICES } from "../shared/docs/kinds.js";
import { DOC_PAGES as RETENTION_PAGES } from "./views/retention/kinds.js";
import { DOC_PAGES as ACCOUNTING_PAGES } from "./views/accounting/kinds.js";
import { MODULE_META } from "../shared/modules.js";

// when = สิทธิ์ของเมนู (ไม่มีสิทธิ์ = ไม่เห็นเมนูและเปิดจาก URL ตรงไม่ได้)
export const ACCOUNTING_PLACEHOLDERS = {
	"acc-reports": { label: "รายงาน", icon: "list", when: (b) => b.accounting?.reports?.length },
};
const placeholder = (view) => ({ view, ...ACCOUNTING_PLACEHOLDERS[view] });
const can_open_invoice = (b, { kind }) => b.docs?.[ACCOUNTING_INVOICES[kind]]?.read;

export const SECTIONS = {
	// docs = ชุดเอกสาร (DOC_KINDS[].section) ของหมวด เมื่อชื่อหมวดใน URL ต่างจากชุดเอกสาร
	purchase: {
		key: "purchase",
		...MODULE_META.office.purchase,
		// ตั้งค่าของหมวด (เมนู ⋯ ในหัวรายการ ข้างปุ่มสร้าง) = แบบฟอร์มพิมพ์ (settings_pages.js)
		settings: "purchase-print",
		docs: "buy",
		home: "buy",
		tabs: [
			{ view: "buy", label: "หน้าหลัก", icon: "home" },
			{
				view: "mr",
				label: "ขอซื้อ",
				icon: "clipboard",
				// ตัวเลขแดง = รออนุมัติที่ผู้ใช้กดได้ (site_docs.to_approve) ไม่มี = ตัวเลขรอสั่งซื้อ
				badge: (s) => s?.to_approve?.mr || s?.mr_todo?.count,
				alert: (s) => s?.to_approve?.mr,
				when: (b) => b.docs?.mr?.read,
			},
			{
				view: "po",
				label: "สั่งซื้อ",
				icon: "cart",
				badge: (s) => s?.to_approve?.po,
				alert: (s) => s?.to_approve?.po,
				when: (b) => b.docs?.po?.read,
			},
			{
				view: "pi",
				label: "แจ้งหนี้",
				when: (b) => b.docs?.pi?.read,
				icon: "file",
				alert: (s) => s?.to_approve?.pi || s?.pi_overdue?.count,
				badge: (s) => (s?.to_approve?.pi || 0) + (s?.pi_overdue?.count || 0),
			},
			// เงินประกันที่หัก ผรม. (retention_app, สิทธิ์ของ Retention Payable / Release)
			{
				view: "buy-retention",
				label: "เงินประกัน",
				icon: "shield",
				when: (b) => b.retention?.sides?.out,
				badge: (s) => s?.retention_out?.count,
				alert: (s) => s?.retention_out?.late,
			},
		],
		badge: (s) => s?.mr_todo?.count,
	},
	sales: {
		key: "sales",
		...MODULE_META.office.sales,
		docs: "sell",
		home: "sell",
		tabs: [
			{ view: "sell", label: "หน้าหลัก", icon: "home" },
			{
				view: "qtn",
				label: "เสนอราคา",
				icon: "file",
				badge: (s) => s?.qtn_open?.count,
				when: (b) => b.docs?.qtn?.read,
			},
			{
				view: "so",
				label: "สั่งขาย",
				icon: "clipboard-check",
				when: (b) => b.docs?.so?.read,
			},
			{
				view: "si",
				label: "แจ้งหนี้",
				when: (b) => b.docs?.si?.read,
				icon: "receive",
				alert: (s) => s?.si_overdue?.count,
				badge: (s) => s?.si_overdue?.count,
			},
			// เงินประกันที่ผู้ว่าจ้างหัก (retention_app, สิทธิ์ของ Retention Receivable / Invoice)
			{
				view: "sell-retention",
				label: "เงินประกัน",
				icon: "shield",
				when: (b) => b.retention?.sides?.in,
				badge: (s) => s?.retention_in?.count,
				alert: (s) => s?.retention_in?.late,
			},
		],
		badge: (s) => s?.si_overdue?.count,
	},
	boq: {
		key: "boq",
		...MODULE_META.office.boq,
		home: "boq",
		tabs: [{ view: "boq", label: "BOQ", icon: "calculator" }],
	},
	hr: {
		key: "hr",
		...MODULE_META.office.hr,
		home: "hr-attendance",
		// กลุ่มเมนู (ตกลง 2026-11-18): แถบบน/แถบล่าง = 4 กลุ่ม เมนูในกลุ่ม = dropdown (แถบบน) / bottom sheet (มือถือ)
		// settings = หัวข้อแรกของตั้งค่าของหมวด (เมนู ⋯ ในหัวรายการ, shared/settings_pages.js, hr_setup.MODULES)
		groups: {
			time: { label: "เวลาทำงาน", icon: "clock", settings: "hr-time" },
			pay: { label: "เงินเดือน", icon: "wallet", settings: "hr-pay" },
			expense: { label: "ค่าใช้จ่าย", icon: "receive", settings: "hr-expense" },
			people: { label: "พนักงาน", icon: "users", settings: "hr-people" },
		},
		tabs: [
			{
				view: "hr-attendance",
				group: "time",
				label: "เวลาทำงาน",
				icon: "calendar",
				badge: (s) => s?.flag,
				alert: (s) => s?.flag,
			},
			{ view: "hr-shifts", group: "time", label: "กะ", icon: "sun", badge: (s) => s?.shift_requests },
			{
				view: "hr-salary-advances",
				group: "pay",
				label: "เบิกล่วงหน้า",
				icon: "swap",
			},
			{
				view: "hr-payroll",
				group: "pay",
				label: "ใบจ่ายเงินเดือน",
				icon: "receive",
				when: (b) => b.can?.payroll,
			},
			{
				view: "hr-adjustments",
				group: "pay",
				label: "เพิ่ม/หัก",
				icon: "list",
				when: (b) => b.can?.payroll,
			},
			{
				view: "hr-salaries",
				group: "pay",
				label: "ค่าจ้าง",
				icon: "users",
				when: (b) => b.can?.payroll,
			},
			{
				view: "hr-wht",
				group: "pay",
				label: "50 ทวิ",
				icon: "file",
				when: (b) => b.hr_docs?.["hr-wht"],
			},
			{ view: "hr-expense-advances", group: "expense", label: "ทดรองจ่าย", icon: "calculator" },
			{ view: "hr-claims", group: "expense", label: "สำรองจ่าย", icon: "receive" },
			{ view: "hr-employees", group: "people", label: "พนักงาน", icon: "users" },
			// สัญญาจ้าง / ใบเตือน / 50 ทวิ (views/hr/kinds.js + HrDocPage.vue, API consbiz/hr_docs.py)
			{
				view: "hr-contracts",
				group: "people",
				label: "สัญญาจ้าง",
				icon: "file",
				when: (b) => b.hr_docs?.["hr-contracts"],
				badge: (s) => s?.probation_due?.count,
			},
			{
				view: "hr-warnings",
				group: "people",
				label: "ใบเตือน",
				icon: "alert",
				when: (b) => b.hr_docs?.["hr-warnings"],
			},
			// URL เดิมของตั้งค่า HR: เปิดตั้งค่าของหมวดที่หัวข้อของกลุ่ม (HrSetup.vue)
			{ view: "hr-setup", sub: true, label: "ตั้งค่า HR", icon: "sliders" },
			// URL เดิม: เบิกเงินรวมทุกชนิด
			{ view: "hr-advances", sub: true, label: "เบิกเงิน", icon: "swap" },
		],
		badge: (s) => s?.flag,
	},

	// สารบรรณ: 1 ชนิดเอกสาร = 1 เมนู (views/saraban/kinds.js, API consbiz/saraban.py)
	saraban: {
		key: "saraban",
		...MODULE_META.office.saraban,
		// หน้าแรกของหมวด = เมนูแรกที่ผู้ใช้เปิดได้ (สิทธิ์แยกตามชนิดเอกสาร)
		get home() {
			return (this.tabs.find((t) => t.when(boot)) || this.tabs[0]).view;
		},
		tabs: [
			{
				view: "letters-in",
				label: "หนังสือเข้า",
				icon: "inbox",
				when: (b) => b.saraban?.["letters-in"],
				badge: (s) => (s?.to_approve?.count || 0) + (s?.["letters-in_todo"]?.count || 0),
				alert: (s) => (s?.to_approve?.count || 0) + (s?.["letters-in_overdue"]?.count || 0),
			},
			{
				view: "letters-out",
				label: "หนังสือออก",
				icon: "send",
				when: (b) => b.saraban?.["letters-out"],
				badge: (s) => s?.["letters-out_todo"]?.count,
				alert: (s) => s?.["letters-out_overdue"]?.count,
			},
			{
				view: "transmittals",
				label: "ใบนำส่งเอกสาร",
				icon: "layers",
				when: (b) => b.saraban?.transmittals,
				badge: (s) => s?.to_send?.count,
			},
			{
				view: "envelopes",
				label: "ใบปะหน้าซอง",
				icon: "mail",
				when: (b) => b.saraban?.envelopes,
			},
		],
		badge: (s) =>
			(s?.to_approve?.count || 0) + (s?.["letters-in_todo"]?.count || 0) + (s?.["letters-out_todo"]?.count || 0),
	},
	// ผู้รับเหมาช่วง: สัญญา + ใบเบิกงวด + ใบงานเพิ่ม (views/subcontract, API consbiz/subcontract_app.py)
	subcontract: {
		key: "subcontract",
		...MODULE_META.office.subcontract,
		settings: "subcontract-contract-templates",
		get home() {
			return (this.tabs.find((t) => t.when(boot)) || this.tabs[0]).view;
		},
		tabs: [
			{
				view: "agreements",
				label: "สัญญา",
				icon: "file",
				when: (b) => b.subcontract?.agreements,
			},
			{
				view: "claims",
				label: "ใบเบิกงวด",
				icon: "receive",
				when: (b) => b.subcontract?.claims,
				// แดง = รอผู้ใช้อนุมัติ + ที่ผู้รับเหมาส่งมารอตรวจ
				badge: (s) => (s?.to_approve?.claims || 0) + (s?.claims_review?.count || 0) + (s?.to_invoice?.count || 0),
				alert: (s) => (s?.to_approve?.claims || 0) + (s?.claims_review?.count || 0),
			},
			{
				view: "variations",
				label: "ใบงานเพิ่ม",
				icon: "plus",
				when: (b) => b.subcontract?.variations,
				badge: (s) => s?.to_approve?.variations,
				alert: (s) => s?.to_approve?.variations,
			},
		],
		badge: (s) => (s?.to_approve?.claims || 0) + (s?.to_approve?.variations || 0) + (s?.claims_review?.count || 0),
	},
	// บัญชี: รับ/จ่ายชำระ, หัก ณ ที่จ่าย, ภาษีขาย/ซื้อ, รายงานภาษี (views/accounting, API consbiz/accounting_app.py)
	// + เงินประกันผลงาน 2 ฝั่ง (views/retention, API consbiz/retention_app.py)
	accounting: {
		key: "accounting",
		...MODULE_META.office.accounting,
		home: "acc-dashboard",
		always_group_menu: true,
		groups: {
			receivables: { label: "ลูกหนี้", icon: "receive" },
			payables: { label: "เจ้าหนี้", icon: "send" },
			tax: { label: "ภาษี", icon: "file" },
			finance: { label: "การเงิน", icon: "wallet" },
		},
		tabs: [
			{ view: "acc-dashboard", label: "ภาพรวม", icon: "home" },
			{
				view: "acc-receipts",
				group: "receivables",
				label: "รับชำระเงิน",
				icon: "receive",
				when: (b) => b.accounting?.["acc-receipts"],
				badge: (s) => s?.receipts_draft?.count,
			},
			{
				view: "acc-si",
				group: "receivables",
				label: "ใบแจ้งหนี้",
				icon: "file",
				when: (b) => can_open_invoice(b, { kind: "acc-si" }),
				summary: "sales",
				badge: (s) => s?.si_overdue?.count,
				alert: (s) => s?.si_overdue?.count,
			},
			{
				view: "acc-retention-in",
				group: "receivables",
				label: "เงินประกันผลงานค้างรับ",
				icon: "shield",
				when: (b) => b.retention?.sides?.in,
				badge: (s) => s?.retention_in?.count,
				alert: (s) => s?.retention_in?.late,
			},
			{
				view: "acc-payments",
				group: "payables",
				label: "จ่ายชำระเงิน",
				icon: "send",
				when: (b) => b.accounting?.["acc-payments"],
				badge: (s) => s?.payments_draft?.count,
			},
			{
				view: "acc-pi",
				group: "payables",
				label: "ใบแจ้งหนี้ผู้ขาย",
				icon: "file",
				when: (b) => can_open_invoice(b, { kind: "acc-pi" }),
				summary: "purchase",
				badge: (s) => (s?.to_approve?.pi || 0) + (s?.pi_overdue?.count || 0),
				alert: (s) => s?.to_approve?.pi || s?.pi_overdue?.count,
			},
			{
				view: "acc-retention-out",
				group: "payables",
				label: "เงินประกันผลงานค้างจ่าย",
				icon: "shield",
				when: (b) => b.retention?.sides?.out,
				badge: (s) => s?.retention_out?.count,
				alert: (s) => s?.retention_out?.late,
			},
			{
				view: "acc-purchase-tax",
				group: "tax",
				label: "ภาษีซื้อ",
				icon: "cart",
				when: (b) => b.accounting?.["acc-purchase-tax"],
			},
			{
				view: "acc-sales-tax",
				group: "tax",
				label: "ภาษีขาย",
				icon: "trending",
				when: (b) => b.accounting?.["acc-sales-tax"],
			},
			{
				view: "acc-wht",
				group: "tax",
				label: "ภาษีหัก ณ ที่จ่าย",
				icon: "file",
				when: (b) => b.accounting?.["acc-wht"],
				badge: (s) => s?.wht_to_issue?.count,
				alert: (s) => s?.wht_to_issue?.count,
			},
			{ view: "acc-wht-received", label: "ภาษีถูกหัก ณ ที่จ่าย", icon: "file", group: "tax", when: (b) => b.accounting?.["acc-wht-received"] },
			{ view: "acc-bank-accounts", label: "บัญชีธนาคาร", icon: "building", group: "finance", when: (b) => b.accounting?.["acc-bank-accounts"]?.read },
			{
				view: "acc-cheques-in", label: "เช็ครับ", icon: "receive", group: "finance",
				when: (b) => b.accounting?.["acc-cheques-in"]?.read,
				badge: (s) => s?.["acc-cheques-in"]?.count,
			},
			{
				view: "acc-cheques-out", label: "เช็คจ่าย", icon: "send", group: "finance",
				when: (b) => b.accounting?.["acc-cheques-out"]?.read,
				badge: (s) => s?.["acc-cheques-out"]?.count,
			},
			{
				view: "acc-expense-advances",
				group: "finance",
				label: "เงินทดรองจ่าย",
				icon: "calculator",
				when: (b) => b.accounting?.expense_advances,
			},
			{ view: "acc-general-ledger", label: "บัญชีแยกประเภท", icon: "layers", when: (b) => b.accounting?.["acc-general-ledger"] },
			placeholder("acc-reports"),
		],
		badge: (s) =>
			(s?.wht_to_issue?.count || 0) +
			(s?.retention_in?.count || 0) +
			(s?.retention_out?.count || 0),
	},
	// คนงาน (กลุ่มธุรการโครงการ, เดิมหมวด admin ของ bundle หน้างาน URL /conserp/admin): ลงเวลาคนงานรายวัน (Labour Timesheet รายรอบ)
	// + เบิกล่วงหน้า + ทะเบียนคนงาน อยู่ bundle เดียวกับสารบรรณ/ผู้รับเหมา สลับในกลุ่มไม่โหลดหน้าใหม่
	// ทุกหน้าต้องมีโครงการ (needs_project ใน views.js) ออฟฟิศโครงการเป็นแค่ตัวกรอง
	labour: {
		key: "labour",
		...MODULE_META.office.labour,
		// ตั้งค่าของหมวด (เมนู ⋯ ในหัวรายการ) = บัญชีค่าแรง (settings_pages.js)
		settings: "labour",
		get home() {
			return (this.tabs.find((t) => t.when(boot)) || this.tabs[0]).view;
		},
		tabs: [
			{ view: "labour", label: "ลงเวลาคนงาน", icon: "clock", when: (b) => b.can.view_labour },
			{ view: "labour-periods", label: "รอบทั้งหมด", icon: "calendar", when: (b) => b.can.view_labour },
			{ view: "advances", label: "เบิกล่วงหน้า", icon: "calculator", when: (b) => b.can.view_advances },
			{ view: "workers", label: "ทะเบียนคนงาน", icon: "users", when: (b) => b.can.view_workers },
		],
	},
	// ข้อมูลหลัก: 1 ชนิด = 1 เมนู (views/master/kinds.js + MasterPage.vue, API consbiz/master_data.py)
	master: {
		key: "master",
		...MODULE_META.office.master,
		get home() {
			return (this.tabs.find((t) => t.when(boot)) || this.tabs[0]).view;
		},
		tabs: [
			{
				view: "md-employees",
				label: "พนักงาน",
				icon: "users",
				when: (b) => b.master?.["md-employees"],
			},
			{
				view: "md-items",
				label: "สินค้า/วัสดุ",
				icon: "package",
				when: (b) => b.master?.["md-items"],
			},
			{
				view: "md-customers",
				label: "ลูกค้า",
				icon: "building",
				when: (b) => b.master?.["md-customers"],
			},
			{
				view: "md-suppliers",
				label: "ผู้ขาย",
				icon: "truck",
				when: (b) => b.master?.["md-suppliers"],
			},
			{
				view: "md-projects",
				label: "โครงการ",
				icon: "briefcase",
				when: (b) => b.master?.["md-projects"],
			},
			{
				view: "md-labour-roles",
				label: "ตำแหน่งบุคลากร",
				icon: "users",
				when: (b) => b.master?.["md-labour-roles"],
			},
			{
				view: "md-equipment-types",
				label: "เครื่องจักร",
				icon: "truck",
				when: (b) => b.master?.["md-equipment-types"],
			},
		],
	},
};

// view → หมวด + ชื่อ params ตามลำดับใน URL
export const ROUTES = {
	// จัดซื้อ / ขาย: รายการ (filter) และรายละเอียด (kind = mr/po/pi/qtn/so/si)
	buy: { section: "purchase", params: [] },
	mr: { section: "purchase", params: ["filter"] },
	po: { section: "purchase", params: ["filter"] },
	pi: { section: "purchase", params: ["filter"] },
	"buy-doc": { section: "purchase", params: ["kind", "name"], query_params: ["tab"] },
	// สร้าง/แก้ไขร่าง: name = new (ใหม่) หรือเลขที่ร่าง, source = เอกสารต้นทาง (สร้างเอกสารถัดไป)
	"buy-form": { section: "purchase", params: ["kind", "name", "source"] },
	sell: { section: "sales", params: [] },
	qtn: { section: "sales", params: ["filter"] },
	so: { section: "sales", params: ["filter"] },
	si: { section: "sales", params: ["filter"] },
	"sell-doc": { section: "sales", params: ["kind", "name"] },
	"sell-form": { section: "sales", params: ["kind", "name", "source"] },
	boq: { section: "boq", params: ["filter"] },
	"boq-form": { section: "boq", params: ["name"] },
	// month = YYYY-MM (ว่าง = เดือนนี้)
	"hr-attendance": { section: "hr", params: ["month"] },
	"hr-payroll": { section: "hr", params: ["month"] },
	"hr-setup": { section: "hr", params: ["module"] },
	"hr-shifts": { section: "hr", params: ["tab"] },
	"hr-employees": { section: "hr", params: ["filter"] },
	"hr-employee": { section: "hr", params: ["name"] },
	"hr-warnings": { section: "hr", params: ["tab"] },
	"hr-salary-advances": { section: "hr", params: ["filter"] },
	"hr-expense-advances": { section: "hr", params: ["filter"] },
	"hr-claims": { section: "hr", params: ["filter"] },
	"hr-adjustments": { section: "hr", params: ["month"] },
	"hr-salaries": { section: "hr", params: ["filter"] },
	"hr-advances": { section: "hr", params: ["filter"] },
	// สัญญาจ้าง / 50 ทวิ: รายการ (tab) / หน้าเอกสาร kind = ชื่อหน้ารายการ (ไฮไลต์เมนูผ่าน kind_pages)
	"hr-contracts": { section: "hr", params: ["tab"] },
	"hr-wht": { section: "hr", params: ["tab"] },
	"hr-doc": { section: "hr", params: ["kind", "name"] },
	// สารบรรณ: รายการ (tab = แท็บสถานะ) / ดู / ฟอร์ม (kind = letter_in/letter_out/transmittal/envelope)
	// source ของฟอร์ม = ใบนำส่งต้นทางของใบปะหน้าใหม่
	"letters-in": { section: "saraban", params: ["tab"] },
	"letters-out": { section: "saraban", params: ["tab"] },
	transmittals: { section: "saraban", params: ["tab"] },
	envelopes: { section: "saraban", params: ["tab"] },
	"saraban-doc": { section: "saraban", params: ["kind", "name"] },
	"saraban-form": { section: "saraban", params: ["kind", "name", "source"] },
	// ผรม.: name = new (ใหม่) หรือเลขที่ / ใบเบิกใหม่: agreement = สัญญาที่จะเบิก
	agreements: { section: "subcontract", params: ["tab"] },
	claims: { section: "subcontract", params: ["tab"] },
	agreement: { section: "subcontract", params: ["name"] },
	claim: { section: "subcontract", params: ["name", "agreement"] },
	variations: { section: "subcontract", params: ["tab"] },
	variation: { section: "subcontract", params: ["name", "agreement"] },
	// บัญชี: รายการ (tab) / หน้าเอกสาร kind = ชื่อหน้ารายการ (ไฮไลต์เมนูผ่าน kind_pages): รับ/จ่ายชำระ (acc-receipts/acc-payments),
	// ใบกำกับภาษี (acc-sales-tax/acc-purchase-tax) / หนังสือรับรอง: name = new + source = จ่ายชำระต้นทาง
	// รายงานภาษี: report = sales/purchase/pnd3/pnd53, month = YYYY-MM
	...Object.fromEntries(
		Object.entries(ACCOUNTING_PLACEHOLDERS).map(([view, page]) => [view, { section: "accounting", params: [], when: page.when }])
	),
	"acc-dashboard": { section: "accounting", params: [] },
	"acc-wht-received": { section: "accounting", params: ["tab", "month"], query_params: ["month", "address"], when: (b) => b.accounting?.["acc-wht-received"] },
	"acc-general-ledger": { section: "accounting", params: [], when: (b) => b.accounting?.["acc-general-ledger"] },
	"acc-si": { section: "accounting", params: ["filter"] },
	"acc-pi": { section: "accounting", params: ["filter"] },
	"acc-invoice-doc": { section: "accounting", params: ["kind", "name"], when: can_open_invoice },
	"acc-invoice-form": { section: "accounting", params: ["kind", "name", "source"], when: can_open_invoice },
	"acc-expense-advances": { section: "accounting", params: ["filter"] },
	"acc-cheques-in": { section: "accounting", params: ["tab"] },
	"acc-cheques-out": { section: "accounting", params: ["tab"] },
	"acc-bank-accounts": { section: "accounting", params: [] },
	"acc-ledger-account": { section: "accounting", params: ["name"], when: (b) => b.accounting?.["acc-general-ledger"] },
	"acc-bank-detail": { section: "accounting", params: ["name"], when: (b) => b.accounting?.["acc-bank-accounts"]?.read },
	"acc-receipts": { section: "accounting", params: ["tab"] },
	"acc-payments": { section: "accounting", params: ["tab"] },
	"acc-wht": { section: "accounting", params: ["tab"], query_params: ["month", "address", "report"] },
	"acc-sales-tax": { section: "accounting", params: ["tab"], query_params: ["month", "address"] },
	"acc-purchase-tax": { section: "accounting", params: ["tab"], query_params: ["month", "address"] },
	"acc-payment": { section: "accounting", params: ["kind", "name"] },
	"acc-wht-doc": { section: "accounting", params: ["name", "source"] },
	"acc-tax-doc": { section: "accounting", params: ["kind", "name"] },
	"acc-tax-report": { section: "accounting", params: ["report", "month"], when: (b) => b.accounting?.reports?.length },
	// เงินประกันผลงาน: รายการ (tab) / หน้าเอกสาร `<รายการ>-doc` (type = rr/ri/rp/rl, name = new = ใบขอคืน/ใบคืนใหม่,
	// source = เงินประกันต้นทางของใบใหม่)
	"acc-retention-in": { section: "accounting", params: ["tab"] },
	"acc-retention-out": { section: "accounting", params: ["tab"] },
	"acc-retention-in-doc": { section: "accounting", params: ["type", "name", "source"] },
	"acc-retention-out-doc": { section: "accounting", params: ["type", "name", "source"] },
	"sell-retention": { section: "sales", params: ["tab"] },
	"sell-retention-doc": { section: "sales", params: ["type", "name", "source"] },
	"buy-retention": { section: "purchase", params: ["tab"] },
	"buy-retention-doc": { section: "purchase", params: ["type", "name", "source"] },
	// ข้อมูลหลัก: รายการ (tab) / หน้าข้อมูล kind = ชื่อหน้ารายการ (ไฮไลต์เมนูผ่าน kind_pages) name = new (ใหม่) หรือรหัส
	"md-employees": { section: "master", params: ["tab"] },
	"md-items": { section: "master", params: ["tab"] },
	"md-customers": { section: "master", params: ["tab"] },
	"md-suppliers": { section: "master", params: ["tab"] },
	"md-projects": { section: "master", params: ["tab"] },
	"md-labour-roles": { section: "master", params: ["tab"] },
	"md-equipment-types": { section: "master", params: ["tab"] },
	"md-doc": { section: "master", params: ["kind", "name"] },
	// คนงาน: day = วันใดก็ได้ในรอบ (ว่าง = รอบปัจจุบัน)
	labour: { section: "labour", params: ["day"] },
	"labour-periods": { section: "labour", params: ["tab"] },
	advances: { section: "labour", params: [] },
	workers: { section: "labour", params: [] },
};

// ค่าของหมวดออฟฟิศที่ bundle ConsERP (site_app.bundle.js) รวมเข้า configure() (เดิมอยู่ office_app.bundle.js)
export const PARENT_TAB = {
	"boq-form": "boq",
	// หน้าเต็มของพนักงาน (HrEmployee.vue) อยู่ใต้เมนูพนักงาน
	"hr-employee": "hr-employees",
	agreement: "agreements",
	claim: "claims",
	variation: "variations",
	...RETENTION_PAGES,
	...ACCOUNTING_PAGES,
};
// หน้าดู/ฟอร์มไฮไลต์เมนูตาม params.kind (สารบรรณ: kind = ชื่อหน้ารายการ เช่น letters-in)
export const KIND_PAGES = ["buy-doc", "sell-doc", "buy-form", "sell-form", "saraban-doc", "saraban-form", "hr-doc", "acc-payment", "acc-tax-doc", "acc-invoice-doc", "acc-invoice-form", "md-doc"];
// ตัวเลขบนเมนู: ขอบเขต = ตัวกรองโครงการ + บริษัท (scope_args ของหมวดนั้น เพราะโหลดพร้อมหมวดอื่น)
export const SUMMARY_API = {
	purchase: () => ["consbiz.site_docs.get_summary", { section: "buy", ...scope_args("purchase") }],
	sales: () => ["consbiz.site_docs.get_summary", { section: "sell", ...scope_args("sales") }],
	hr: () => ["consbiz.hr_attendance.get_summary", scope_args("hr")],
	saraban: () => ["consbiz.saraban.get_summary", scope_args("saraban")],
	subcontract: () => ["consbiz.subcontract_app.get_summary", scope_args("subcontract")],
	accounting: () => ["consbiz.accounting_app.get_summary", scope_args("accounting")],
};
