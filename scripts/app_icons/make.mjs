// สร้างไอคอน PNG ของสองแอพจากต้นฉบับ consbiz/public/site_app/erp.svg และ hrms.svg
// ใช้: NODE_PATH=<ที่มี playwright-core> CHROME=<path ของ chrome> node scripts/app_icons/make.mjs
// เปลี่ยนภาพแล้วต้องเปลี่ยน VERSION (ชื่อไฟล์ใหม่) เพราะ Chrome จำไอคอนตาม URL แล้วแก้ชื่อในที่ที่อ้างถึง
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const { chromium } = createRequire(import.meta.url)("playwright-core");
const DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../consbiz/public/site_app");
const VERSION = "v2";
// safe = ย่อภาพให้อยู่ในวงกลม 80% ที่ Android ไม่ตัด, front = ชิ้นหน้าที่ต้องมีขอบเว้นใน badge สีเดียว
const APPS = {
	erp: { safe: 0.72, front: [5, 6] },
	hrms: { safe: 0.8, front: [4] },
};

const browser = await chromium.launch({ executablePath: process.env.CHROME });
const page = await browser.newPage();
async function shot(svg, size, file) {
	await page.setViewportSize({ width: size, height: size });
	await page.setContent(`<style>*{margin:0}svg{display:block;width:${size}px;height:${size}px}</style>${svg}`);
	await page.screenshot({ path: path.join(DIR, file), omitBackground: true });
}

for (const [key, { safe, front }] of Object.entries(APPS)) {
	const svg = fs.readFileSync(path.join(DIR, `${key}.svg`), "utf8").trim();
	const [, head, rect, art] = svg.match(/^(<svg.*?<\/defs>)(<rect[^>]*\/>)(.*)<\/svg>$/s);
	const full = rect.replace(' rx="18"', "");
	for (const size of [192, 512]) await shot(svg, size, `${key}-${VERSION}-${size}.png`);
	// iPhone ตัดมุมเอง มุมโปร่งใสจะกลายเป็นสีดำ จึงใช้พื้นเต็ม
	await shot(`${head}${full}${art}</svg>`, 180, `${key}-${VERSION}-apple.png`);
	const move = (100 * (1 - safe)) / 2;
	await shot(`${head}${full}<g transform="translate(${move} ${move}) scale(${safe})">${art}</g></svg>`, 512, `${key}-${VERSION}-maskable.png`);

	// badge บนแถบสถานะ Android ใช้แค่รูปร่าง (alpha): ภาพขาวล้วน เว้นร่องรอบชิ้นหน้าให้เห็นเป็นชิ้น
	const white = art.replace(/fill="url\(#[^"]*\)"/g, 'fill="#fff"');
	let n = 0;
	const parts = white.replace(/<(path|circle)\b[^>]*\/>/g, (el) => {
		n += 1;
		if (n !== front[0]) return front.includes(n) ? "" : el;
		return `${el.replace("/>", ' stroke="#000" stroke-width="7" class="cut"/>')}${el}`;
	});
	await page.setViewportSize({ width: 96, height: 96 });
	await page.setContent(`<style>*{margin:0}</style><canvas width="96" height="96"></canvas>`);
	const mono = `<svg xmlns="http://www.w3.org/2000/svg" width="96" height="96" viewBox="0 0 100 100">${head.match(/<clipPath.*<\/clipPath>/s)[0]}<rect width="100" height="100"/>${parts}</svg>`;
	// ความสว่าง → alpha: ขาว = ทึบ ดำ (พื้นและร่อง) = โปร่งใส
	const url = await page.evaluate(async (src) => {
		const img = new Image();
		img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(src);
		await img.decode();
		const canvas = document.querySelector("canvas");
		const ctx = canvas.getContext("2d");
		ctx.drawImage(img, 0, 0, 96, 96);
		const data = ctx.getImageData(0, 0, 96, 96);
		for (let i = 0; i < data.data.length; i += 4) {
			data.data[i + 3] = data.data[i];
			data.data[i] = data.data[i + 1] = data.data[i + 2] = 255;
		}
		ctx.putImageData(data, 0, 0);
		return canvas.toDataURL("image/png");
	}, mono);
	fs.writeFileSync(path.join(DIR, `${key}-${VERSION}-badge.png`), Buffer.from(url.split(",")[1], "base64"));
}
await browser.close();
