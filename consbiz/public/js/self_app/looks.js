// หน้าที่มี 2 หน้าตา: แบบเดิม/จอใหญ่ กับมือถือแบบใหม่ (lab_on) หมุนจอหรือสลับสวิตช์แล้วเปลี่ยนทันที
import { h } from "vue";
import { state } from "../shared/api.js";
import { lab_on } from "../shared/mobile/lab.js";

export const looks = (Old, New) => ({ name: "Looks", render: () => h(lab_on.value ? New : Old) });
// view เดียวหลายหน้าตาม params ใน URL (เลือกครั้งเดียวตอนเปิด: ระหว่างเปลี่ยนหน้า params เป็นของหน้าใหม่แล้ว)
export const by_params = (pick) => ({
	name: "ByParams",
	setup() {
		const Page = pick(state.route.params);
		return () => h(Page);
	},
});
