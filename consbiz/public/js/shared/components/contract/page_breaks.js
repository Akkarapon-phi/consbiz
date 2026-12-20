// จุดขึ้นหน้าใหม่จริงของสัญญา (ตกลง 2026-12-19) ให้ช่องแก้แบบกระดาษ (TermsEditor) ตรงกับตัวอย่างก่อนพิมพ์/PDF:
// โหลดหน้าเอกสารจาก contract_terms.preview ใน iframe ที่ซ่อนไว้ แล้วให้ paginate.js (ชุดเดียวกับ PDF) ไหลเนื้อหาเป็นคอลัมน์ 1 หน้า
// วัดว่าแต่ละหน้าใหม่เริ่มที่ย่อหน้าไหนของ .ec-body (index = ลูกลำดับที่เท่าไรของเนื้อหา) และลึกจากบนย่อหน้ากี่ px (ย่อหน้าที่ถูกตัดกลาง)
// ช่องแก้มีลูกเรียงตรงกันทีละตัว (ตัวแปรตาราง = กล่อง 1 ตัวเหมือน .ec-block) จึงวางเส้นได้ตรงย่อหน้า/บรรทัดที่ขึ้นหน้าใหม่
import { ec_paginate } from "./paginate.js";

let frame = null;

function hidden_frame() {
	if (frame?.isConnected) return frame;
	frame = document.createElement("iframe");
	// เนื้อหามาจากผู้ใช้: ไม่ให้รันสคริปต์ (allow-same-origin ให้หน้านี้วัดได้)
	frame.setAttribute("sandbox", "allow-same-origin");
	frame.setAttribute("aria-hidden", "true");
	frame.tabIndex = -1;
	frame.style.cssText = "position:fixed;left:-10000px;top:0;width:900px;height:900px;border:0;visibility:hidden;pointer-events:none";
	document.body.appendChild(frame);
	return frame;
}

function load(html) {
	const f = hidden_frame();
	return new Promise((resolve) => {
		f.onload = () => resolve(f.contentDocument);
		f.srcdoc = html;
	});
}

async function settled(doc) {
	await doc.fonts?.ready;
	await Promise.all([...doc.images].map((img) => (img.complete ? null : img.decode().catch(() => null))));
}

// กล่องย่อยที่ใช้วัด: ตาราง = แถว / อื่น ๆ = บรรทัดข้อความ (Range) ไม่ใช้กล่องของย่อหน้าเอง (ส่วนที่ถูกตัดยืดถึงท้ายคอลัมน์)
function atoms(el) {
	const rows = el.querySelectorAll("tr");
	if (rows.length) return [...rows].flatMap((tr) => [...tr.getClientRects()]);
	const range = el.ownerDocument.createRange();
	range.selectNodeContents(el);
	const rects = [...range.getClientRects()];
	return rects.length ? rects : [...el.getClientRects()];
}

function measure(flow, info) {
	const left = flow.getBoundingClientRect().left;
	const col = (r) => Math.floor(((r.left - left) / info.scale + 1) / (info.w + info.gap));
	const body = flow.querySelector(".ec-body");
	const breaks = [];
	if (!body) return { breaks, pages: info.count };
	let current = 0;
	[...body.children].forEach((el, index) => {
		const boxes = atoms(el).filter((r) => r.height > 0 && r.width > 0);
		if (!boxes.length) return;
		const first = el.getClientRects()[0] || boxes[0];
		// ความสูงที่ใช้ไปในคอลัมน์ก่อน ๆ (เทียบความสูงย่อหน้าตอนไม่ถูกตัด)
		let used = 0;
		let col_top = first.top;
		let col_bottom = first.top;
		let col_of = col(boxes[0]);
		if (col_of > current) {
			breaks.push({ index, offset: 0, page: col_of + 1 });
			current = col_of;
		}
		for (const r of boxes) {
			const c = col(r);
			if (c > col_of) {
				used += (col_bottom - col_top) / info.scale;
				col_of = c;
				col_top = r.top;
				col_bottom = r.bottom;
				if (c > current) {
					breaks.push({ index, offset: used, page: c + 1 });
					current = c;
				}
			} else col_bottom = Math.max(col_bottom, r.bottom);
		}
	});
	return { breaks, pages: info.count };
}

// html = หน้าเอกสารจาก contract_terms.preview → { breaks: [{ index, offset, page }], pages }
// เรียกซ้อนกันได้: ใช้ผลของครั้งล่าสุด (คิวเดียว เพราะ iframe เดียว)
let queue = Promise.resolve();
export function measure_breaks(html) {
	const run = queue.then(async () => {
		const doc = await load(html);
		await settled(doc);
		return ec_paginate(doc, { measure });
	});
	queue = run.catch(() => null);
	return run;
}
