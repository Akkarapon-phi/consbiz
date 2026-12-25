// เอาหน้าโหลด (templates/includes/splash/splash.html) ออกหลังแอพขึ้นแล้ว เรียกต่อจาก app.mount ของทุก bundle
// รอให้ภาพเปิดแอพเล่นจบก่อน (ราว 1.3 วินาที เฉพาะครั้งแรกที่เปิด แอพโหลดข้อมูลข้างใต้ไปพร้อมกัน) ภาพนิ่งไม่ต้องรอ
const MAX_WAIT = 1500;

export async function hide_splash() {
	const el = document.getElementById("boot-splash");
	if (!el) return;
	const intro = (el.getAnimations?.({ subtree: true }) || []).filter((a) => Number.isFinite(a.effect.getComputedTiming().endTime));
	// แท็บที่อยู่เบื้องหลังภาพไม่เดิน จึงมีเวลาสูงสุดกันค้าง
	await Promise.race([Promise.allSettled(intro.map((a) => a.finished)), new Promise((done) => setTimeout(done, MAX_WAIT))]);
	el.classList.add("is-done");
	setTimeout(() => el.remove(), 400);
}
