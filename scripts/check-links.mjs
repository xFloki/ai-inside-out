#!/usr/bin/env node
// Checks that relative links and images in the repository's Markdown files point at files that exist.
//
//   node scripts/check-links.mjs
//
// It covers README files, docs/ and the lesson READMEs (everything tracked by git that ends in .md,
// outside web/src). External URLs are not fetched: CI must not depend on other sites being up.

import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const files = execFileSync(
  'git',
  ['ls-files', '--cached', '--others', '--exclude-standard', '*.md'],
  { cwd: ROOT, encoding: 'utf8' },
)
  .split('\n')
  .filter(
    (f) =>
      f &&
      !f.startsWith('web/src/') &&
      !f.includes('node_modules/') &&
      !f.startsWith('scripts/templates/'),
  );

const problems = [];
for (const file of files) {
  if (!existsSync(path.join(ROOT, file))) continue;
  const blank = (m) => m.replace(/[^\n]/g, ' ');
  const text = readFileSync(path.join(ROOT, file), 'utf8')
    .replace(/^(```|~~~)[\s\S]*?^\1[^\n]*$/gm, blank)
    .replace(/<!--[\s\S]*?-->/g, blank)
    .replace(/`[^`\n]*`/g, blank);
  const targets = [
    ...[...text.matchAll(/!?\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+"[^"]*")?\s*\)/g)].map((m) => [
      m[1],
      m.index,
    ]),
    ...[...text.matchAll(/<(?:img|a|video|source)\b[^>]*?\b(?:src|href)\s*=\s*"([^"]+)"/g)].map(
      (m) => [m[1], m.index],
    ),
  ];
  for (const [target, index] of targets) {
    if (/^(https?:|mailto:|#)/.test(target)) continue;
    const clean = decodeURIComponent(target.split('#')[0].split('?')[0]);
    if (!clean) continue;
    const resolved = clean.startsWith('/')
      ? path.join(ROOT, clean)
      : path.resolve(ROOT, path.dirname(file), clean);
    if (!existsSync(resolved)) {
      const line = text.slice(0, index).split('\n').length;
      problems.push(`${file}:${line}  ${target}`);
    }
  }
}

if (problems.length) {
  console.error(`Broken relative links in Markdown (${problems.length}):\n`);
  for (const problem of problems) console.error(`  ${problem}`);
  console.error(
    '\nfix: correct the path (it is relative to the file that contains the link), or remove the link if the target is not built yet.',
  );
  process.exit(1);
}
console.log(`Markdown links: ${files.length} files checked, no broken relative links.`);
