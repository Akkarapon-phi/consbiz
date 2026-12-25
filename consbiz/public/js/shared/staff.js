// แอพพนักงาน (/staff, PWA แยกจาก ConsERP ตกลง 2026-12-25): bundle และหน้าเดียวกับ /conserp/self (self_app) ต่างที่ base ของ URL
// ไอคอน และเมนู: ในแอพพนักงานไม่มี ☰ และใช้หน้าตามือถือแบบใหม่เสมอ (ไม่ต้องเปิดสวิตช์)
export const STAFF = /^\/staff(\/|$)/.test(window.location.pathname);
export const BASE = STAFF ? "/staff" : "/conserp";
export const LOGIN_URL = `${BASE}/login`;
// หน้าติดตั้งแอพพนักงาน (www/staff_install.html) เปิดนอก ConsERP เพราะเบราว์เซอร์ติดตั้งแอพตามหน้าที่เปิดอยู่
export const STAFF_INSTALL = "/staff/install";
export const APP_NAME = STAFF ? "ConsERP พนักงาน" : "ConsERP";
export const STAFF_ICON = "/assets/consbiz/site_app/hrms.svg";
export const APP_ICON = STAFF ? STAFF_ICON : "/assets/consbiz/site_app/erp.svg";
