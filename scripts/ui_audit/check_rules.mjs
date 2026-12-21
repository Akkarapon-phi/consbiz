import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const jsRoot = path.join(root, 'consbiz/public/js');
const ACTIVE_DIRS = ['shared', 'office_app', 'site_app', 'self_app', 'contractor_app'];

function walk(dir) {
  if (!fs.existsSync(dir)) return [];
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
    const full = path.join(dir, e.name);
    if (e.isDirectory()) return e.name === 'lib' ? [] : walk(full);
    return /\.(vue|js|css)$/.test(e.name) ? [full] : [];
  });
}

function lineOf(text, index) {
  return text.slice(0, index).split('\n').length;
}

function stripComments(s, kind) {
  if (kind === 'html') return s.replace(/<!--[\s\S]*?-->/g, (m) => m.replace(/[^\n]/g, ' '));
  return s
    .replace(/\/\*[\s\S]*?\*\//g, (m) => m.replace(/[^\n]/g, ' '))
    .replace(/(^|[^:])\/\/[^\n]*/g, (m, p) => p + ' '.repeat(m.length - p.length));
}

function extractBlocks(src, tag) {
  const re = new RegExp(`<${tag}\\b([^>]*)>([\\s\\S]*?)<\\/${tag}>`, 'gi');
  return [...src.matchAll(re)].map((m) => ({
    attrs: m[1] || '',
    content: m[2],
    offset: m.index + m[0].indexOf('>') + 1,
  }));
}

function loadIconKeys() {
  const iconFile = path.join(jsRoot, 'shared/components/Icon.vue');
  const src = fs.readFileSync(iconFile, 'utf8');
  const match = src.match(/const\s+paths\s*=\s*\{([\s\S]*?)\n\};/);
  if (!match) return new Set();
  const keys = new Set();
  for (const m of match[1].matchAll(/^\s*(?:["']([^"']+)["']|([a-zA-Z0-9_-]+))\s*:/gm)) {
    keys.add(m[1] || m[2]);
  }
  return keys;
}

const iconKeys = loadIconKeys();
const violations = [];
const add = (file, line, rule, detail) => {
  violations.push(`${path.relative(root, file)}:${line} [${rule}] ${detail}`);
};

const files = ACTIVE_DIRS.flatMap((d) => walk(path.join(jsRoot, d))).sort();

for (const file of files) {
  const rel = path.relative(root, file);
  const src = fs.readFileSync(file, 'utf8');

  if (file.endsWith('.vue')) {
    const base = path.basename(file);
    const templates = extractBlocks(src, 'template');
    const scripts = extractBlocks(src, 'script');
    const styles = extractBlocks(src, 'style');

    for (const blk of templates) {
      const clean = stripComments(blk.content, 'html');
      for (const m of clean.matchAll(/\b(ss-banner|hr-banner)\b/g)) {
        add(file, lineOf(src, blk.offset + m.index), 'no-adblock-class', m[0]);
      }
      for (const m of clean.matchAll(/class\s*=\s*["'][^"']*\b(ad|ads|advert)-[a-z0-9_-]*/gi)) {
        add(file, lineOf(src, blk.offset + m.index), 'no-adblock-class', m[0].slice(0, 60));
      }
      for (const m of clean.matchAll(/ss-btn--ghost-danger/g)) {
        add(file, lineOf(src, blk.offset + m.index), 'no-ghost-danger', 'use ss-btn--danger');
      }
      if (!['SelectBox.vue', 'DateInput.vue', 'TimeInput.vue'].includes(base)) {
        for (const m of clean.matchAll(/<select\b/gi)) {
          add(file, lineOf(src, blk.offset + m.index), 'no-native-select-date', '<select>');
        }
        for (const m of clean.matchAll(/<input\b[^>]*\btype=["'](date|time)["']/gi)) {
          add(file, lineOf(src, blk.offset + m.index), 'no-native-select-date', m[0].slice(0, 60));
        }
      }
      for (const m of clean.matchAll(/<[^>]*\btarget=["']_blank["'][^>]*>/gi)) {
        const tag = m[0];
        if (!/rel=["'][^"']*noopener/i.test(tag)) {
          add(file, lineOf(src, blk.offset + m.index), 'noopener-blank', tag.replace(/\s+/g, ' ').slice(0, 80));
        }
      }
      if (iconKeys.size) {
        for (const m of clean.matchAll(/<Icon\b[^>]*\s(?<!:)name=["']([^"']+)["'][^>]*>/g)) {
          const name = m[1];
          if (!iconKeys.has(name)) {
            add(file, lineOf(src, blk.offset + m.index), 'valid-icon-name', `unknown icon "${name}"`);
          }
        }
      }
    }

    for (const blk of scripts) {
      const clean = stripComments(blk.content, 'js');
      for (const m of clean.matchAll(/ss-btn--ghost-danger/g)) {
        add(file, lineOf(src, blk.offset + m.index), 'no-ghost-danger', 'use ss-btn--danger');
      }
      if (!['ConfirmDialog.vue', 'api.js'].includes(base)) {
        for (const m of clean.matchAll(/(?<![.\w])(?:window\.)?(confirm|alert)\s*\(/g)) {
          add(file, lineOf(src, blk.offset + m.index), 'no-window-confirm', `${m[1]}()`);
        }
      }
    }

    for (const blk of styles) {
      const clean = stripComments(blk.content, 'css');
      for (const m of clean.matchAll(/\b(ss-banner|hr-banner)\b/g)) {
        add(file, lineOf(src, blk.offset + m.index), 'no-adblock-class', m[0]);
      }
      for (const m of clean.matchAll(/ss-btn--ghost-danger/g)) {
        add(file, lineOf(src, blk.offset + m.index), 'no-ghost-danger', 'use ss-btn--danger');
      }
      for (const m of clean.matchAll(/\.ss-btn\b[^{}]*\{[^}]*border-radius\s*:\s*999px[^}]*\}/gi)) {
        add(file, lineOf(src, blk.offset + m.index), 'no-capsule-btn', m[0].replace(/\s+/g, ' ').slice(0, 80));
      }
      if (/\bscoped\b/i.test(blk.attrs)) {
        for (const m of clean.matchAll(/:where\(\s*\[data-theme=["']dark["']\]/g)) {
          add(file, lineOf(src, blk.offset + m.index), 'no-scoped-where-dark', m[0]);
        }
      }
    }
  } else if (file.endsWith('.css')) {
    const clean = stripComments(src, 'css');
    for (const m of clean.matchAll(/\b(ss-banner|hr-banner)\b/g)) {
      add(file, lineOf(src, m.index), 'no-adblock-class', m[0]);
    }
    for (const m of clean.matchAll(/ss-btn--ghost-danger/g)) {
      add(file, lineOf(src, m.index), 'no-ghost-danger', 'use ss-btn--danger');
    }
    for (const m of clean.matchAll(/\.ss-btn\b[^{}]*\{[^}]*border-radius\s*:\s*999px[^}]*\}/gi)) {
      add(file, lineOf(src, m.index), 'no-capsule-btn', m[0].replace(/\s+/g, ' ').slice(0, 80));
    }
  } else if (file.endsWith('.js') && !rel.endsWith('shared/api.js')) {
    const clean = stripComments(src, 'js');
    for (const m of clean.matchAll(/ss-btn--ghost-danger/g)) {
      add(file, lineOf(src, m.index), 'no-ghost-danger', 'use ss-btn--danger');
    }
    for (const m of clean.matchAll(/\b(ss-banner|hr-banner)\b/g)) {
      add(file, lineOf(src, m.index), 'no-adblock-class', m[0]);
    }
    for (const m of clean.matchAll(/(?<![.\w])(?:window\.)?(confirm|alert)\s*\(/g)) {
      add(file, lineOf(src, m.index), 'no-window-confirm', `${m[1]}()`);
    }
  }
}

if (violations.length) {
  console.error(`UI rule violations (${violations.length}):`);
  for (const v of violations) console.error(`  ${v}`);
  process.exitCode = 1;
} else {
  console.log(`UI rules pass (${files.length} files, ${iconKeys.size} icons checked).`);
}
