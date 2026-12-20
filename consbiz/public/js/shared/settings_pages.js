// หัวข้อของหน้าตั้งค่า ที่เดียวทั้งแอป แยก 2 ชุด (ตกลง 2026-12-16)
// - บัญชีของฉัน (เมนู avatar): ข้อมูลส่วนตัว การแสดงผล ทุกคนเปิดได้
// - ตั้งค่าระบบ (เฉพาะผู้ดูแลระบบ = boot.can.settings) แยกตามหมวด เปิดได้ 2 ทาง เนื้อหาชุดเดียวกัน (module_topics):
//   เมนู ⋯ ในหัวรายการของหมวดนั้น (SettingsDialog) / หน้า "ตั้งค่าระบบ" ท้ายแถบข้าง (SystemSettings.vue, /conserp/settings/<หมวด>/<หัวข้อ>)
// หัวข้อใหม่: เพิ่มที่ MODULE (module = ชื่อหมวด, props = ส่งให้ component, when = เห็นตามสิทธิ์) ทุกหมวดมีหัวข้อ "สิทธิ์การใช้งาน" ต่อท้ายให้เอง
// section.settings / groups[].settings (sections.js) = key ของหัวข้อแรกที่เปิดจากเมนู ⋯
import PermissionSettings from "./components/settings/PermissionSettings.vue";
import LabourSettings from "./components/settings/LabourSettings.vue";
import HrSettings from "./components/settings/HrSettings.vue";
import ProfileSettings from "./components/settings/ProfileSettings.vue";
import AppearanceSettings from "./components/settings/AppearanceSettings.vue";
import ContractTemplates from "./components/settings/ContractTemplates.vue";
import PrintSettings from "./components/settings/PrintSettings.vue";
import ApprovalSettings from "./components/settings/ApprovalSettings.vue";
import { boot } from "./api.js";
import { GROUPS, MODULE_META } from "./modules.js";

const has_hr = () => (boot.sections || []).includes("hr");

const PERSONAL = [
	{ key: "profile", group: "บัญชีของฉัน", label: "ข้อมูลส่วนตัว", icon: "user", component: ProfileSettings, when: () => !boot.guest },
	{ key: "appearance", group: "บัญชีของฉัน", label: "การแสดงผล", icon: "sun", component: AppearanceSettings },
];

// หมวดบุคคล: 1 หัวข้อต่อกลุ่มเมนู (module ตรงกับ hr_setup.MODULES)
const HR = [
	{ key: "hr-time", label: "เวลาทำงาน", icon: "clock", module: "time" },
	{ key: "hr-pay", label: "เงินเดือน", icon: "wallet", module: "pay" },
	{ key: "hr-expense", label: "ค่าใช้จ่าย", icon: "receive", module: "expense" },
	{ key: "hr-people", label: "พนักงาน", icon: "users", module: "people" },
];

const MODULE = [
	...HR.map((p) => ({
		key: p.key,
		module: "hr",
		group: "บุคคล",
		label: p.label,
		icon: p.icon,
		component: HrSettings,
		props: { module: p.module, label: p.label },
		when: has_hr,
	})),
	// แม่แบบสัญญาจ้าง (ตกลง 2026-11-18, consbiz/contract_terms.py) อยู่ท้ายหัวข้อของหมวดบุคคล
	{
		key: "hr-contract-templates",
		module: "hr",
		group: "บุคคล",
		label: "แม่แบบสัญญาจ้าง",
		icon: "file",
		component: ContractTemplates,
		when: () => has_hr() && !!boot.hr_docs?.["hr-contracts"],
	},
	// หมวดจัดซื้อ: แบบฟอร์มพิมพ์ของใบขอซื้อ/สั่งซื้อ/แจ้งหนี้ (ตกลง 2026-11-18, consbiz/print_settings.py)
	{
		key: "purchase-print",
		module: "purchase",
		group: "จัดซื้อ",
		label: "แบบฟอร์มพิมพ์",
		icon: "printer",
		component: PrintSettings,
		props: { section: "buy" },
		when: () => (boot.sections || []).includes("purchase"),
	},
	// หมวดจัดซื้อ: Role ที่อนุมัติใบขอซื้อ / ลงนามใบสั่งซื้อ-ใบแจ้งหนี้ซื้อ + บันทึกการลงนามแทน (ตกลง 2026-11-19, consbiz/doc_approval.py)
	{
		key: "purchase-approval",
		module: "purchase",
		group: "จัดซื้อ",
		label: "การอนุมัติ/ลงนาม",
		icon: "check",
		component: ApprovalSettings,
		when: () => (boot.sections || []).includes("purchase"),
	},
	// หมวดงานหน้างาน: แบบฟอร์มพิมพ์ของรายงานประจำวัน/ขออนุมัติปฏิบัติงาน
	{
		key: "work-print",
		module: "work",
		group: "งานหน้างาน",
		label: "แบบฟอร์มพิมพ์",
		icon: "printer",
		component: PrintSettings,
		props: { section: "work" },
		when: () => !!(boot.can?.view_daily_report || boot.can?.view_daily_request),
	},
	// หมวดจ้างเหมาช่วง: แม่แบบสัญญาจ้างเหมาช่วง แยกตามบริษัท (ตกลง 2026-12-19, consbiz/subcontract_terms.py) หน้าเดียวกับแม่แบบสัญญาจ้าง
	{
		key: "subcontract-contract-templates",
		module: "subcontract",
		group: "ผู้รับเหมา",
		label: "แม่แบบสัญญา",
		icon: "file",
		component: ContractTemplates,
		props: { kind: "subcontract" },
		when: () => (boot.sections || []).includes("subcontract"),
	},
	{
		key: "labour",
		module: "labour",
		group: "คนงาน",
		label: "บัญชีค่าแรง",
		icon: "calculator",
		component: LabourSettings,
		when: () => boot.can?.labour_settings,
	},
];

const allowed = (p) => !p.when || p.when();

export const personal_pages = () => PERSONAL.filter(allowed);

export const is_admin = () => !!boot.can?.settings;

// หมวดที่ตั้งค่าได้ = หมวดของหน้างานและออฟฟิศ (ตรงกับ app_settings.MODULES) ชื่อหมวดไม่ซ้ำข้ามแอป
const app_key = (section) => ["site", "office"].find((app) => MODULE_META[app][section]);

// หัวข้อตั้งค่าของหมวด ไม่ใช่ผู้ดูแลระบบ = []
export function module_topics(section) {
	const app = app_key(section);
	if (!app || !is_admin()) return [];
	return [
		...MODULE.filter((p) => p.module === section && allowed(p)),
		{
			key: `${section}-permissions`,
			module: section,
			group: MODULE_META[app][section].label,
			label: "สิทธิ์การใช้งาน",
			icon: "shield",
			component: PermissionSettings,
			props: { module: `${app}:${section}` },
		},
	];
}

// ชื่อหมวดภาษาอังกฤษเว้นวรรค (ตั้งค่าระบบ BOQ) ภาษาไทยเขียนติด (ตั้งค่าระบบจัดซื้อ)
export function module_settings_title(section) {
	const label = MODULE_META[app_key(section)]?.[section]?.label || "";
	return `ตั้งค่าระบบ${/^[A-Za-z]/.test(label) ? " " : ""}${label}`;
}

// ทุกหมวดพร้อมหัวข้อ จัดกลุ่มและเรียงตาม GROUPS (หน้าตั้งค่าระบบ)
export function settings_groups() {
	return GROUPS.map((g) => ({
		key: g.key,
		label: g.label,
		modules: (g.order || []).map((key) => {
			const [app, section] = key.split(":");
			return { ...MODULE_META[app][section], section, topics: module_topics(section) };
		}),
	})).filter((g) => g.modules.length);
}
