import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { collect, metrics, out, root, writeMeasure } from './measure.mjs';

const apps = ['site_app', 'office_app', 'self_app', 'contractor_app'];
const jsroot = path.join(root, 'consbiz/public/js');
const stub = new Proxy({}, {get: () => stub});
function registries(app, agreement = false) {
  const dir = path.join(jsroot, app);
  let sections = fs.readFileSync(path.join(dir, 'sections.js'), 'utf8')
    .replace(/^import .*?;\s*$/gm, '').replace(/export const /g, 'const ');
  const env = { MODULE_META: stub, boot: { can: {}, docs: {}, agreement }, scope_args: () => ({}), ACCOUNTING_INVOICES: {}, RETENTION_PAGES: {}, ACCOUNTING_PAGES: {} };
  const registry = vm.runInNewContext(`${sections}\n;({ ROUTES, SECTIONS, ${app === 'office_app' ? 'ACCOUNTING_PLACEHOLDERS' : ''} })`, env, {timeout: 1000});
  let views = fs.readFileSync(path.join(dir, 'views.js'), 'utf8');
  views = views.replace(/^import (\w+) from ["']([^"']+\.vue)["'];\s*$/gm, (_, name, file) => `const ${name} = ${JSON.stringify(path.relative(root, path.resolve(dir, file)))};`)
    .replace(/^import .*?;\s*$/gm, '').replace('export default', 'result =');
  const viewMap = vm.runInNewContext(`${views}\n;result`, { result: {}, boot: {agreement}, needs_project: x => x, ACCOUNTING_PLACEHOLDERS: registry.ACCOUNTING_PLACEHOLDERS || {} }, {timeout: 1000});
  return { ...registry, viewMap };
}
function classify(file, data) {
  const text = fs.readFileSync(path.join(root, file), 'utf8');
  const m = data.files[file];
  if (m.FormHead || /<(?:form-head|FormHead)\b/i.test(text)) return 'Doc form';
  if (m.KpiCard || /ss-kcards\b/.test(text)) return 'Dashboard';
  if (m.ListHead || /<(?:ListCard|list-card|DataTable|data-table)\b/i.test(text)) return 'List';
  if (/\b(?:kanban|board)\b/i.test(text)) return 'Board';
  return 'Other';
}
const data = collect(); writeMeasure(data);
const routes = [];
for (const app of apps) {
  const { ROUTES, SECTIONS, viewMap } = registries(app);
  const alternate = app === 'contractor_app' ? registries(app, true).viewMap : {};
  for (const [view, spec] of Object.entries(ROUTES)) {
    const file = viewMap[view];
    if (!file || !data.files[file]) throw new Error(`Missing view component for ${app}:${view}`);
    const section = spec.section;
    if (!SECTIONS[section]) throw new Error(`Missing section ${section} for ${app}:${view}`);
    const base = app === 'contractor_app' ? '' : '/conserp';
    const routePath = `${base}/${section}/${view}`;
    // These parameters designate a record or a prerequisite document. Other parameters are optional filters.
    const needs_document = (spec.params || []).some(p => ['name', 'kind', 'type', 'agreement', 'source'].includes(p)) && !/^approve(?:-|$)/.test(view);
    routes.push({ app, section, view, path: routePath, params: Array.from(spec.params || []), needs_document, component: file, ...(alternate[view] && alternate[view] !== file ? { alternate_component: alternate[view] } : {}), pattern: classify(file, data), measures: data.files[file] });
  }
}
fs.mkdirSync(out, {recursive: true});
fs.writeFileSync(path.join(out, 'inventory.json'), JSON.stringify({ routes }, null, 2) + '\n');
let md = '# Route inventory\n\nPaths use explicit view names; home routes may also be reached at the section root. Classification is a lexical heuristic; inspect mixed pages manually. Optional filters are omitted. Document routes need record parameters. Contractor home can select an alternate component based on the session.\n';
for (const app of apps) {
  md += `\n## ${app}\n\n| Section | View | Path | Component | Pattern | Document parameters | ${metrics.join(' | ')} |\n| --- | --- | --- | --- | --- | --- | ${metrics.map(() => '---:').join(' | ')} |\n`;
  md += routes.filter(r => r.app === app).map(r => `| ${r.section} | ${r.view} | ${r.path} | ${r.component}${r.alternate_component ? `<br>or ${r.alternate_component}` : ''} | ${r.pattern} | ${r.needs_document ? 'yes' : 'no'} | ${metrics.map(k => r.measures[k]).join(' | ')} |`).join('\n') + '\n';
}
fs.writeFileSync(path.join(out, 'inventory.md'), md);
console.log(`Inventoried ${routes.length} routes.`);
