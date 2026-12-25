// Self Service (/conserp/self) และแอพพนักงาน (/staff, PWA แยก: shared/staff.js) โหลดจาก consbiz/www/self.html งานของพนักงานแต่ละคน (มือถือเป็นหลัก)
// โครงแอป/ตัวช่วย/component กลางอยู่ public/js/shared/ ที่นี่ตั้งค่าเฉพาะของ Self Service
// ลงเวลา / ลา / สลิป (API consbiz/self_service.py) ไม่ผูกโครงการ: โครงการที่ประจำมาจาก Employee.custom_project
import { createApp } from "vue";
import { configure } from "../shared/app.js";
import AppShell from "../shared/AppShell.vue";
import { hide_splash } from "../shared/splash.js";
import { BASE, STAFF } from "../shared/staff.js";
import { ROUTES as TODO_ROUTES, SECTIONS as TODO_SECTIONS } from "../site_app/sections.js";
import TODO_VIEWS from "../site_app/views/todo/views.js";
import { PARENT_TAB, ROUTES, SECTIONS } from "./sections.js";
import VIEWS from "./views.js";

// แอพพนักงานมีหมวดงานที่มอบหมายด้วย (boot ส่ง "todo" ให้เฉพาะ /staff) เปิดจาก Self Service ใน ConsERP = ลิงก์ไปหมวดงานของ ConsERP
const todo = STAFF
	? { section: { todo: TODO_SECTIONS.todo }, routes: Object.fromEntries(Object.entries(TODO_ROUTES).filter(([, r]) => r.section === "todo")), views: TODO_VIEWS, api: { todo: () => ["consbiz.project_todo.get_summary", {}] } }
	: {};

configure({
	key: "self",
	base: BASE,
	storage: "consbiz.self",
	title: "Self Service",
	sections: { ...SECTIONS, ...todo.section },
	routes: { ...ROUTES, ...todo.routes },
	views: { ...VIEWS, ...todo.views },
	parent_tab: PARENT_TAB,
	section_apps: STAFF ? { todo: "site" } : {},
	fallback: "self",
	summary_api: {
		self: () => ["consbiz.self_service.get_summary", {}],
		...todo.api,
	},
	// ไม่ใช้โครงการ และไม่มีตัวเลือกบริษัท (boot ไม่ส่ง companies)
	no_project: true,
	project_key: "consbiz.self.project",
});

const app = createApp(AppShell);
app.config.errorHandler = (error) => {
	// ไม่ให้หน้าค้างขาวทั้งหน้าเมื่อ component ใดพัง
	console.error(error);
};
app.mount("#self-app");
hide_splash();
