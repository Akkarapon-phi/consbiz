import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { out } from './measure.mjs';

const index = process.argv.indexOf('--base');
if (index < 0 || !process.argv[index + 1]) throw new Error('Usage: shots.mjs --base <site URL>');
const base = new URL(process.argv[index + 1]);
if (!['http:', 'https:'].includes(base.protocol) || base.username || base.password || base.pathname !== '/' || base.search || base.hash) throw new Error('--base must be an HTTP(S) origin without credentials or a path');
const user = process.env.UI_AUDIT_USER, password = process.env.UI_AUDIT_PASSWORD;
if (!user || !password) throw new Error('Set UI_AUDIT_USER and UI_AUDIT_PASSWORD in the environment');
const require = createRequire(import.meta.url);
let playwright;
try { playwright = require('playwright'); }
catch { playwright = createRequire(path.join(execFileSync('npm', ['root', '-g'], {encoding: 'utf8'}).trim(), 'package.json'))('playwright'); }
const { routes } = JSON.parse(fs.readFileSync(path.join(out, 'inventory.json'), 'utf8'));
const widths = [390, 820, 1440], shots = [], skipped = [], errors = [];
const browser = await playwright.chromium.launch();
try {
  const context = await browser.newContext({deviceScaleFactor: 1});
  try {
    const response = await context.request.post(new URL('/api/method/login', base).href, {form: {usr: user, pwd: password}});
    if (!response.ok()) throw new Error(`Login failed (HTTP ${response.status()})`);
    const result = await response.json();
    if (result.message !== 'Logged In') throw new Error('Login was not accepted');
    const page = await context.newPage();
    for (const route of routes) {
      if (route.needs_document) { skipped.push(`${route.app} ${route.path}: requires document parameters (${route.params.join(', ')})`); continue; }
      for (const width of widths) {
        const relative = path.join('shots', route.app, `${route.view}-${width}.png`);
        try {
          await page.setViewportSize({width, height: 900});
          const result = await page.goto(new URL(route.path, base).href, {waitUntil: 'networkidle', timeout: 30000});
          if (!result || !result.ok() || new URL(page.url()).pathname !== route.path) throw new Error('Navigation failed or redirected');
          fs.mkdirSync(path.dirname(path.join(out, relative)), {recursive: true});
          await page.screenshot({path: path.join(out, relative), fullPage: true});
          shots.push({route, width, relative});
        } catch (err) { errors.push(`${route.app} ${route.path} ${width}: ${err.message.split('\n')[0]}`); }
      }
    }
  } finally { await context.close(); }
} finally { await browser.close(); }
fs.mkdirSync(path.join(out, 'contact'), {recursive: true});
const escape = s => String(s).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
for (const pattern of ['List', 'Doc form', 'Dashboard', 'Board', 'Other']) for (const width of widths) {
  const cards = shots.filter(s => s.route.pattern === pattern && s.width === width).map(s => `<figure><img loading="lazy" src="../${escape(s.relative.replaceAll(path.sep, '/'))}" alt=""><figcaption>${escape(s.route.app)}: ${escape(s.route.path)}</figcaption></figure>`).join('\n');
  const html = `<!doctype html><html lang="en"><meta charset="utf-8"><title>${escape(pattern)} ${width}</title><style>body{font:14px sans-serif;margin:24px}main{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:16px}figure{margin:0;border:1px solid #bbb;padding:8px}img{width:100%;height:320px;object-fit:contain;object-position:top}figcaption{overflow-wrap:anywhere}</style><h1>${escape(pattern)} — ${width}px</h1><main>${cards}</main></html>`;
  fs.writeFileSync(path.join(out, 'contact', `${pattern.toLowerCase().replaceAll(' ', '-')}-${width}.html`), html);
}
fs.writeFileSync(path.join(out, 'shots-report.txt'), `Skipped routes:\n${skipped.join('\n') || '(none)'}\n\nFailures:\n${errors.join('\n') || '(none)'}\n`);
console.log(`Saved ${shots.length} screenshots; skipped ${skipped.length} routes; ${errors.length} failures. See out/shots-report.txt.`);
if (errors.length) process.exitCode = 1;
