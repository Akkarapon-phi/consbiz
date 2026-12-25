// หน้าที่มี 2 หน้าตา: แบบเดิม/จอใหญ่ กับมือถือแบบใหม่ (lab_on) หมุนจอหรือสลับสวิตช์แล้วเปลี่ยนทันที
import { h } from "vue";
import { lab_on } from "../shared/mobile/lab.js";

export const looks = (Old, New) => ({ name: "Looks", render: () => h(lab_on.value ? New : Old) });
