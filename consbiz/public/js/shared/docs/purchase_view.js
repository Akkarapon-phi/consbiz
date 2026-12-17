import { ref, watch } from "vue";
import { html_text, money, num } from "../api.js";

export function purchase_tabs(doc) {
	const p = doc.purchase_view || {};
	const field = (label, value, html = false) => ({ label, value, html });
	const group = (label, fields) => ({
		label,
		fields: fields.filter((f) => f.html ? html_text(f.value) : String(f.value ?? "").trim()),
	});
	const address = (label, display, code) => html_text(display)
		? field(label, display, true)
		: field(label, code);
	const contact = (name, display, person, mobile, email) => group(name, [
		address("ชื่อผู้ติดต่อ", display, person),
		field("โทรศัพท์", mobile),
		field("อีเมล", email),
	]);
	const schedule = (p.payment_schedule || []).filter((row) =>
		row.payment_term || html_text(row.description) || row.due_date || row.invoice_portion || row.payment_amount
	);
	const candidates = {
		address: {
			label: "ที่อยู่และผู้ติดต่อ",
			groups: [
				group("ผู้ขาย", [
					address("ที่อยู่ผู้ขาย", p.address_display, p.supplier_address),
					field("กลุ่มผู้ขาย", p.supplier_group),
				]),
				contact("ผู้ติดต่อผู้ขาย", p.contact_display, p.contact_person, p.contact_mobile, p.contact_email),
				group("การจัดส่งและวางบิล", [
					address("ที่อยู่วางบิล", p.billing_address_display, p.billing_address),
					address("ที่อยู่ต้นทาง", p.dispatch_address_display, p.dispatch_address),
					field("ลูกค้าปลายทาง", p.customer_name),
				]),
				contact("ผู้ติดต่อลูกค้า", p.customer_contact_display, p.customer_contact_person, p.customer_contact_mobile, p.customer_contact_email),
			],
		},
		terms: {
			label: "เงื่อนไข",
			groups: [
				{ label: "กำหนดชำระเงิน", fields: [], schedule },
				{ ...group("ข้อกำหนดและเงื่อนไข", [
					field("แม่แบบข้อกำหนด", p.tc_name),
					field("รายละเอียดเงื่อนไข", p.terms, true),
				]), full_width: true },
			],
		},
	};
	for (const tab of Object.values(candidates))
		tab.groups = tab.groups.filter((section) => section.fields.length || section.schedule?.length);
	return Object.fromEntries(Object.entries(candidates).filter(([, tab]) => tab.groups.length));
}

export function purchase_additional(p) {
	const fields = [
		["additional_discount_percentage", "ส่วนลดท้ายบิล (%)", (value) => `${num(value)}%`],
		["discount_amount", "ส่วนลดท้ายบิล (จำนวน)", money],
		["currency", "สกุลเงิน"],
		["conversion_rate", "อัตราแลกเปลี่ยน", num],
		["bill_no", "เลขที่บิลผู้ขาย"],
		["bill_date", "วันที่บิลผู้ขาย", null, "Date"],
		["tax_invoice_number", "เลขที่ใบกำกับภาษี"],
		["tax_invoice_date", "วันที่ใบกำกับภาษี", null, "Date"],
		["po_no", "เลขที่ใบสั่งซื้อลูกค้า"],
		["buying_price_list", "รายการราคาซื้อ"],
		["tax_category", "หมวดภาษี"],
		["advance_payment_status", "สถานะเงินล่วงหน้า"],
		["advance_paid", "เงินล่วงหน้าที่จ่าย", money],
		["supplier_warehouse", "คลังผู้ขาย"],
		["shipping_rule", "กฎการจัดส่ง"],
		["incoterm", "Incoterm"],
		["named_place", "สถานที่ตาม Incoterm"],
		["ref_sq", "ใบเสนอราคาผู้ขาย"],
		["amended_from", "แก้ไขจาก"],
		["inter_company_order_reference", "เอกสารระหว่างบริษัท"],
		["auto_repeat", "เอกสารที่สร้างซ้ำอัตโนมัติ"],
		["letter_head", "หัวจดหมาย"],
		["select_print_heading", "หัวข้อแบบพิมพ์"],
		["language", "ภาษา"],
		["group_same_items", "รวมรายการซ้ำเมื่อพิมพ์", (value) => Number(value) ? "ใช่" : "ไม่ใช่"],
	];
	return fields.filter(([name]) => Object.hasOwn(p, name)).map(([fieldname, label, format, fieldtype]) => ({
		fieldname,
		label,
		value: p[fieldname] != null && p[fieldname] !== "" && format ? format(p[fieldname]) : p[fieldname],
		fieldtype,
	}));
}

export function purchase_accounting(p) {
	const fields = [];
	if (Object.hasOwn(p, "tax_label")) {
		fields.push({ label: "แบบภาษี", value: p.tax_label });
	}
	if (Object.hasOwn(p, "vat_amount")) {
		fields.push({ label: "ภาษีมูลค่าเพิ่ม", value: p.vat_amount == null ? null : money(p.vat_amount) });
	}
	for (const field of DEDUCTS) {
		if (!Object.hasOwn(p, field.subject)) continue;
		const amount = p[field.amount];
		const percent = p[field.percent];
		const values = [
			amount == null ? null : money(amount),
			percent == null ? null : `${num(percent)}%`,
		].filter(Boolean);
		fields.push({ label: field.label, value: Number(p[field.subject]) ? values.join(" · ") : null });
	}
	return fields;
}

// Shared by the PO view and the edit forms with deduction fields.
export const DEDUCTS = [
	{
		label: "หัก ณ ที่จ่าย",
		subject: "custom_subject_to_wht",
		percent: "custom_wht_percent",
		edit: "custom_edit_wht",
		amount: "custom_wht_amount",
	},
	{
		label: "เงินประกันผลงาน",
		subject: "custom_subject_to_retention",
		percent: "custom_retention_percent",
		edit: "custom_edit_retention",
		amount: "custom_retention_amount",
	},
];

function purchasing_fields(data) {
	return [
		{ label: "เงื่อนไขการชำระเงิน", value: data.payment_terms_template, fieldname: "payment_terms_template" },
		{ label: "เลขที่ผู้ขายยืนยัน", value: data.order_confirmation_no, fieldname: "order_confirmation_no" },
		{ label: "วันที่ผู้ขายยืนยัน", value: data.order_confirmation_date, fieldname: "order_confirmation_date", fieldtype: "Date" },
		{ label: "คลังปลายทาง", value: data.set_warehouse, fieldname: "set_warehouse" },
	];
}

export function purchase_header_fields(data) {
	return purchasing_fields(data).filter((field) => Object.hasOwn(data, field.fieldname));
}

export function use_purchase_sticky(enabled) {
	const doc_stick = ref(null);
	const purchase_stuck = ref(false);
	watch(doc_stick, (bar, _, on_cleanup) => {
		if (!enabled || !bar) return;
		const frame = bar.parentElement;
		const update_stuck = () => {
			const position = bar.getBoundingClientRect();
			const bounds = frame.getBoundingClientRect();
			purchase_stuck.value = position.top > bounds.top + 0.5 && position.bottom < bounds.bottom - 0.5;
		};
		window.addEventListener("scroll", update_stuck, { passive: true });
		window.addEventListener("resize", update_stuck);
		on_cleanup(() => {
			window.removeEventListener("scroll", update_stuck);
			window.removeEventListener("resize", update_stuck);
		});
		update_stuck();
	}, { flush: "post" });
	return { doc_stick, purchase_stuck };
}
