// ชนิดเอกสารจัดซื้อ/ขาย ใช้ร่วมทุกแอป (ตรงกับ DOCS ใน consbiz/site_docs.py)
// section = หมวดที่มีหน้า <section>-doc / <section>-form ของชนิดนั้น
import { app } from "../app.js";
import { boot, go, state } from "../api.js";
export const DOC_KINDS = {
	mr: {
		doctype: "Material Request",
		sheet_view: true,
		section: "buy",
		label: "ใบขอซื้อ",
		// แท็บรายการของขั้นอนุมัติ/ลงนาม (consbiz/doc_approval.py)
		pending: "รออนุมัติ",
		icon: "clipboard",
		tone: "teal",
		project: true,
		todo: "รอสั่งซื้อ",
		progress: [
			["per_ordered", "สั่งซื้อ"],
			["per_received", "รับของ"],
		],
	},
	po: {
		doctype: "Purchase Order",
		sheet_view: true,
		section: "buy",
		label: "ใบสั่งซื้อ",
		// แท็บรายการของขั้นอนุมัติ/ลงนาม (consbiz/doc_approval.py)
		pending: "รอลงนาม",
		icon: "cart",
		tone: "blue",
		project: true,
		party: "ผู้ขาย",
		todo: "รอรับ/วางบิล",
		due: "กำหนดส่ง",
		progress: [
			["per_received", "รับของ"],
			["per_billed", "วางบิล"],
		],
	},
	pi: {
		doctype: "Purchase Invoice",
		sheet_view: true,
		section: "buy",
		label: "ใบแจ้งหนี้ซื้อ",
		// แท็บรายการของขั้นอนุมัติ/ลงนาม (consbiz/doc_approval.py)
		pending: "รอลงนาม",
		icon: "file",
		tone: "violet",
		project: true,
		party: "ผู้ขาย",
		todo: "ค้างจ่าย",
		due: "ครบกำหนดจ่าย",
	},
	qtn: {
		doctype: "Quotation",
		section: "sell",
		label: "ใบเสนอราคา",
		icon: "file",
		tone: "violet",
		project: false,
		party: "ลูกค้า",
		todo: "รอตอบรับ",
		due: "ยืนราคาถึง",
	},
	so: {
		doctype: "Sales Order",
		section: "sell",
		label: "ใบสั่งขาย",
		icon: "clipboard-check",
		tone: "blue",
		project: true,
		party: "ลูกค้า",
		todo: "รอส่งมอบ/วางบิล",
		due: "กำหนดส่งมอบ",
		progress: [
			["per_delivered", "ส่งมอบ"],
			["per_billed", "วางบิล"],
		],
	},
	si: {
		doctype: "Sales Invoice",
		section: "sell",
		label: "ใบแจ้งหนี้ขาย",
		icon: "receive",
		tone: "green",
		project: true,
		party: "ลูกค้า",
		todo: "ค้างรับ",
		due: "ครบกำหนดรับ",
	},
};

// แอปที่ดูแลเอกสารทุกชนิด (สั่งซื้อ แจ้งหนี้ ขาย) แอปหน้างานดูแลเฉพาะใบขอซื้อ (app.doc_kinds)
const DOC_APP = "office";
// ชุดเอกสาร → หมวดของแอปที่ดูแล (URL)
const DOC_APP_SECTION = { buy: "purchase", sell: "sales" };

// สิทธิ์ของผู้ใช้ต่อชนิดเอกสาร (site_docs.doc_permissions) ptype = read / create / submit / export
export const can_doc = (kind, ptype = "read") => !!boot.docs?.[kind]?.[ptype];

export const ACCOUNTING_INVOICES = { "acc-si": "si", "acc-pi": "pi" };
export const doc_kind = (view) => ACCOUNTING_INVOICES[view] || view;

export function doc_list_view(kind) {
	const alias = `acc-${kind}`;
	return state.section === "accounting" && ACCOUNTING_INVOICES[alias] && can_doc(kind) ? alias : kind;
}

export function doc_target(kind, page) {
	const list = doc_list_view(kind);
	return list === kind ? { view: `${DOC_KINDS[kind].section}-${page}`, kind } : {
		view: `acc-invoice-${page}`,
		kind: list,
	};
}

export function go_doc(kind, page, params, options) {
	const target = doc_target(kind, page);
	go(target.view, { kind: target.kind, ...params }, options);
}

// ขอซื้อจากแผนวัสดุ (หมวดทรัพยากร): ส่งแถวที่ติ๊กไปฟอร์ม ใบขอซื้อยังไม่ถูกบันทึกจนกว่าผู้ใช้จะกดเอง
// เก็บใน sessionStorage เพราะรายการยาวเกิน URL และให้กดโหลดหน้าฟอร์มใหม่ได้
export const PLAN_SOURCE = "plan";
const PLAN_KEY = "consbiz.site.plan_request";
let plan_stash = null;

export function open_plan_request(project, rows) {
	plan_stash = { project, rows };
	try {
		sessionStorage.setItem(PLAN_KEY, JSON.stringify(plan_stash));
	} catch {
		/* เข้าถึงไม่ได้: ใช้ค่าในหน่วยความจำ */
	}
	go("buy-form", { kind: "mr", name: "new", source: PLAN_SOURCE });
}

export function plan_request() {
	if (plan_stash) return plan_stash;
	try {
		return JSON.parse(sessionStorage.getItem(PLAN_KEY) || "null");
	} catch {
		return null;
	}
}

export function clear_plan_request() {
	plan_stash = null;
	try {
		sessionStorage.removeItem(PLAN_KEY);
	} catch {
		/* เข้าถึงไม่ได้ */
	}
}

// แอปนี้เปิด/สร้างเอกสารชนิดนี้เองได้ไหม
export const in_app = (kind) => app.doc_kinds.includes(kind);

// URL หน้าดูเอกสารในแอปที่ดูแล (ผู้ใช้ไม่มีแอปนั้น = ระบบเต็ม)
export function doc_url(kind, name) {
	const config = DOC_KINDS[kind];
	const owner = (boot.apps || []).find((a) => a.key === DOC_APP);
	if (owner)
		return `${owner.url}/${DOC_APP_SECTION[config.section]}/${config.section}-doc/${kind}/${encodeURIComponent(name)}`;
	return `/app/${config.doctype.toLowerCase().replace(/ /g, "-")}/${encodeURIComponent(name)}`;
}

// เปิดเอกสาร: ชนิดที่แอปนี้ดูแลเปิดในแอป ที่เหลือไปแอปที่ดูแล
export function open_doc(kind, name) {
	if (in_app(kind)) go_doc(kind, "doc", { name });
	else window.location.href = doc_url(kind, name);
}
