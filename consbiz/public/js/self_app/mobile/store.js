// ข้อมูลลาและเบิกเงินของตัวเอง ใช้ร่วมกันในแอพพนักงาน (คำขอ ขอลา เบิกเงิน รายละเอียดใบ): กลับมาหน้าเดิมเห็นของเดิมทันทีแล้วโหลดใหม่ทับ
import { reactive } from "vue";
import { call } from "../../shared/api.js";
import { days_text } from "../attendance.js";

export const store = reactive({ leave: null, money: null });

export async function load_leave() {
	store.leave = await call("consbiz.self_service.get_leave_data");
}
export async function load_money() {
	store.money = await call("consbiz.self_advance.get_advance_data");
}

export const approver_text = () => {
	const d = store.leave;
	if (!d) return "";
	if (d.leave_approver_name) return `${d.leave_approver_name} เป็นผู้อนุมัติ`;
	return d.approver_count ? `ผู้อนุมัติ ${d.approver_count} คน คนใดคนหนึ่งอนุมัติ` : "ยังไม่มีผู้อนุมัติการลา ติดต่อฝ่ายบุคคล";
};
export const LEAVE_STATUS = {
	Open: { label: "รออนุมัติ", tone: "amber" },
	Approved: { label: "อนุมัติ", tone: "green" },
	Rejected: { label: "ไม่อนุมัติ", tone: "rose" },
	Cancelled: { label: "ยกเลิก", tone: "gray" },
};
export const days_label = (n) => `${days_text(n)} วัน`;
