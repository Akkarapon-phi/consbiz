import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
export const out = path.join(root, 'scripts/ui_audit/out');
export const metrics = ['style_blocks', 'inline_style', 'hex_colors', 'px_font_size', 'raw_tables', 'ListHead', 'FormHead', 'DataTable', 'Empty', 'KpiCard', 'PagedList'];
const count = (s, re) => [...s.matchAll(re)].length;
export function measureVue(s) {
  const template = (s.match(/<template\b[^>]*>([\s\S]*)<\/template>/i) || [])[1] || s;
  const result = {
    style_blocks: count(s, /<style\b[^>]*>/gi),
    inline_style: count(template, /(?:\s|^)(?:style|:style|v-bind:style)\s*=/gi),
    hex_colors: count(s, /#[\da-f]{3,8}\b/gi),
    px_font_size: count(s, /(?:font-size\s*:\s*[^;"'{}]*?\b\d+(?:\.\d+)?px\b|fontSize\s*:\s*["']\d+(?:\.\d+)?px)/gi),
    raw_tables: count(template, /<table\b/gi),
  };
  for (const name of metrics.slice(5)) {
    const kebab = name.replace(/[A-Z]/g, (c, i) => `${i ? '-' : ''}${c.toLowerCase()}`);
    result[name] = count(template, new RegExp(`<\\s*(?:${name}|${kebab})(?=[\\s/>])`, 'gi'));
  }
  return result;
}
const LEGACY_DIRS = new Set(['construction_management', 'project_dashboard']);
function walk(dir) {
  return fs.readdirSync(dir, {withFileTypes: true}).flatMap(e => {
    if (e.isDirectory()) return LEGACY_DIRS.has(e.name) ? [] : walk(path.join(dir, e.name));
    return e.name.endsWith('.vue') ? [path.join(dir, e.name)] : [];
  });
}
export function collect() {
  const files = {};
  for (const f of walk(path.join(root, 'consbiz/public/js')).sort()) files[path.relative(root, f)] = measureVue(fs.readFileSync(f, 'utf8'));
  const totals = Object.fromEntries(metrics.map(k => [k, Object.values(files).reduce((n, v) => n + v[k], 0)]));
  const stylesDir = path.join(root, 'consbiz/public/js/shared/styles');
  const cssFiles = fs.existsSync(stylesDir)
    ? fs.readdirSync(stylesDir).filter(f => f.endsWith('.css')).sort().map(f => path.join(stylesDir, f))
    : [path.join(root, 'consbiz/public/js/shared/style.css')];
  const css = cssFiles.map(f => fs.readFileSync(f, 'utf8')).join('\n').replace(/\/\*[\s\S]*?\*\//g, '');
  const values = Object.fromEntries(['padding', 'margin', 'gap', 'font-size', 'border-radius', 'color/background hex'].map(k => [k, {}]));
  for (const m of css.matchAll(/(?:^|[;{])\s*([\w-]+)\s*:\s*([^;{}]+)(?=[;}])/g)) {
    const prop = m[1].toLowerCase(), value = m[2].trim();
    const key = /^(padding|margin)(?:-(?:top|right|bottom|left|inline|block|inline-start|inline-end|block-start|block-end))?$/.test(prop) ? prop.split('-')[0] : /^(?:gap|row-gap|column-gap)$/.test(prop) ? 'gap' : ['font-size', 'border-radius'].includes(prop) ? prop : null;
    if (key) values[key][value] = (values[key][value] || 0) + 1;
    if (/^(?:color|background|background-color)$/.test(prop)) for (const h of value.match(/#[\da-f]{3,8}\b/gi) || []) { const hex = h.toLowerCase(); values['color/background hex'][hex] = (values['color/background hex'][hex] || 0) + 1; }
  }
  const css_values = Object.fromEntries(Object.entries(values).map(([k, v]) => [k, Object.entries(v).sort(([a],[b]) => a.localeCompare(b)).map(([value, occurrences]) => ({value, occurrences, non_variable: !/var\(\s*--/.test(value)}))]));
  return { totals, files, css_values };
}
export function writeMeasure(data) {
  fs.mkdirSync(out, {recursive: true});
  fs.writeFileSync(path.join(out, 'measure.json'), JSON.stringify(data, null, 2) + '\n');
  const score = v => metrics.slice(0, 5).reduce((n, k) => n + v[k], 0);
  let md = '# UI measurements\n\nCounts are lexical indicators, not judgments; worst-first score is the sum of the first five metrics. Component counts are informational.\n\n## Totals\n\n| Metric | Count |\n| --- | ---: |\n' + metrics.map(k => `| ${k} | ${data.totals[k]} |`).join('\n');
  md += '\n\n## Files (worst first)\n\n| File | Score | ' + metrics.join(' | ') + ' |\n| --- | ---: | ' + metrics.map(() => '---:').join(' | ') + ' |\n';
  md += Object.entries(data.files).sort((a,b) => score(b[1])-score(a[1]) || a[0].localeCompare(b[0])).map(([f,v]) => `| ${f} | ${score(v)} | ${metrics.map(k => v[k]).join(' | ')} |`).join('\n');
  md += '\n\n## Shared CSS values\n';
  for (const [key, rows] of Object.entries(data.css_values)) { md += `\n### ${key}\n\n| Value | Count | No var(--…) |\n| --- | ---: | --- |\n` + rows.map(r => `| ${r.value.replaceAll('|','\\|')} | ${r.occurrences} | ${r.non_variable ? 'yes' : 'no'} |`).join('\n') + '\n'; }
  fs.writeFileSync(path.join(out, 'measure.md'), md + '\n');
}
if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const data = collect(); writeMeasure(data);
  if (process.argv.includes('--check')) {
    const baseline = JSON.parse(fs.readFileSync(path.join(root, 'scripts/ui_audit/baseline.json'), 'utf8'));
    // Only problem indicators ratchet; component counts should be free to grow as pages migrate.
    const increases = metrics.slice(0, 5).filter(k => !(k in baseline.totals) || data.totals[k] > baseline.totals[k]);
    if (increases.length) { console.error('Ratchet increased:', increases.map(k => `${k}: ${baseline.totals[k]} → ${data.totals[k]}`).join(', ')); process.exitCode = 1; }
    else console.log('UI audit totals pass baseline.');
  } else console.log(`Measured ${Object.keys(data.files).length} Vue files.`);
}
