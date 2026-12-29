#!/usr/bin/env node
// `pnpm new:lesson <lessonId>`: create every file of a lesson from the templates in scripts/templates/.
//
//   pnpm new:lesson m04_transformer/l05_build_a_gpt            Python side and web side
//   pnpm new:lesson m04_transformer/l05_build_a_gpt --python   only lessons/<lessonId>/
//   pnpm new:lesson m04_transformer/l05_build_a_gpt --web      only the page and its component folder
//   pnpm new:lesson --list [Bxx]                               list lesson ids (of one block)
//
// It never overwrites: files that exist are left alone, so it is safe to run again later (for
// example to add the web side after starting Python-first). Every placeholder it leaves is marked
// `TODO(scaffold)`, and the lesson doctor refuses a finished lesson that still contains one.

import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import {
  ROOT,
  LESSON_ID,
  SITE_URL,
  allLessons,
  findLesson,
  lessonUrlPath,
  normalizeLessonId,
  stripPrefix,
  suggestLessons,
} from './lib/curriculum.mjs';

const TEMPLATES = path.join(ROOT, 'scripts', 'templates');

function die(message) {
  console.error(`new-lesson: ${message}`);
  process.exit(2);
}

const argv = process.argv.slice(2);
if (argv.includes('--list')) {
  const block = argv.find((a) => /^(B\d{2}|FW|FH|X1)$/.test(a));
  for (const lesson of allLessons()) {
    if (!block || lesson.block === block) {
      console.log(
        `${lesson.id.padEnd(52)} ${lesson.block}  ${lesson.star ? '★' : ' '}  ${lesson.title}`,
      );
    }
  }
  process.exit(0);
}

const outIndex = argv.indexOf('--out');
const OUT = outIndex === -1 ? ROOT : path.resolve(argv.splice(outIndex, 2)[1]);
const flags = new Set(argv.filter((a) => a.startsWith('--')));
const positional = argv.filter((a) => !a.startsWith('--'));
for (const flag of flags) {
  if (!['--python', '--web'].includes(flag))
    die(`unknown option ${flag}. Options: --python, --web, --list.`);
}
if (positional.length !== 1) {
  die('usage: pnpm new:lesson <lessonId> [--python|--web]   (see `pnpm new:lesson --list`)');
}

const lessonId = normalizeLessonId(positional[0]);
if (!LESSON_ID.test(lessonId)) {
  die(`"${lessonId}" is not a lesson id. Expected the form m04_transformer/l05_build_a_gpt.`);
}
const lesson = findLesson(lessonId);
if (!lesson) {
  const close = suggestLessons(lessonId);
  die(
    `"${lessonId}" is not in curriculum.json. Lesson ids are fixed by the course map; ` +
      (close.length
        ? `did you mean ${close.join(' or ')}?`
        : 'list them with `pnpm new:lesson --list`.'),
  );
}

const [moduleId, lessonFolder] = lessonId.split('/');
const name = stripPrefix(lessonFolder);
const values = {
  lessonId,
  module: moduleId,
  lesson: lessonFolder,
  name,
  componentName: name
    .split('_')
    .map((w) => w[0].toUpperCase() + w.slice(1))
    .join(''),
  title: lesson.title,
  summary: lesson.summary,
  block: lesson.block,
  order: String(lesson.order),
  star: String(Boolean(lesson.star)),
  pieceId: name.replaceAll('_', '-'),
  shortId: `${moduleId.slice(0, 3)}-${lessonFolder.slice(0, 3)}`,
  moduleTitle: lesson.module.title,
  moduleNumber: String(Number(moduleId.slice(1, 3))),
  pythonPath: `lessons.${moduleId}.${lessonFolder}`,
  urlPath: lessonUrlPath(lessonId),
  pageUrl: `${SITE_URL}${lessonUrlPath(lessonId)}`,
  today: new Date().toISOString().slice(0, 10),
};

function fill(text) {
  return text.replace(/\{\{(\w+)\}\}/g, (match, key) => {
    if (!(key in values)) die(`template uses unknown placeholder ${match}`);
    return values[key];
  });
}

function walk(dir) {
  return readdirSync(dir).flatMap((entry) => {
    const full = path.join(dir, entry);
    return statSync(full).isDirectory() ? walk(full) : [full];
  });
}

const created = [];
const kept = [];

/** Renders every *.tmpl under `templateDir` into `targetDir`, keeping sub-folders. */
function render(templateDir, targetDir) {
  for (const template of walk(templateDir)) {
    if (!template.endsWith('.tmpl')) continue;
    const relative = fill(path.relative(templateDir, template).replace(/\.tmpl$/, ''));
    const target = path.join(OUT, targetDir, relative);
    const shown = path.relative(OUT, target);
    if (existsSync(target)) {
      kept.push(shown);
      continue;
    }
    mkdirSync(path.dirname(target), { recursive: true });
    writeFileSync(target, fill(readFileSync(template, 'utf8')));
    created.push(shown);
  }
}

const wantPython = flags.size === 0 || flags.has('--python');
const wantWeb = flags.size === 0 || flags.has('--web');
const notes = [];

if (wantPython) {
  const moduleInit = path.join(OUT, 'lessons', moduleId, '__init__.py');
  if (!existsSync(moduleInit)) {
    mkdirSync(path.dirname(moduleInit), { recursive: true });
    writeFileSync(moduleInit, `"""Module ${values.moduleNumber}: ${values.moduleTitle}."""\n`);
    created.push(path.relative(OUT, moduleInit));
  }
  render(path.join(TEMPLATES, 'python'), `lessons/${lessonId}`);
}

if (wantWeb) {
  if (!existsSync(path.join(OUT, 'web', 'src'))) {
    notes.push('web/ does not exist in this checkout; merge the trunk and run this command again.');
  } else {
    // templates/web mirrors web/src. The piece goes into the lesson's component folder: a Scene on
    // a timeline for a star lesson (it will be captured), a plain instrument for the others.
    render(path.join(TEMPLATES, 'web'), 'web/src');
    render(
      path.join(TEMPLATES, lesson.star ? 'piece-star' : 'piece-plain'),
      `web/src/lessons/${lessonId}`,
    );
  }
}

// Leave the new files exactly as the formatters want them, so the first check is green.
if (created.length) {
  if (OUT === ROOT)
    spawnSync('node', ['scripts/format.mjs', ...created], { cwd: ROOT, stdio: 'ignore' });
}

for (const file of created) console.log(`  created  ${file}`);
for (const file of kept) console.log(`  exists   ${file}`);
for (const note of notes) console.log(`\n  note: ${note}`);
console.log(`
${lesson.title} (${lessonId}), block ${lesson.block}${lesson.star ? ', star piece' : ''}
Next:
  1. uv run python -m ${values.pythonPath}.export     writes the data the scaffolded piece loads
  2. Replace every TODO(scaffold): grep -rn "TODO(scaffold)" lessons/${lessonId} web/src/content/lessons/${lessonId}.mdx web/src/lessons/${lessonId}
  3. pnpm check:lesson ${lessonId} --fast     while you work
  4. pnpm check:lesson ${lessonId} --block ${lesson.block}     before you push
The page starts as \`status: draft\`: it is left out of the production build until you set \`ready\`.
The step-by-step is the build-lesson skill; the golden example is m01_learning_from_data/l01_linear_regression.`);
