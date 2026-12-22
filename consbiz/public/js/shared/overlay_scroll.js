// scrollbar แบบลอยทับเนื้อหา ใช้ทั้งแอป (จอใช้เมาส์; จอสัมผัสใช้ของระบบซึ่งลอยอยู่แล้ว)
// แถบของเบราว์เซอร์ถูกซ่อนใน styles/02-base.css จึงไม่กินพื้นที่และไม่ดันเนื้อหาเมื่อโผล่/หาย
// โผล่เมื่อเลื่อน เมาส์เข้ากล่องที่เลื่อนได้ หรืออยู่ชิดขอบ แล้วซ่อนเอง ลากได้
const HIDE_MS = 900;
const EDGE = 20; // ระยะจากขอบที่ถือว่าจะจับแถบ
const PAD = 3;
const MIN_THUMB = 32;
const MIN_BOX = 80; // กล่องเตี้ย/แคบกว่านี้ (แถวแท็บ เครื่องมือ) ไม่แสดงแถบ

const page = () => document.scrollingElement || document.documentElement;

const AXES = {
	y: { pos: "scrollTop", full: "scrollHeight", view: "clientHeight", overflow: "overflowY", point: "clientY" },
	x: { pos: "scrollLeft", full: "scrollWidth", view: "clientWidth", overflow: "overflowX", point: "clientX" },
};

function scrollable(el, axis) {
	const a = AXES[axis];
	if (el[a.full] <= el[a.view] + 1) return false;
	// หน้าถูกล็อกขณะเปิด sheet (body overflow: hidden)
	if (el === page())
		return ![el, document.body].some((e) => ["hidden", "clip"].includes(getComputedStyle(e)[a.overflow]));
	return (
		["auto", "scroll"].includes(getComputedStyle(el)[a.overflow]) &&
		el.clientHeight >= MIN_BOX &&
		el.clientWidth >= MIN_BOX
	);
}

function find(target, axis) {
	for (let el = target; el instanceof Element; el = el.parentElement)
		if (el !== document.body && el !== page() && scrollable(el, axis)) return el;
	return scrollable(page(), axis) ? page() : null;
}

// กรอบของกล่องเฉพาะส่วนที่อยู่ในจอ (ตารางยาวเลยจอ = แถบแนวนอนยังอยู่ล่างจอ)
function frame(el) {
	if (el === page()) {
		const bar = document.querySelector(".ss-topbar")?.getBoundingClientRect();
		return { left: 0, right: innerWidth, top: Math.max(0, bar?.bottom || 0), bottom: innerHeight };
	}
	const r = el.getBoundingClientRect();
	return {
		left: Math.max(0, r.left),
		right: Math.min(innerWidth, r.right),
		top: Math.max(0, r.top),
		bottom: Math.min(innerHeight, r.bottom),
	};
}

function create_bar(axis) {
	const a = AXES[axis];
	const thumb = document.createElement("div");
	thumb.className = `ss-sbar ss-sbar--${axis}`;
	thumb.setAttribute("aria-hidden", "true");
	document.body.append(thumb);

	let el = null;
	let timer = null;
	let drag = null;
	let travel = 1;

	function draw() {
		if (!el?.isConnected || !scrollable(el, axis)) return hide();
		const f = frame(el);
		const start = axis === "y" ? f.top : f.left;
		const track = (axis === "y" ? f.bottom - f.top : f.right - f.left) - PAD * 2;
		if (track < MIN_THUMB) return hide();
		const size = Math.max(MIN_THUMB, (track * el[a.view]) / el[a.full]);
		travel = Math.max(1, track - size);
		const at = start + PAD + (travel * el[a.pos]) / (el[a.full] - el[a.view]);
		if (axis === "y") Object.assign(thumb.style, { top: `${at}px`, height: `${size}px`, left: `${f.right - 11}px` });
		else Object.assign(thumb.style, { left: `${at}px`, width: `${size}px`, top: `${f.bottom - 11}px` });
		return true;
	}
	function hide() {
		clearTimeout(timer);
		if (!drag) thumb.classList.remove("is-on");
	}
	function show(target) {
		if (drag) return;
		el = target;
		if (!el || !draw()) return hide();
		thumb.classList.add("is-on");
		clearTimeout(timer);
		timer = setTimeout(() => (thumb.matches(":hover") ? show(el) : hide()), HIDE_MS);
	}
	return {
		thumb,
		show,
		get el() {
			return el;
		},
		near(target, event) {
			const f = frame(target);
			return axis === "y" ? f.right - event.clientX <= EDGE : f.bottom - event.clientY <= EDGE;
		},
		start(event) {
			drag = { id: event.pointerId, at: event[a.point], from: el[a.pos] };
			clearTimeout(timer);
			thumb.classList.add("is-drag");
			thumb.setPointerCapture(event.pointerId);
		},
		move(event) {
			if (drag?.id !== event.pointerId) return;
			el[a.pos] = drag.from + ((event[a.point] - drag.at) * (el[a.full] - el[a.view])) / travel;
			draw();
		},
		end(event) {
			if (drag?.id !== event.pointerId) return;
			drag = null;
			thumb.classList.remove("is-drag");
			show(el);
		},
		remove() {
			clearTimeout(timer);
			thumb.remove();
		},
	};
}

export function install_overlay_scroll() {
	if (!window.matchMedia("(hover: hover) and (pointer: fine)").matches) return () => {};
	const bars = { y: create_bar("y"), x: create_bar("x") };
	const off = new AbortController();
	const on = (type, fn, options = {}) => window.addEventListener(type, fn, { ...options, signal: off.signal });
	const last = { y: null, x: null };
	const seen = new WeakMap(); // ตำแหน่งล่าสุดของแต่ละกล่อง: แสดงเฉพาะแกนที่เลื่อนจริง

	on(
		"scroll",
		(event) => {
			const el = event.target === document ? page() : event.target;
			const before = seen.get(el) || { x: 0, y: 0 };
			const now = { x: el.scrollLeft, y: el.scrollTop };
			seen.set(el, now);
			for (const axis of ["y", "x"]) if (now[axis] !== before[axis] && scrollable(el, axis)) bars[axis].show(el);
		},
		{ capture: true, passive: true }
	);

	let frame_id = 0;
	on(
		"pointermove",
		(event) => {
			if (frame_id || event.buttons) return;
			frame_id = requestAnimationFrame(() => {
				frame_id = 0;
				if (event.target.closest?.(".ss-sbar")) return;
				for (const axis of ["y", "x"]) {
					const el = find(event.target, axis);
					if (el && (el !== last[axis] || bars[axis].near(el, event))) bars[axis].show(el);
					last[axis] = el;
				}
			});
		},
		{ passive: true }
	);

	// ลากแถบ: ไม่ให้เมนู/กล่องลอยนับเป็น "กดข้างนอก" และไม่ให้ช่องที่พิมพ์อยู่เสียโฟกัส
	const bar_of = (event) => Object.values(bars).find((b) => b.thumb === event.target);
	const grab = (event) => {
		const bar = bar_of(event);
		if (!bar) return;
		event.preventDefault();
		event.stopImmediatePropagation();
		if (event.type === "pointerdown" && event.button === 0 && bar.el) bar.start(event);
	};
	on("pointerdown", grab, { capture: true });
	on("mousedown", grab, { capture: true });
	for (const bar of Object.values(bars)) {
		bar.thumb.addEventListener("pointermove", bar.move);
		bar.thumb.addEventListener("pointerup", bar.end);
		bar.thumb.addEventListener("pointercancel", bar.end);
	}

	return () => {
		off.abort();
		cancelAnimationFrame(frame_id);
		Object.values(bars).forEach((bar) => bar.remove());
	};
}
