#!/usr/bin/env node
// Integrator tool: merge the thread branches into the trunk.
//
//   node scripts/integrate.mjs                    show what each thread branch would bring
//   node scripts/integrate.mjs --merge            merge every clean branch, then run the gate once
//   node scripts/integrate.mjs --merge --allow-shared <branch>   also accept its declared shared fixes
//   node scripts/integrate.mjs --merge --no-gate                  merge only; run the whole gate yourself,
//       for example `check.mjs --only lint,py,doctor` and `--only web,verify` side by side
//
// For each remote branch `claude/project-thread-*` that has commits the trunk lacks, it computes
// what a merge would change in the trunk, works out the block (docs/status/<block>.md or commit
// scopes), and refuses the branch if the merge conflicts, touches files outside the block's
// paths, or leaves the lesson doctor with errors. Refused branches are reported and left alone.
// Only the integrator runs this, on the trunk branch, with a clean working tree.
//
// This is how the first version was built (docs/decisions/0005). Since then the trunk is `main`, and
// changes arrive as pull requests (docs/decisions/0010).

import { execFileSync, spawnSync } from 'node:child_process';
import { existsSync, readdirSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const argv = process.argv.slice(2);
const MERGE = argv.includes('--merge');
const GATE = !argv.includes('--no-gate');
const allowShared = new Set(argv.flatMap((a, i) => (a === '--allow-shared' ? [argv[i + 1]] : [])));
// Threads that finished a block and took another: their branch may change the paths of both.
const PAIRS = [
  ['B07', 'B15'],
  ['B03', 'B16'],
  ['B01', 'B17'],
  ['B08', 'B19'],
  ['B13', 'B20'],
];
const SHARED_FIX = /^fix\((kit|harness|web|docs)\)!?: /;

const git = (...args) =>
  execFileSync('git', args, {
    cwd: ROOT,
    encoding: 'utf8',
    stdio: ['ignore', 'pipe', 'pipe'],
    maxBuffer: 64 * 1024 * 1024,
  }).trim();
const tryGit = (...args) =>
  spawnSync('git', args, { cwd: ROOT, encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
const doctor = (...args) =>
  spawnSync('node', ['scripts/check-lessons.mjs', '--quiet', ...args], {
    cwd: ROOT,
    encoding: 'utf8',
  });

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
  if (Number(git('rev-list', '--count', `HEAD..${branch}`)) === 0) continue;
  const short = branch.replace('origin/', '');

  // What would merging this branch change in the trunk?
  const merged = tryGit('merge-tree', '--write-tree', '--name-only', 'HEAD', branch);
  const tree = merged.stdout.split('\n')[0];
  if (merged.status !== 0) {
    const conflicts = merged.stdout.split('\n\n')[0].split('\n').slice(1).filter(Boolean);
    report.push({
      branch: short,
      blocks: [],
      files: 0,
      problems: [`merge conflict in: ${[...new Set(conflicts)].join(', ')}`],
    });
    continue;
  }
  const files = git('diff', '--name-only', 'HEAD', tree).split('\n').filter(Boolean);
  if (files.length === 0) continue; // only merge commits: nothing new for the trunk

  const commits = git('log', '--no-merges', '--format=%H%x09%s', `HEAD..${branch}`)
    .split('\n')
    .filter(Boolean)
    .map((l) => l.split('\t'));
  const blocks = new Set();
  let kitScoped = false;
  for (const file of files) {
    const match = /^docs\/status\/([A-Z][A-Z0-9]+)\.md$/.exec(file);
    if (match) blocks.add(match[1]);
  }
  for (const [, subject] of commits) {
    const match = /^[a-z]+\(([A-Z][A-Z0-9]+)\)/.exec(subject);
    if (match) blocks.add(match[1]);
    else if (/^[a-z]+\((kit|web)\)/.test(subject)) kitScoped = true;
  }
  // FW commits use the scopes "kit" and "web"; a branch with only those is FW's.
  if (blocks.size === 0 && kitScoped) blocks.add('FW');
  if (blocks.size === 0 && files.every((f) => f.startsWith('web/') || f === 'docs/DESIGN.md'))
    blocks.add('FW');
  if (
    blocks.has('FW') &&
    blocks.size > 1 &&
    files.every((f) => f.startsWith('web/') || f.startsWith('docs/'))
  ) {
    blocks.clear();
    blocks.add('FW');
  }

  const pair = PAIRS.find((p) => blocks.size > 0 && [...blocks].every((b) => p.includes(b)));
  const entry = {
    branch: short,
    blocks: pair ?? [...blocks],
    files: files.length,
    problems: [],
    notes: [],
    merged: false,
  };
  report.push(entry);
  if (blocks.size !== 1 && !pair) {
    entry.problems.push(
      blocks.size === 0
        ? 'cannot tell which block this is (no docs/status/<block>.md, no commit scope)'
        : `commits from several blocks: ${[...blocks].join(', ')}`,
    );
    continue;
  }
  const block = entry.blocks.join(',');

  // Ownership of exactly the files the merge would change.
  if (!['FH', 'X1'].includes(block)) {
    const result = doctor('--block', block, '--changed', ...files);
    const outside = [...result.stdout.matchAll(/\[ownership\] (\S+)/g)].map((m) => m[1]);
    if (outside.length) {
      const declared = new Set();
      for (const [sha, subject] of commits) {
        if (!SHARED_FIX.test(subject)) continue;
        for (const f of git('diff-tree', '--no-commit-id', '--name-only', '-r', sha).split('\n'))
          declared.add(f);
      }
      const undeclared = outside.filter((f) => !declared.has(f));
      const shared = outside.filter((f) => declared.has(f));
      if (undeclared.length)
        entry.problems.push(`outside ${block}'s paths: ${undeclared.join(', ')}`);
      if (shared.length) {
        if (allowShared.has(short)) entry.notes.push(`shared fix accepted: ${shared.join(', ')}`);
        else
          entry.problems.push(
            `declared shared fix to review (then --allow-shared ${short}): ${shared.join(', ')}`,
          );
      }
    }
  }
  if (!MERGE || entry.problems.length) continue;

  // Merge without committing, let the doctor look at the result, then commit or back out.
  const merge = tryGit('merge', '--no-ff', '--no-commit', branch);
  if (merge.status !== 0) {
    tryGit('merge', '--abort');
    entry.problems.push('merge failed');
    continue;
  }
  const check = doctor();
  if (check.status !== 0) {
    tryGit('merge', '--abort');
    const errors = [...check.stdout.matchAll(/error\s+\[([a-z-]+)\] (\S*)/g)].map(
      (m) => `${m[1]} ${m[2]}`,
    );
    entry.problems.push(
      `the lesson doctor fails after merging: ${errors.slice(0, 6).join('; ')}${errors.length > 6 ? ` … (${errors.length} errors)` : ''}`,
    );
    continue;
  }
  // The tests of every lesson the branch touched must pass on the merged tree: a branch pushed
  // in the middle of a lesson would otherwise leave the trunk red for everyone who merges it.
  const touched = [
    ...new Set(
      files
        .map(
          (f) =>
            /^(?:lessons|web\/public\/data)\/(m\d{2}_[a-z0-9_]+\/[lc]\d{2}_[a-z0-9_]+)\//.exec(
              f,
            )?.[1],
        )
        .filter(Boolean),
    ),
  ].filter(
    (id) =>
      existsSync(path.join(ROOT, 'lessons', id)) &&
      readdirSync(path.join(ROOT, 'lessons', id), { recursive: true }).some((f) =>
        /(^|\/)test_[^/]*\.py$/.test(String(f)),
      ),
  );
  if (touched.length) {
    const tests = spawnSync(
      'uv',
      [
        'run',
        '--no-sync',
        'pytest',
        '-q',
        '--no-header',
        '-p',
        'no:cacheprovider',
        ...touched.map((id) => `lessons/${id}`),
      ],
      { cwd: ROOT, encoding: 'utf8' },
    );
    if (tests.status !== 0) {
      tryGit('merge', '--abort');
      const failed = [...`${tests.stdout}`.matchAll(/^(?:FAILED|ERROR) (\S+)/gm)].map((m) => m[1]);
      entry.problems.push(
        `pytest fails after merging: ${failed.slice(0, 4).join('; ') || 'see `uv run pytest lessons/<id>`'}${failed.length > 4 ? ` … (${failed.length} tests)` : ''}`,
      );
      continue;
    }
  }
  git('commit', '--no-verify', '-q', '-m', `merge(${block}): ${short} into the trunk`);
  entry.merged = true;
}

if (report.length === 0) {
  console.log('integrate: every thread branch is already in the trunk.');
  process.exit(0);
}
for (const entry of report) {
  const state = entry.merged ? 'MERGED ' : entry.problems.length ? 'BLOCKED' : 'ready  ';
  console.log(
    `${state} ${entry.branch}  block ${entry.blocks.join('+') || '?'}  ${entry.files} file(s)`,
  );
  for (const problem of entry.problems) console.log(`          - ${problem}`);
  for (const note of entry.notes ?? []) console.log(`          · ${note}`);
}

if (MERGE && report.some((e) => e.merged)) {
  // Keep the generated parts of the README (progress, gallery, course map) in step with the trunk.
  spawnSync('node', ['scripts/build-readme.mjs'], { cwd: ROOT, stdio: 'inherit' });
  if (git('status', '--porcelain', '--', 'README.md')) {
    git(
      'commit',
      '--no-verify',
      '-q',
      '-m',
      'docs(X1): regenerate the course map in the README',
      '--',
      'README.md',
    );
  }
  if (!GATE) {
    console.log(
      '\nMerged without the gate. Do not push before every group of check.mjs has passed.',
    );
    process.exit(0);
  }
  console.log('\nRunning the gate on the merged trunk…');
  const gate = spawnSync('node', ['scripts/check.mjs'], { cwd: ROOT, stdio: 'inherit' });
  console.log(
    gate.status === 0
      ? '\nThe trunk is green. Push it.'
      : '\nThe trunk is NOT green after these merges. Fix or revert before pushing.',
  );
  process.exit(gate.status ?? 1);
}
