// หน้า (view) ของ Self Service → component (ชื่อตรงกับ ROUTES ใน sections.js)
import { looks } from "./looks.js";
import Checkin from "./views/Checkin.vue";
import Leave from "./views/Leave.vue";
import Pay from "./views/Pay.vue";
import DayOff from "./views/DayOff.vue";
import Advances from "./views/Advances.vue";
import StaffCalendar from "./mobile/StaffCalendar.vue";
import StaffClock from "./mobile/StaffClock.vue";
import StaffHome from "./mobile/StaffHome.vue";
import StaffMe from "./mobile/StaffMe.vue";
import StaffRequests from "./mobile/StaffRequests.vue";

export default {
	checkin: looks(Checkin, StaffHome),
	leave: Leave,
	pay: Pay,
	// URL เดิม /self/slips
	slips: Pay,
	dayoff: DayOff,
	advances: Advances,
	"self-calendar": looks(Checkin, StaffCalendar),
	"self-requests": looks(Checkin, StaffRequests),
	"self-me": looks(Checkin, StaffMe),
	"self-clock": looks(Checkin, StaffClock),
};
