// เอกสารของหมวดสารบรรณ (API consbiz/saraban.py, key = ชื่อหน้ารายการใน sections.js และ KINDS ของ saraban.py)
// kind เป็นชื่อหน้ารายการด้วย เพราะหน้าดู/ฟอร์มไฮไลต์เมนูตาม params.kind (kind_pages ของ office_app.bundle.js)
// สถานะในแถว: status_label / status_tone มาจาก server (saraban.status_of)

import { thai_date } from "../../../shared/api.js";

export const API = "consbiz.saraban";

// 2026-12-19: รายการใช้ table_pair (สถานะอยู่ใต้เลขที่ เหมือนรายการบัญชี) คอลัมน์กว้าง = เรื่อง + บรรทัดรอง (เลขที่หนังสือ / ผู้รับ)
const date_cell = (key, label) => ({ key, label, format: (r) => (r[key] ? thai_date(r[key], { year: true }) : "") });

// สถานะของหนังสือเข้า (ค่าใน DocType เป็นภาษาไทย ตรงกับ LI_* ใน saraban.py)
export const LI = {
	WAIT: "รอเสนอ",
	PROPOSE: "เสนออนุมัติ",
	APPROVED: "อนุมัติ",
	REJECTED: "ไม่อนุมัติ",
	DONE: "เสร็จสิ้น", // ปิดเรื่องแล้ว ไฟล์แนบถูกลบ (saraban.complete)
};

// ขั้นเสร็จสิ้นของหนังสือเข้า/ออก (saraban.DONE): บันทึกด้วยปุ่ม "เสร็จสิ้น" เท่านั้น จึงไม่อยู่ใน LETTER_OUT_STATUS
export const DONE = "เสร็จสิ้น";

export const LETTER_OUT_STATUS = [
	{ value: "ดำเนินการ", label: "ดำเนินการ" },
	{ value: "พิจารณา", label: "พิจารณา" },
	{ value: "อนุมัติ", label: "อนุมัติ" },
	{ value: "ไม่อนุมัติ", label: "ไม่อนุมัติ" },
];

export const RECIPIENT_TYPES = [
	{ value: "Customer", label: "ลูกค้า" },
	{ value: "Supplier", label: "ผู้ขาย / ผู้รับเหมา" },
	{ value: "Accounting Office", label: "สำนักงานบัญชี" },
	{ value: "Other", label: "อื่นๆ" },
];
export const recipient_label = (value) =>
	RECIPIENT_TYPES.find((r) => r.value === value)?.label || value || "";
// ประเภทผู้รับที่เป็นคู่ค้า (ตรงกับ PARTY_TYPES ใน transmittal.py)
export const PARTY_TYPES = { Customer: "Customer", Supplier: "Supplier" };

// ชื่อเอกสารที่ดึงเข้าใบนำส่งได้ (transmittal.SOURCES)
export const SOURCE_LABELS = {
	"Sales Tax Invoice": "ใบกำกับภาษีขาย",
	"Purchase Tax Invoice": "ใบกำกับภาษีซื้อ",
	"Withholding Tax Cert": "หนังสือรับรองหัก ณ ที่จ่าย",
	"Sales Invoice": "ใบแจ้งหนี้ขาย",
	"Purchase Invoice": "ใบแจ้งหนี้ซื้อ",
	"Retention Invoice": "ใบเบิกเงินประกันผลงาน",
};

// กำหนดตอบกลับ: due_left (server) = วันที่เหลือ ลบ = เลยกำหนด null = ไม่มีกำหนด/เรื่องจบแล้ว
export function due_text(row) {
	const left = row.due_left;
	if (left == null) return "";
	if (left < 0) return `เลยกำหนด ${-left} วัน`;
	if (left === 0) return "ครบกำหนดวันนี้";
	return left <= 3 ? `อีก ${left} วันครบกำหนด` : "";
}
const overdue = (row) => row.due_left != null && row.due_left < 0;
// ข้อความใต้สถานะ: กำหนดตอบ / งานที่มอบให้เรา (ต่อท้ายด้วยข้อความเฉพาะชนิด)
const notes = (extra) => (row) =>
	[due_text(row), row.to_ack ? "มอบให้คุณ" : "", extra?.(row)].filter(Boolean).join(" · ") || null;
const todo_tab = { value: "assigned", label: "มอบให้ฉัน", test: (r) => !!r.to_ack };
const overdue_tab = { value: "overdue", label: "เลยกำหนด", test: overdue };

const is = (status) => (row) => row.docstatus === 1 && row.status === status;
const draft = (row) => row.docstatus === 0;

// filters: แท็บของหน้ารายการ (ตัวแรก = ค่าตั้งต้น) test(row) = แถวที่อยู่ในแท็บ
// date / party / title: ช่องที่แสดงในรายการ
export const SARABAN_KINDS = {
	"letters-in": {
		title_first: true,
		doctype: "Letter In",
		label: "หนังสือเข้า",
		icon: "inbox",
		title: (row) => row.title,
		party: (row) => row.document_no,
		party_label: "เลขที่หนังสือ",
		date: "receive_date",
		date_label: "ลงรับ",
		table_pair: {
			party: (r) => r.title,
			party_label: "เรื่อง / เลขที่หนังสือ",
			sub: (r) => r.document_no,
			fields: [{ key: "project", label: "โครงการ" }, date_cell("document_date", "ลงวันที่")],
			after_date: [date_cell("due_date", "กำหนดตอบ"), { key: "approver_name", label: "ผู้อนุมัติ" }],
		},
		search: ["name", "title", "document_no", "receiver_name", "approver_name", "project"],
		filters: [
			{
				value: "todo",
				label: "รอดำเนินการ",
				test: (r) =>
					draft(r) || (r.docstatus === 1 && [LI.WAIT, LI.REJECTED, LI.APPROVED].includes(r.status)),
			},
			todo_tab,
			overdue_tab,
			{
				value: "mine",
				label: "รอฉันอนุมัติ",
				test: (r, me) => is(LI.PROPOSE)(r) && r.approver === me,
			},
			{ value: "waiting", label: "รออนุมัติ", test: is(LI.PROPOSE) },
			{ value: "approved", label: "อนุมัติแล้ว", test: is(LI.APPROVED) },
			{ value: "done", label: "เสร็จสิ้น", test: is(LI.DONE) },
			{ value: "all", label: "ทั้งหมด", test: () => true },
		],
	},
	"letters-out": {
		title_first: true,
		doctype: "Letter Out",
		label: "หนังสือออก",
		icon: "send",
		title: (row) => row.title,
		party: (row) => row.receiver,
		party_label: "ผู้รับ",
		date: "sent_date",
		date_label: "วันที่ส่ง",
		table_pair: {
			party: (r) => r.title,
			party_label: "เรื่อง / ผู้รับ",
			sub: (r) => r.receiver,
			fields: [{ key: "project", label: "โครงการ" }],
			after_date: [date_cell("due_date", "กำหนดตอบ"), { key: "sender_name", label: "ผู้ส่ง" }, date_cell("receive_date", "วันที่รับ")],
		},
		search: ["name", "title", "receiver", "sender_name", "project"],
		filters: [
			todo_tab,
			overdue_tab,
			{
				value: "open",
				label: "ดำเนินการ",
				test: (r) =>
					draft(r) ||
					(r.docstatus === 1 && r.document_status !== DONE),
			},
			{
				value: "done",
				label: "ได้คำตอบแล้ว",
				test: (r) =>
					r.docstatus === 1 && ["อนุมัติ", "ไม่อนุมัติ"].includes(r.document_status),
			},
			{ value: "finished", label: "เสร็จสิ้น", test: (r) => r.docstatus === 1 && r.document_status === DONE },
			{ value: "all", label: "ทั้งหมด", test: () => true },
		],
	},
	transmittals: {
		title_first: true,
		doctype: "Transmittal",
		label: "ใบนำส่งเอกสาร",
		icon: "layers",
		title: (row) => row.title,
		party: (row) => row.recipient_name || recipient_label(row.recipient_type),
		party_label: "ผู้รับ",
		date: "date",
		date_label: "วันที่",
		table_pair: {
			party: (r) => r.title,
			party_label: "เรื่อง / ผู้รับ",
			sub: (r) => r.recipient_name || recipient_label(r.recipient_type),
			fields: [{ key: "project", label: "โครงการ" }],
			after_date: [date_cell("sent_date", "วันที่ส่ง")],
		},
		search: ["name", "title", "recipient_name", "project"],
		filters: [
			{ value: "draft", label: "ร่าง", test: draft },
			{ value: "to-send", label: "รอส่ง", test: is("To Send") },
			{ value: "sent", label: "ส่งแล้ว", test: is("Sent") },
			{ value: "received", label: "รับแล้ว", test: is("Received") },
			{ value: "all", label: "ทั้งหมด", test: () => true },
		],
	},
	envelopes: {
		doctype: "Envelope",
		label: "ใบปะหน้าซอง",
		icon: "mail",
		title: (row) => row.remark || row.to || row.name,
		party: (row) => row.to,
		party_label: "ถึง",
		date: "send_date",
		date_label: "วันที่ส่ง",
		search: ["name", "to", "receiver", "remark", "reference_name"],
		filters: [
			{ value: "draft", label: "ร่าง", test: draft },
			{ value: "sent", label: "ส่งแล้ว", test: (r) => r.docstatus === 1 },
			{ value: "all", label: "ทั้งหมด", test: () => true },
		],
	},
};

// ค่าที่หน้ารายการกลาง (common/KindList.vue) ใช้: API, สิทธิ์ใน boot, หน้าดู/ฟอร์ม, ข้อความใต้สถานะ
for (const [key, kind] of Object.entries(SARABAN_KINDS)) {
	Object.assign(kind, {
		api: API,
		boot: "saraban",
		open: (row) => ["saraban-doc", { kind: key, name: row.name }],
		create: () => ["saraban-form", { kind: key, name: "new" }],
	});
}
SARABAN_KINDS["letters-in"].status_note = notes((row) => (row.status === LI.PROPOSE ? row.approver_name : null));
SARABAN_KINDS["letters-out"].status_note = notes();
