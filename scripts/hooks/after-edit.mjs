#!/usr/bin/env node
// Claude Code PostToolUse hook (see .claude/settings.json): feedback at the moment of the edit.
//
// After an agent edits a file, this formats Python with ruff and then reports what the linters
// still reject in that file: ruff findings for Python, lesson-doctor errors for lesson files.
// Findings go back to the agent (exit code 2 + stderr), so they are fixed while the context is
// fresh instead of at commit time. It never blocks the edit, and it stays silent when all is well.
//
// The same checks run at commit (lefthook) and in CI (`pnpm check`), so nothing depends on this
// hook firing: it only shortens the loop.

import { spawnSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');

let input = {};
try {
  input = JSON.parse(readFileSync(0, 'utf8') || '{}');
} catch {
  process.exit(0);
}
const edited = input?.tool_input?.file_path ?? input?.tool_response?.filePath;
if (!edited) process.exit(0);

const absolute = path.resolve(input.cwd ?? ROOT, edited);
const relative = path.relative(ROOT, absolute).split(path.sep).join('/');
if (relative.startsWith('..') || !existsSync(absolute)) process.exit(0);

const run = (command, args) =>
  spawnSync(command, args, { cwd: ROOT, encoding: 'utf8', timeout: 20000 });
const problems = [];

if (relative.endsWith('.py')) {
  const ruff = existsSync(path.join(ROOT, '.venv', 'bin', 'ruff'))
    ? path.join(ROOT, '.venv', 'bin', 'ruff')
    : null;
  if (ruff) {
    run(ruff, ['check', '--fix', '--quiet', relative]);
    run(ruff, ['format', '--quiet', relative]);
    const lint = run(ruff, ['check', '--output-format', 'concise', '--quiet', relative]);
    if (lint.status !== 0 && lint.stdout.trim())
      problems.push(`ruff (after auto-fix):\n${lint.stdout.trim()}`);
  }
}

const inLesson =
  /^(lessons|web\/src\/content\/lessons|web\/src\/lessons|web\/public\/data)\/m\d{2}_/.test(
    relative,
  );
if (inLesson && existsSync(path.join(ROOT, 'node_modules', 'yaml'))) {
  const doctor = run('node', ['scripts/check-lessons.mjs', '--quiet', '--files', relative]);
  if (doctor.status === 1) problems.push(`lesson doctor:\n${doctor.stdout.trim()}`);
}

if (problems.length === 0) process.exit(0);
console.error(
  `Checks on ${relative} (fix these before moving on; they also fail at commit and in CI):\n\n${problems.join('\n\n')}`,
);
process.exit(2);
