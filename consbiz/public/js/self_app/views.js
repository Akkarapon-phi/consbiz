// หน้า (view) ของ Self Service → component (ชื่อตรงกับ ROUTES ใน sections.js)
import { by_params, looks } from "../shared/mobile/looks.js";
import Checkin from "./views/Checkin.vue";
import Leave from "./views/Leave.vue";
import Pay from "./views/Pay.vue";
import DayOff from "./views/DayOff.vue";
import Advances from "./views/Advances.vue";
import StaffAdvance from "./mobile/StaffAdvance.vue";
import StaffBills from "./mobile/StaffBills.vue";
import StaffCalendar from "./mobile/StaffCalendar.vue";
import StaffClock from "./mobile/StaffClock.vue";
import StaffDayOff from "./mobile/StaffDayOff.vue";
import StaffDoc from "./mobile/StaffDoc.vue";
import StaffHome from "./mobile/StaffHome.vue";
import StaffLeave from "./mobile/StaffLeave.vue";
import StaffMe from "./mobile/StaffMe.vue";
import StaffMoney from "./mobile/StaffMoney.vue";
import StaffPay from "./mobile/StaffPay.vue";
import StaffRequests from "./mobile/StaffRequests.vue";

// ขอลา: ฟอร์ม หรือใบที่ส่งแล้ว / เบิกเงิน: หน้ารวม ฟอร์มขอเบิก ฟอร์มบิล หรือใบที่ส่งแล้ว
const leave_page = by_params(({ action }) => (action && action !== "new" ? StaffDoc : StaffLeave));
const MONEY = { "Salary Advance": StaffAdvance, "Expense Advance": StaffAdvance, reimburse: StaffBills, clear: StaffBills, advance: StaffDoc, claim: StaffDoc };
const money_page = by_params(({ action }) => MONEY[action] || StaffMoney);

export default {
	checkin: looks(Checkin, StaffHome),
	leave: looks(Leave, leave_page),
	pay: looks(Pay, StaffPay),
	// URL เดิม /self/slips
	slips: looks(Pay, StaffPay),
	dayoff: looks(DayOff, StaffDayOff),
	advances: looks(Advances, money_page),
	"self-calendar": looks(Checkin, StaffCalendar),
	"self-requests": looks(Checkin, StaffRequests),
	"self-me": looks(Checkin, StaffMe),
	"self-clock": looks(Checkin, StaffClock),
};
