// ข้อความรายงาน/คำขอประจำวันสำหรับส่งเข้ากลุ่มไลน์ (รูปแบบเดียวกับที่ทีมพิมพ์เอง) สร้างจากข้อมูลในแอป ไม่ต้องพิมพ์ซ้ำ
// 1 งานย่อย = 1 บรรทัด: "-ชื่องานย่อย" ขึ้นบรรทัดใหม่ "ชื่อย่อ//หมายเหตุ" งานที่ไม่มีงานย่อยใช้ชื่องานแทน
import { toast } from "./api.js";

const be_short = (iso) => {
	const [y, m, d] = String(iso).split("-").map(Number);
	return `${String(d).padStart(2, "0")}/${String(m).padStart(2, "0")}/${String((y + 543) % 100).padStart(2, "0")}`;
};

const n2 = (value) => Number(value || 0).toLocaleString("th-TH", { maximumFractionDigits: 2 });
// % ของโครงการละเอียดกว่าปริมาณ (ผลงานต่อวันเล็กมาก เช่น 0.063%) ตรงกับที่หน้ารายงานแสดง 3 ตำแหน่ง
const p3 = (value) => Number(value || 0).toLocaleString("th-TH", { maximumFractionDigits: 3 });

// สรุปผลงานวันนี้ของงานหลัก (ปริมาณ หรือ % ถ้าเป็นงานเหมา) + ความคืบหน้าโครงการ สะสม เทียบแผน เร็ว/ช้ากว่าแผนกี่ %
function progress_summary(doc) {
	const out = [];
	const done = (doc.items || []).filter((row) => Number(row.boq_qty) > 0 ? Number(row.qty) > 0 : Number(row.percent) > 0);
	if (done.length) {
		out.push("", "สรุปผลงานวันนี้");
		for (const row of done) {
			const amount = Number(row.boq_qty) > 0 ? `${n2(row.qty)} ${row.uom || ""}`.trim() : `${n2(row.percent)}%`;
			out.push(`-${row.item_name}  ${amount}`);
		}
	}
	if (doc.cumulative_progress !== undefined && doc.cumulative_progress !== null) {
		const variance = Number(doc.progress_variance) || 0;
		const plan = doc.plan_basis === "Baseline" ? "แผนสัญญา" : "แผนปัจจุบัน";
		out.push("", "ความคืบหน้าโครงการ");
		out.push(`ผลงานวันนี้ ${p3(doc.today_progress)}%  สะสม ${p3(doc.cumulative_progress)}%`);
		out.push(
			`${plan}สะสม ${p3(doc.baseline_progress)}% : ${variance < 0 ? "ช้ากว่าแผน" : variance > 0 ? "เร็วกว่าแผน" : "ตรงตามแผน"}${variance ? ` ${p3(Math.abs(variance))}%` : ""}`
		);
	}
	return out;
}

// doc = เอกสารจาก get_report_form / serialize (items, details, labour, equipment, abbrs, date, remarks) kind = "dr" | "drq"
export function build_line_text(kind, doc, project_name) {
	const out = [];
	out.push(kind === "drq" ? `Request  ${be_short(doc.date)}` : `Report ${be_short(doc.date)}`);
	if (kind === "drq") out.push(`ทำงาน      ${be_short(doc.date)}`);
	out.push("", project_name || "");
	if (kind === "dr" && doc.weather) {
		out.push(`สภาพอากาศ: ${doc.weather}`);
		// ฝนตก ฯลฯ: ช่วงเวลาที่ตก (บรรทัดละช่วง)
		for (const w of doc.weather_periods || []) {
			const time = [w.start_time, w.end_time].filter(Boolean).join("-");
			if (time) out.push(`-${time} น.`);
		}
		if (doc.has_weather_impact) {
			out.push(`ผลกระทบต่องาน: หยุดงาน ${Number(doc.weather_lost_hours) || 0} ชม.${doc.weather_impact ? ` (${doc.weather_impact})` : ""}`);
		}
		out.push("");
	}
	const abbrs = doc.abbrs || {};
	// ชื่อย่อของงาน = ของงานนั้น หรือของหัวข้อกลุ่มที่ใกล้ที่สุดที่ตั้งไว้ (1.2.3 -> 1.2 -> 1)
	const abbr_of = (wbs) => {
		for (let parts = String(wbs).split("."); parts.length; parts.pop()) {
			const found = abbrs[parts.join(".")];
			if (found) return found;
		}
		return "";
	};
	// หัวข้อกลุ่มที่งานอยู่ (ชั้นเดียวที่ใกล้ที่สุด ไม่ใส่ทั้งสาย เพราะยาว) ชื่อซ้ำกันข้ามหมวดได้ จึงบอกหมวดด้วย
	// มีชื่อย่อของหมวด = ใช้ชื่อย่อแทนชื่อเต็ม
	const group_of = (item) => {
		const last = String(item.group_path || "").split(" > ").pop().trim();
		if (!last) return "";
		const [wbs, ...name] = last.split(" ");
		return `หมวด ${wbs} ${abbrs[wbs] || name.join(" ")}`.trim();
	};
	// งานหลักแต่ละงานเป็นบล็อก คั่นด้วย ------ หัวบล็อก = ชื่องานหลัก (ชื่อย่อ) ตามด้วยงานย่อยบรรทัดละช่วง
	const blocks = [];
	for (const item of doc.items || []) {
		const abbr = abbr_of(item.wbs);
		// มีชื่อย่อ = ต่อท้ายชื่องานในวงเล็บ ไม่บอกหมวด / ไม่มี = บอกหมวดที่งานอยู่ (กันชื่องานซ้ำข้ามหมวด)
		const title = `${item.wbs} ${item.item_name}${abbr ? ` (${abbr})` : ""}`;
		const lines = ["------", title, abbr ? "" : group_of(item), ""].filter((x, i) => x || i === 3);
		for (const d of (doc.details || []).filter((x) => x.wbs === item.wbs)) {
			const where = [abbr, String(d.remarks || "").trim()].filter(Boolean).join("//");
			const qty = Number(d.qty) ? `  ${Number(d.qty).toLocaleString("th-TH")} ${d.uom || ""}`.trimEnd() : "";
			lines.push(`-${d.detail || item.item_name}${qty}${where ? `\n${where}` : ""}`, "");
		}
		while (lines[lines.length - 1] === "") lines.pop();
		blocks.push(lines.join("\n"));
	}
	if (blocks.length) out.push(blocks.join("\n\n"), "------");
	const labour = (doc.labour || []).filter((r) => Number(r.qty) > 0);
	if (labour.length) out.push("", "คนงาน", ...labour.map((r) => `${r.role}  ${r.qty} คน`));
	const equipment = (doc.equipment || []).filter((r) => Number(r.qty) > 0);
	if (equipment.length) out.push("", "เครื่องจักร", ...equipment.map((r) => `-${r.equipment}  ${r.qty} คัน`));
	if (kind === "dr") out.push(...progress_summary(doc));
	if (doc.remarks) out.push("", `หมายเหตุ ${doc.remarks}`);
	return out.join("\n").replace(/\n{3,}/g, "\n\n").trim();
}

// ส่งเข้าไลน์ แยก 2 ปุ่ม: ไลน์ทิ้งข้อความเมื่อแชร์พร้อมไฟล์รูป (ส่งมาเฉพาะรูป) จึงส่งข้อความกับรูปแยกกัน
// ข้อความ: หน้าต่างแชร์ของเครื่อง ไม่รองรับ = คัดลอกไว้ให้วางในไลน์
export async function share_text(text) {
	try {
		if (navigator.share) {
			await navigator.share({ text });
			return;
		}
	} catch (error) {
		if (error?.name === "AbortError") return;
	}
	await copy_text(text);
}

async function copy_text(text) {
	try {
		await navigator.clipboard.writeText(text);
		toast("คัดลอกข้อความแล้ว วางในไลน์ได้เลย", "success");
		return true;
	} catch {
		toast("คัดลอกไม่สำเร็จ", "error");
		return false;
	}
}

// รูป: แชร์เป็นไฟล์ (ครั้งละไม่เกิน 20 รูป) พร้อมคัดลอกข้อความไว้ก่อน ถ้าส่งรูปแล้วอยากมีสรุปก็วางต่อท้ายได้
export async function share_photos(photo_urls, text = "") {
	if (!photo_urls.length) return toast("รายงานนี้ยังไม่มีรูป", "info");
	if (text) await copy_text(text);
	try {
		const files = [];
		for (const url of photo_urls.slice(0, 20)) {
			const blob = await (await fetch(url, { credentials: "same-origin" })).blob();
			files.push(new File([blob], url.split("/").pop() || "photo.jpg", { type: blob.type || "image/jpeg" }));
		}
		if (!navigator.canShare?.({ files })) return toast("เครื่องนี้แชร์รูปจากแอปไม่ได้ ให้บันทึกรูปแล้วส่งเอง", "warning");
		await navigator.share({ files });
	} catch (error) {
		if (error?.name !== "AbortError") toast("ส่งรูปไม่สำเร็จ ลองกดอีกครั้ง", "error");
	}
}
