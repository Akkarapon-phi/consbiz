import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { out } from './measure.mjs';

const index = process.argv.indexOf('--base');
if (index < 0 || !process.argv[index + 1]) throw new Error('Usage: check_overflow.mjs --base <site URL>');
const base = new URL(process.argv[index + 1]);
if (!['http:', 'https:'].includes(base.protocol) || base.username || base.password || base.pathname !== '/' || base.search || base.hash) throw new Error('--base must be an HTTP(S) origin without credentials or a path');
const user = process.env.UI_AUDIT_USER, password = process.env.UI_AUDIT_PASSWORD;
if (!user || !password) throw new Error('Set UI_AUDIT_USER and UI_AUDIT_PASSWORD in the environment');
const require = createRequire(import.meta.url);
let playwright;
try { playwright = require('playwright'); }
catch { playwright = createRequire(path.join(execFileSync('npm', ['root', '-g'], {encoding: 'utf8'}).trim(), 'package.json'))('playwright'); }
const { routes } = JSON.parse(fs.readFileSync(path.join(out, 'inventory.json'), 'utf8'));
const viewports = [{width: 360, height: 780}, {width: 390, height: 844}];
const MAX_PER_ROUTE = 30;
const overflowFindings = [], inputFindings = [], skipped = [], errors = [], summary = [];

// Runs in the page. Returns only tag/class names and numbers, never text content.
function scanPage(maxPerRoute) {
	const vw = window.innerWidth;
	const isHiddenFixed = el => {
		for (let e = el; e && e !== document.documentElement; e = e.parentElement) {
			const cs = getComputedStyle(e);
			if (cs.position !== 'fixed') continue;
			const r = e.getBoundingClientRect();
			if (cs.visibility === 'hidden' || r.left >= vw - 1 || r.right <= 1) return true;
		}
		return false;
	};
	const inScrollArea = el => {
		for (let e = el.parentElement; e && e !== document.body; e = e.parentElement) {
			const ox = getComputedStyle(e).overflowX;
			if (ox === 'auto' || ox === 'scroll') return true;
		}
		return false;
	};
	const describe = el => {
		const cls = typeof el.className === 'string' ? el.className.trim().split(/\s+/).filter(Boolean).slice(0, 3).join('.') : '';
		return el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (cls ? '.' + cls : '');
	};
	const overflow = [];
	let overflowTotal = 0;
	for (const el of document.body.querySelectorAll('*')) {
		if (el.getClientRects().length === 0) continue;
		const cs = getComputedStyle(el);
		if (cs.display === 'none' || cs.visibility === 'hidden') continue;
		const r = el.getBoundingClientRect();
		if (r.right <= vw + 1) continue;
		if (inScrollArea(el) || isHiddenFixed(el)) continue;
		overflowTotal++;
		if (overflow.length < maxPerRoute) overflow.push({name: describe(el), right: Math.round(r.right), width: Math.round(r.width)});
	}
	const inputs = [];
	for (const el of document.querySelectorAll('input:not([type=hidden]), textarea, select')) {
		if (el.getClientRects().length === 0 || isHiddenFixed(el)) continue;
		const size = parseFloat(getComputedStyle(el).fontSize);
		if (size < 16) inputs.push({name: describe(el), size});
	}
	return {vw, scrollWidth: document.documentElement.scrollWidth, overflow, overflowTotal, inputs};
}

const browser = await playwright.chromium.launch();
try {
	for (const viewport of viewports) {
		const label = `${viewport.width}x${viewport.height}`;
		const context = await browser.newContext({viewport, isMobile: true, hasTouch: true, deviceScaleFactor: 1});
		try {
			const response = await context.request.post(new URL('/api/method/login', base).href, {form: {usr: user, pwd: password}});
			if (!response.ok()) throw new Error(`Login failed (HTTP ${response.status()})`);
			const result = await response.json();
			if (result.message !== 'Logged In') throw new Error('Login was not accepted');
			const page = await context.newPage();
			for (const route of routes) {
				if (route.needs_document) { skipped.push(`${route.app} ${route.path}: requires document parameters (${route.params.join(', ')})`); continue; }
				try {
					const response = await page.goto(new URL(route.path, base).href, {waitUntil: 'networkidle', timeout: 30000});
					if (!response || !response.ok() || new URL(page.url()).pathname !== route.path) throw new Error('Navigation failed or redirected');
					await page.evaluate(() => document.fonts.ready);
					const scan = await page.evaluate(scanPage, MAX_PER_ROUTE);
					summary.push(`${label} ${route.app} ${route.path}: scrollWidth ${scan.scrollWidth} (viewport ${scan.vw}), ${scan.overflowTotal} overflowing element(s), ${scan.inputs.length} small input(s)`);
					for (const o of scan.overflow) overflowFindings.push(`${label} ${route.path} | ${o.name} right=${o.right}px width=${o.width}px (viewport ${scan.vw}px)`);
					if (scan.overflowTotal > scan.overflow.length) overflowFindings.push(`${label} ${route.path} | ... ${scan.overflowTotal - scan.overflow.length} more overflowing element(s) not listed`);
					for (const i of scan.inputs) inputFindings.push(`${label} ${route.path} | ${i.name} font-size=${i.size}px (< 16px)`);
				} catch (err) { errors.push(`${label} ${route.app} ${route.path}: ${err.message.split('\n')[0]}`); }
			}
		} finally { await context.close(); }
	}
} finally { await browser.close(); }

fs.mkdirSync(out, {recursive: true});
const report = [
	`Overflow check: ${overflowFindings.length} overflow finding(s), ${inputFindings.length} input font-size finding(s), ${errors.length} capture failure(s).`,
	'',
	'Overflowing elements (right edge > viewport width + 1px; excludes scroll areas and hidden offscreen fixed elements):',
	...(overflowFindings.length ? overflowFindings : ['(none)']),
	'',
	'Inputs, textareas and selects with computed font-size < 16px:',
	...(inputFindings.length ? inputFindings : ['(none)']),
	'',
	'Route summary:',
	...(summary.length ? summary : ['(none)']),
	'',
	'Skipped routes:',
	...(skipped.length ? skipped : ['(none)']),
	'',
	'Failures:',
	...(errors.length ? errors : ['(none)']),
	'',
].join('\n');
fs.writeFileSync(path.join(out, 'overflow-report.txt'), report);
console.log(`Checked ${routes.length - skipped.length} route(s) x ${viewports.length} viewport(s): ${overflowFindings.length} overflow, ${inputFindings.length} small-input, ${errors.length} failure(s). See out/overflow-report.txt.`);
if (overflowFindings.length || inputFindings.length || errors.length) process.exitCode = 1;
