#!/usr/bin/env node
// The single gate for this repository. Runs every deterministic check and prints one summary.
//
//   pnpm check                        everything, as CI runs it
//   pnpm check:lesson <lessonId>      only what one lesson needs (its tests, doctor, site checks, browser)
//   pnpm check:lesson <lessonId> --fast   skip the site build and the browser check (inner loop)
//   pnpm lint                         only the fast static checks
//
// Options: --only <group>[,<group>]  groups: lint, py, doctor, web, verify
//          --skip <group>[,<group>]
//          --shard <i/n>             check only part i of n of the pages in the browser (CI runs the parts side by side)
//          --block <Bxx>             also check that changed files stay inside that block's paths (two: B01,B17)
//
// Every step runs even if an earlier one failed, so one run shows everything that is broken.

import { spawnSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { allLessons } from './lib/curriculum.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const LESSON_ID = /^m\d{2}_[a-z0-9_]+\/[lc]\d{2}_[a-z0-9_]+$/;
const GROUPS = ['lint', 'py', 'doctor', 'web', 'verify'];

function parseArgs(argv) {
  const args = { lesson: null, fast: false, only: null, skip: [], block: null, shard: null };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--lesson')
      continue; // `pnpm check:lesson <id>` passes the id as the next positional
    else if (a === '--fast') args.fast = true;
    else if (a === '--only') args.only = argv[++i].split(',');
    else if (a === '--skip') args.skip = argv[++i].split(',');
    else if (a === '--block') args.block = argv[++i];
    else if (a === '--shard') args.shard = argv[++i] ?? '';
    else if (a === '--') continue;
    else if (a.startsWith('-')) fail(`Unknown option ${a}. See the header of scripts/check.mjs.`);
    else if (!args.lesson) args.lesson = a.replace(/^lessons\//, '').replace(/\/$/, '');
    else
      fail(
        `Unexpected argument ${a}. Pass one lesson id, for example m04_transformer/l05_build_a_gpt.`,
      );
  }
  for (const g of [...(args.only ?? []), ...args.skip]) {
    if (!GROUPS.includes(g)) fail(`Unknown group "${g}". Groups: ${GROUPS.join(', ')}.`);
  }
  if (args.shard !== null && args.lesson)
    fail('--shard is for the whole site, not for one lesson.');
  if (argv.includes('--lesson') && !args.lesson) {
    fail('Usage: pnpm check:lesson <lessonId>   (for example m04_transformer/l05_build_a_gpt)');
  }
  if (args.lesson && !LESSON_ID.test(args.lesson)) {
    fail(`"${args.lesson}" is not a lesson id. Expected the form m04_transformer/l05_build_a_gpt.`);
  }
  return args;
}

function fail(message) {
  console.error(`check: ${message}`);
  process.exit(2);
}

const args = parseArgs(process.argv.slice(2));
const wanted = (group) =>
  (args.only ? args.only.includes(group) : true) && !args.skip.includes(group);

const webPackagePath = path.join(ROOT, 'web', 'package.json');
const webScripts = existsSync(webPackagePath)
  ? (JSON.parse(readFileSync(webPackagePath, 'utf8')).scripts ?? {})
  : null;
const webInstalled = existsSync(path.join(ROOT, 'web', 'node_modules'));

// web/ is installed on its own (it is not a workspace of the root package), so a merge that changes
// web/pnpm-lock.yaml leaves web/node_modules behind and the type check fails in confusing ways.
// pnpm keeps a copy of the lockfile it installed from: when the two differ, install first.
function refreshWebDependencies() {
  const lock = path.join(ROOT, 'web', 'pnpm-lock.yaml');
  const installed = path.join(ROOT, 'web', 'node_modules', '.pnpm', 'lock.yaml');
  if (!webInstalled || !existsSync(lock) || !existsSync(installed)) return;
  if (readFileSync(lock, 'utf8') === readFileSync(installed, 'utf8')) return;
  console.log('\nweb/pnpm-lock.yaml changed since the last install: installing web dependencies.');
  spawnSync('pnpm', ['--dir', 'web', 'install', '--frozen-lockfile'], {
    cwd: ROOT,
    stdio: 'inherit',
  });
}
if (wanted('web') || wanted('verify')) refreshWebDependencies();

const results = [];

function run(name, command, commandArgs, { okCodes = [0], hint = null } = {}) {
  const printable = [command, ...commandArgs].join(' ');
  console.log(`\n\x1b[1m▶ ${name}\x1b[0m  \x1b[2m${printable}\x1b[0m`);
  const started = Date.now();
  const result = spawnSync(command, commandArgs, { cwd: ROOT, stdio: 'inherit', env: process.env });
  const seconds = ((Date.now() - started) / 1000).toFixed(1);
  const ok = result.status !== null && okCodes.includes(result.status);
  if (!ok && result.error) console.error(`  could not start: ${result.error.message}`);
  if (!ok && hint) console.error(`\n  \x1b[33mhint:\x1b[0m ${hint}`);
  results.push({ name, status: ok ? 'pass' : 'FAIL', seconds, printable });
  return ok;
}

function skip(name, reason) {
  results.push({ name, status: 'skip', seconds: '-', printable: reason });
}

function web(name, script, extra = []) {
  if (!webScripts) return skip(name, 'web/ does not exist yet (block FW creates it)');
  if (!webScripts[script]) return skip(name, `web/package.json has no "${script}" script yet`);
  if (!webInstalled) {
    results.push({ name, status: 'FAIL', seconds: '-', printable: 'web/node_modules is missing' });
    console.error(
      `\n✖ ${name}: web dependencies are not installed. Run \`pnpm run setup\` from the repo root.`,
    );
    return false;
  }
  return run(name, 'pnpm', ['--dir', 'web', 'run', script, ...extra]);
}

const lesson = args.lesson;
const lessonPy = lesson ? path.join('lessons', lesson) : null;
const hasLessonPy = lesson ? existsSync(path.join(ROOT, lessonPy)) : true;
const hasLessonPage = lesson
  ? existsSync(path.join(ROOT, 'web', 'src', 'content', 'lessons', `${lesson}.mdx`))
  : true;

// ---------------------------------------------------------------------------- lint
if (wanted('lint')) {
  // Ruff is fast enough to always lint the whole Python tree, so a lesson cannot break a neighbor.
  run('ruff check', 'uv', ['run', '--no-sync', 'ruff', 'check', '.'], {
    hint: 'Most findings fix themselves with `pnpm format`.',
  });
  run('ruff format --check', 'uv', ['run', '--no-sync', 'ruff', 'format', '--check', '.'], {
    hint: 'Run `pnpm format` to reformat.',
  });
  if (existsSync(path.join(ROOT, 'node_modules', '.bin', 'prettier'))) {
    run(
      'prettier --check (outside web/)',
      'pnpm',
      ['exec', 'prettier', '--check', '--log-level', 'warn', '.'],
      {
        hint: 'Run `pnpm format` to reformat.',
      },
    );
  } else {
    skip('prettier --check (outside web/)', 'root node_modules missing; run `pnpm run setup`');
  }
  if (!lesson) {
    // The doctor is a linter many threads depend on, so it has tests of its own.
    run('lesson doctor self-tests', 'node', [
      '--test',
      '--test-reporter=dot',
      'scripts/tests/*.test.mjs',
    ]);
    run('markdown links', 'node', ['scripts/check-links.mjs'], {
      hint: 'Paths are relative to the file that contains the link.',
    });
  }
}

// ------------------------------------------------------------------------------ py
// Java lessons (curriculum.json, "language": "java") are modules of one Maven reactor per course
// module. Their tests take the place of pytest for those lessons.
const javaLessons = allLessons().filter((l) => l.language === 'java');
const isJavaLesson = lesson ? javaLessons.some((l) => l.id === lesson) : false;
const javaModules = [...new Set(javaLessons.map((l) => l.id.split('/')[0]))].filter((m) =>
  existsSync(path.join(ROOT, 'lessons', m, 'pom.xml')),
);

function maven(name, moduleId, extra = []) {
  if (spawnSync('mvn', ['-v'], { stdio: 'ignore' }).status !== 0) {
    // CI always has a JDK. A learner without one can still check the rest of the course.
    if (process.env.CI) {
      results.push({ name, status: 'FAIL', seconds: '-', printable: 'mvn is not installed' });
      return false;
    }
    return skip(
      name,
      'Maven is not installed (needs JDK 21 and Maven 3.9): Java lessons not tested',
    );
  }
  return run(name, 'mvn', ['-q', '-B', '-f', `lessons/${moduleId}/pom.xml`, ...extra, 'test'], {
    hint: 'Run the same command without -q to see the full Maven output.',
  });
}

if (wanted('py')) {
  if (lesson && !hasLessonPy) {
    skip('pytest', `lessons/${lesson}/ does not exist`);
  } else if (isJavaLesson) {
    const [moduleId, folder] = lesson.split('/');
    maven('maven test', moduleId, ['-pl', folder, '-am']);
  } else {
    const target = lesson ? [lessonPy] : [];
    run('pytest', 'uv', ['run', '--no-sync', 'pytest', '-q', ...target], {
      hint: lesson
        ? 'Exit code 5 means no tests were collected: every lesson with code needs a test_*.py.'
        : null,
    });
    if (!lesson) for (const moduleId of javaModules) maven(`maven test (${moduleId})`, moduleId);
  }
}

// -------------------------------------------------------------------------- doctor
if (wanted('doctor')) {
  if (existsSync(path.join(ROOT, 'scripts', 'check-lessons.mjs'))) {
    const doctorArgs = ['scripts/check-lessons.mjs'];
    if (lesson) doctorArgs.push(lesson);
    if (args.block) doctorArgs.push('--block', args.block);
    run('lesson doctor', 'node', doctorArgs);
  } else {
    skip('lesson doctor', 'scripts/check-lessons.mjs is not written yet');
  }
}

// ----------------------------------------------------------------------------- web
// `web check` is astro check plus svelte-check. For one lesson, the browser check builds the
// site itself (with drafts), so there is no separate build step. The full gate builds what gets
// deployed (no drafts) and then lets the browser check look at every page.
let builtForProduction = false;
if (wanted('web') && !(lesson && args.fast)) {
  if (lesson && !hasLessonPage) {
    skip(
      'site checks',
      `web/src/content/lessons/${lesson}.mdx does not exist yet (Python-first is fine)`,
    );
  } else {
    web('astro check + svelte-check', 'check');
    web('vitest', 'test');
    if (!lesson) builtForProduction = web('astro build', 'build') !== false;
  }
}

// -------------------------------------------------------------------------- verify
if (wanted('verify') && !args.fast) {
  if (lesson && !hasLessonPage) skip('verify (browser)', 'the lesson page does not exist yet');
  else if (lesson) web('verify (browser)', 'verify', [lesson]);
  // The full gate checks what gets deployed: the production build made just above, which leaves
  // drafts out. A draft is checked by its own `pnpm check:lesson`, and joins this check the moment
  // its status becomes "ready".
  else {
    if (!builtForProduction) web('astro build', 'build');
    const part = args.shard === null ? [] : ['--shard', args.shard];
    const pages = part.length ? `part ${args.shard} of the pages` : 'every published page';
    web(`verify (browser, ${pages})`, 'verify', ['--all', '--no-build', ...part]);
  }
}

// ------------------------------------------------------------------------- summary
const width = Math.max(...results.map((r) => r.name.length));
console.log(`\n\x1b[1mSummary${lesson ? ` for ${lesson}` : ''}\x1b[0m`);
for (const r of results) {
  const color = r.status === 'pass' ? '\x1b[32m' : r.status === 'skip' ? '\x1b[33m' : '\x1b[31m';
  const detail = r.status === 'skip' ? `  (${r.printable})` : `  ${r.seconds}s`;
  console.log(`  ${color}${r.status.padEnd(4)}\x1b[0m  ${r.name.padEnd(width)}${detail}`);
}
const failed = results.filter((r) => r.status === 'FAIL');
const skipped = results.filter((r) => r.status === 'skip');
if (failed.length) {
  console.log(
    `\n\x1b[31m${failed.length} check(s) failed.\x1b[0m Fix them; never weaken a test, a doctor rule or a budget to get green.`,
  );
  process.exit(1);
}
console.log(
  skipped.length
    ? `\n\x1b[33mPassed, with ${skipped.length} step(s) skipped.\x1b[0m A lesson is only done when nothing is skipped.`
    : '\n\x1b[32mAll checks passed.\x1b[0m',
);
