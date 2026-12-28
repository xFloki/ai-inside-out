#!/usr/bin/env node
// `pnpm format`: reformat everything that has a formatter.
//   Python            ruff format + ruff check --fix
//   Markdown, JSON…   prettier (root config; web/ is ignored here)
//   web/              the site's own `format` script (Prettier with Astro and Svelte plugins)
// Pass file paths to format only those files (the editor hook and lefthook do this).

import { spawnSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const files = process.argv.slice(2).map((f) => path.relative(ROOT, path.resolve(f)));
let failed = false;

function run(command, args, cwd = ROOT) {
  const result = spawnSync(command, args, { cwd, stdio: 'inherit' });
  if (result.status !== 0) failed = true;
}

const inWeb = (f) => f === 'web' || f.startsWith('web/');
const python = files.filter((f) => f.endsWith('.py') && !inWeb(f));
const webFiles = files.filter(inWeb);
const other = files.filter((f) => !f.endsWith('.py') && !inWeb(f));
const all = files.length === 0;

if (all || python.length) {
  const targets = all ? ['.'] : python;
  run('uv', ['run', '--no-sync', 'ruff', 'check', '--fix', '--quiet', ...targets]);
  run('uv', ['run', '--no-sync', 'ruff', 'format', '--quiet', ...targets]);
}

if ((all || other.length) && existsSync(path.join(ROOT, 'node_modules', '.bin', 'prettier'))) {
  const targets = all ? ['.'] : other;
  run('pnpm', [
    'exec',
    'prettier',
    '--write',
    '--ignore-unknown',
    '--log-level',
    'warn',
    ...targets,
  ]);
}

const webPackage = path.join(ROOT, 'web', 'package.json');
if (
  (all || webFiles.length) &&
  existsSync(webPackage) &&
  existsSync(path.join(ROOT, 'web', 'node_modules'))
) {
  const scripts = JSON.parse(readFileSync(webPackage, 'utf8')).scripts ?? {};
  if (all && scripts.format) {
    run('pnpm', ['--dir', 'web', 'run', 'format']);
  } else if (
    webFiles.length &&
    existsSync(path.join(ROOT, 'web', 'node_modules', '.bin', 'prettier'))
  ) {
    const relative = webFiles.map((f) => path.relative('web', f));
    run(
      'pnpm',
      ['exec', 'prettier', '--write', '--ignore-unknown', '--log-level', 'warn', ...relative],
      path.join(ROOT, 'web'),
    );
  }
}

process.exit(failed ? 1 : 0);
