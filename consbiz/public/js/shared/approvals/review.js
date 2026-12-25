// อนุมัติ/ไม่อนุมัติเอกสาร 1 ใบ ใช้ร่วมกัน: หน้าอนุมัติ (จอคอม + ไล่ทีละใบ) และ ApprovalSheet ในหน้าของแต่ละหมวด
// ปุ่มอยู่ใน ReviewBar.vue รายละเอียดอยู่ใน ReviewBody.vue
import { computed, onBeforeUnmount, reactive, ref, watch } from "vue";
import { ask, money, post, show_error, toast } from "../api.js";
import { detail_of, load_detail } from "./inbox.js";
import { decided, review_items, work_counts } from "./dayoff.js";
import { KINDS } from "./kinds.js";

const GUARD_MS = 700;

// item = ref ของรายการที่เปิดอยู่ done({ kind, name, key, approve }) = สำเร็จแล้ว
export function use_review(item, done) {
	const busy = ref(false);
	const guarded = ref(false); // ใบใหม่เพิ่งขึ้น: กันนิ้วแตะซ้ำไปโดนใบถัดไป
	const installments = ref(1);
	const picks = ref({}); // จองกะ: {ชื่อใบ: วันหยุดที่หัวหน้าเลือกให้} เฉพาะที่ต่างจากที่ขอ
	let timer;
	watch(
		() => item.value?.key,
		(key, before) => {
			installments.value = Number(item.value?.row.installments) || 1;
			picks.value = {};
			if (!key) return;
			load_detail(item.value);
			if (!before) return;
			guarded.value = true;
			clearTimeout(timer);
			timer = setTimeout(() => (guarded.value = false), GUARD_MS);
		},
		{ immediate: true }
	);
	onBeforeUnmount(() => clearTimeout(timer));

	const config = computed(() => KINDS[item.value?.kind]);
	// เบิกคนงานเกินวงเงิน: อนุมัติได้แต่ต้องมีเหตุผล (labour.review_advance ตรวจซ้ำ)
	const over_limit = computed(() => {
		const row = item.value?.row;
		return item.value?.kind === "labour_advance" && !!row.limit && Number(row.amount) > Number(row.limit.limit);
	});
	const words = computed(() => ({
		approve: item.value?.row.needs_executive ? "อนุมัติ ส่งผู้บริหาร" : item.value?.kind === "dayoff" ? "อนุมัติทั้งทีม" : config.value?.do || "อนุมัติ",
		reject: config.value?.back || "ไม่อนุมัติ",
	}));

	// mode = approve / reject / decline (ใบขอซื้อ: ไม่อนุมัติแบบปิดเลย) คืน true = สำเร็จ
	async function run(mode, reason = "") {
		if (busy.value || guarded.value) return false;
		const { kind, row, key } = item.value;
		const c = config.value;
		const approve = mode === "approve";
		// ถามยืนยันทุกชนิดก่อนอนุมัติ (ผู้ใช้ขอ 2026-12-25) ไม่อนุมัติ/ส่งกลับ = หน้าต่างใส่เหตุผลเป็นการยืนยันอยู่แล้ว
		if (approve && !reason && !(await ask([item.value.who, item.value.head || row.name].filter(Boolean).join(" · "), { title: `${c.do || "อนุมัติ"}${c.label}?`, note: [item.value.amount && `${money(item.value.amount)} บาท`, row.needs_executive && "แล้วส่งต่อให้ผู้บริหารอนุมัติ", kind === "dayoff" && `จะเป็น${work_counts(decided(row.people, picks.value))}`].filter(Boolean).join(" · "), ok: c.do || "อนุมัติ" }))) return false;
		busy.value = true;
		try {
			let result;
			if (c.flow) await post(`consbiz.doc_approval.${mode}`, { kind, name: row.name, ...(approve ? {} : { reason }) });
			else {
				const args = kind === "dayoff" ? { name: row.name, items: review_items(row.people, picks.value) } : { name: row.name, approve: approve ? 1 : 0, [c.reason]: reason };
				if (kind === "advance" && row.advance_type === "Salary Advance") args.installments = installments.value;
				result = await post(c.method, args);
			}
			toast(result === "Pending Executive" ? "อนุมัติแล้ว ส่งต่อผู้บริหาร" : approve ? `${c.do || "อนุมัติ"}แล้ว` : mode === "reject" && c.flow ? "ส่งกลับแล้ว" : "บันทึกไม่อนุมัติแล้ว", "success");
			done({ kind, name: row.name, key, approve });
			return true;
		} catch (error) {
			show_error(error);
			return false;
		} finally {
			busy.value = false;
		}
	}
	return reactive({ item, busy, guarded, installments, picks, over_limit, words, config, detail: computed(() => detail_of(item.value)), run });
}
