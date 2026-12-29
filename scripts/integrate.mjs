#!/usr/bin/env node
// Integrator tool: merge the thread branches into the trunk.
//
//   node scripts/integrate.mjs            show what every thread branch has that the trunk lacks
//   node scripts/integrate.mjs --merge    merge every branch that is clean, then run the gate once
//
// For each remote branch `claude/project-thread-*` with new commits it works out the block
// (from docs/status/<block>.md or the commit scopes), runs the lesson doctor's ownership check
// on the branch in a temporary worktree, and merges it if nothing is outside the block's paths
// and the merge has no conflicts. Branches with problems are reported and left alone.
// Only the integrator runs this; it must be run on the trunk branch.

import { execFileSync, spawnSync } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const MERGE = process.argv.includes('--merge');
const git = (...args) =>
  execFileSync('git', args, {
    cwd: ROOT,
    encoding: 'utf8',
    stdio: ['ignore', 'pipe', 'pipe'],
  }).trim();
const tryGit = (...args) => spawnSync('git', args, { cwd: ROOT, encoding: 'utf8' });

const trunk = git('rev-parse', '--abbrev-ref', 'HEAD');
if (git('status', '--porcelain', '--untracked-files=no')) {
  console.error('integrate: the working tree has uncommitted changes. Commit or stash them first.');
  process.exit(2);
}

tryGit(
  'fetch',
  '--quiet',
  '--prune',
  'origin',
  '+refs/heads/claude/*:refs/remotes/origin/claude/*',
);
const branches = git('for-each-ref', '--format=%(refname:short)', 'refs/remotes/origin/claude/')
  .split('\n')
  .filter((b) => b && b !== `origin/${trunk}`);

const report = [];
for (const branch of branches) {
  const ahead = Number(git('rev-list', '--count', `HEAD..${branch}`));
  if (ahead === 0) continue;
  const short = branch.replace('origin/', '');
  const base = git('merge-base', 'HEAD', branch);
  const files = git('diff', '--name-only', `${base}..${branch}`).split('\n').filter(Boolean);
  const subjects = git('log', '--no-merges', '--format=%s', `HEAD..${branch}`)
    .split('\n')
    .filter(Boolean);
  const blocks = new Set();
  for (const file of files) {
    const match = /^docs\/status\/([A-Z][A-Z0-9]+)\.md$/.exec(file);
    if (match) blocks.add(match[1]);
  }
  for (const subject of subjects) {
    const match = /^[a-z]+\(([A-Z][A-Z0-9]+)\)/.exec(subject);
    if (match) blocks.add(match[1]);
    else if (
      /^[a-z]+\((kit|web)\)/.test(subject) &&
      files.every((f) => f.startsWith('web/') || f.startsWith('docs/'))
    )
      blocks.add('FW');
  }
  const entry = {
    branch: short,
    ahead,
    files: files.length,
    blocks: [...blocks],
    problems: [],
    merged: false,
  };
  report.push(entry);

  if (blocks.size !== 1) {
    entry.problems.push(
      blocks.size === 0
        ? 'cannot tell which block this is (no docs/status/<block>.md, no commit scope)'
        : `commits from several blocks: ${[...blocks].join(', ')}`,
    );
  }
  const block = entry.blocks[0];

  // Ownership, checked by the trunk's doctor against the branch's tree.
  if (block && !['FH', 'X1'].includes(block)) {
    const worktree = mkdtempSync(path.join(tmpdir(), 'aio-integrate-'));
    try {
      git('worktree', 'add', '--quiet', '--detach', worktree, branch);
      const doctor = spawnSync(
        'node',
        [
          path.join(ROOT, 'scripts', 'check-lessons.mjs'),
          '--root',
          worktree,
          '--block',
          block,
          '--base',
          base,
          '--quiet',
        ],
        { encoding: 'utf8' },
      );
      const ownership = [...doctor.stdout.matchAll(/\[ownership\] (\S+)/g)].map((m) => m[1]);
      if (ownership.length)
        entry.problems.push(`outside ${block}'s paths: ${ownership.join(', ')}`);
      const others = (doctor.stdout.match(/error\s+\[(?!ownership)[a-z-]+\]/g) ?? []).length;
      if (others)
        entry.problems.push(
          `${others} lesson doctor error(s) on the branch (run \`node scripts/check-lessons.mjs\` there); the trunk must stay green`,
        );
    } finally {
      tryGit('worktree', 'remove', '--force', worktree);
      rmSync(worktree, { recursive: true, force: true });
    }
  }

  if (MERGE && entry.problems.length === 0) {
    const merge = tryGit(
      'merge',
      '--no-ff',
      '--no-edit',
      '-m',
      `merge(${block}): ${short} into the trunk`,
      branch,
    );
    if (merge.status === 0) entry.merged = true;
    else {
      const conflicts = git('diff', '--name-only', '--diff-filter=U');
      tryGit('merge', '--abort');
      entry.problems.push(`merge conflict in: ${conflicts.split('\n').join(', ')}`);
    }
  }
}

if (report.length === 0) {
  console.log('integrate: every thread branch is already in the trunk.');
  process.exit(0);
}
for (const entry of report) {
  const state = entry.merged ? 'MERGED ' : entry.problems.length ? 'BLOCKED' : 'ready  ';
  console.log(
    `${state} ${entry.branch}  block ${entry.blocks.join('+') || '?'}  ${entry.ahead} commit(s), ${entry.files} file(s)${entry.notes ? `  (${entry.notes})` : ''}`,
  );
  for (const problem of entry.problems) console.log(`          - ${problem}`);
}

if (MERGE && report.some((e) => e.merged)) {
  console.log('\nRunning the gate on the merged trunk…');
  const gate = spawnSync('node', ['scripts/check.mjs'], { cwd: ROOT, stdio: 'inherit' });
  console.log(
    gate.status === 0
      ? '\nThe trunk is green. Push it.'
      : '\nThe trunk is NOT green after these merges. Fix or revert before pushing.',
  );
  process.exit(gate.status ?? 1);
}
