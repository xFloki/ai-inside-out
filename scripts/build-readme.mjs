#!/usr/bin/env node
// Regenerates the parts of README.md that are derived from the repository:
// the board of module tiles, the progress line and the course map.
//
//   node scripts/build-readme.mjs          rewrite the regions between <!-- name:start --> and <!-- name:end -->
//   node scripts/build-readme.mjs --check  exit 1 if README.md is out of date
//
// The tiles are SVG files in docs/readme/, drawn by scripts/readme_board.py. This script fails when a
// tile no longer matches its module, and says how to draw them again.
//
// Sources: curriculum.json (modules, lessons, stars), the lesson pages' frontmatter (status),
// lessons/<id>/ (code exists).
// The integrator runs it after merging; nobody edits those regions by hand.

import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import {
  ROOT,
  SITE_URL,
  allLessons,
  lessonUrlPath,
  loadCurriculum,
  stripPrefix,
} from './lib/curriculum.mjs';

const exists = (relative) => existsSync(path.join(ROOT, relative));

function pageStatus(lessonId) {
  const file = path.join(ROOT, 'web/src/content/lessons', `${lessonId}.mdx`);
  if (!existsSync(file)) return null;
  const match = /^status:\s*["']?(\w+)/m.exec(readFileSync(file, 'utf8').split(/^---$/m)[1] ?? '');
  return match ? match[1] : 'draft';
}

const lessons = allLessons().map((lesson) => {
  const status = pageStatus(lesson.id);
  const hasCode = exists(`lessons/${lesson.id}/README.md`);
  const built = status === 'ready' || status === 'reviewed';
  return { ...lesson, status, hasCode, built };
});

// ---------------------------------------------------------------------------- stats
const main = lessons.filter((l) => !l.optional);
const built = main.filter((l) => l.built).length;
const withCode = main.filter((l) => l.hasCode).length;
const nice = lessons.filter((l) => l.optional && l.built).length;
const complete = built === main.length && withCode === main.length;
const total = built + nice;
const optional = nice ? ` ${nice} are optional, marked "nice to know".` : '';
const stats = complete
  ? `**${total} lessons in ${loadCurriculum().modules.length} modules**, each with its interactive page, its code and its tests.${optional} Open a module to see its lessons.`
  : `**${built} of ${main.length} lessons** have their interactive page, and ${withCode} have runnable code and tests. Lessons not built yet are listed as planned.${optional}`;

// ---------------------------------------------------------------------------- board
// Five tiles per row on a computer and two on a phone: the first tile of a row names the stage.
const STAGES = [
  'Start with the ideas',
  'Meet the language model',
  'Go wider',
  'Build for real',
  'Take a detour',
];
const DETOURS = [
  ['routes', 'routes/', 'Pick a route, if time is short'],
  ['tests', 'tests/', 'Final tests'],
  ['ghost-driver', 'build/ghost-driver/', 'Ghost driver, a racing game lab'],
  ['bank-statement', 'build/bank-statement/', 'Bank statement, an everyday project'],
];
const link = (file, url, alt) =>
  `<a href="${SITE_URL}/${url}"><img src="docs/readme/${file}.svg" alt="${alt}" width="160"></a>`;
const stage = (n) =>
  `<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/stage-${n}-dark.svg"><img src="docs/readme/stage-${n}-light.svg" alt="${STAGES[n]}:" width="160"></picture>`;

const outdated = [];
const tiles = loadCurriculum().modules.map((module, n) => {
  const own = lessons.filter((l) => l.module.id === module.id);
  const label = `${module.title}, ${own.length} lessons`;
  const file = path.join(ROOT, 'docs/readme', `${module.id}.svg`);
  if (!existsSync(file) || !readFileSync(file, 'utf8').includes(`aria-label="${label}"`))
    outdated.push(module.id);
  const url = lessonUrlPath(own[0].id)
    .replace(/^\//, '')
    .replace(/[^/]+\/$/, '');
  return link(module.id, url, `Module ${n}: ${label}`);
});
if (outdated.length || tiles.length !== 16) {
  console.error(
    `build-readme: the board does not match curriculum.json (${outdated.join(', ') || `${tiles.length} modules`}). Draw it again:\n` +
      '  uv run --no-project --with fonttools --with brotli python scripts/readme_board.py\n' +
      'A new module also needs a drawing, a color and a place on the board there and here.',
  );
  process.exit(1);
}
const rows = [0, 1, 2, 3].map((n) => [stage(n), ...tiles.slice(n * 4, n * 4 + 4)]);
rows.push([stage(4), ...DETOURS.map(([file, url, alt]) => link(file, url, alt))]);
const board = [
  '<p align="center">',
  '<b>Learn how AI works by opening it up.</b><br>',
  `A free course for curious people who can read a little code: ${total} lessons you can play with.`,
  '</p>',
  '',
  '<p align="center">',
  `<a href="${SITE_URL}/"><b>Open&nbsp;the&nbsp;course</b></a> &nbsp;·&nbsp;`,
  '<a href="#quick-start"><b>Run&nbsp;the&nbsp;code</b></a> &nbsp;·&nbsp;',
  `<a href="#the-course"><b>All&nbsp;${total}&nbsp;lessons</b></a>`,
  '</p>',
  '',
  `<p align="center">New here? Start with 0. In a hurry? <a href="${SITE_URL}/routes/">Pick&nbsp;a&nbsp;route</a>.</p>`,
  '',
  '<p align="center">',
  ...rows.flat(),
  '</p>',
].join('\n');

// ----------------------------------------------------------------------- course map
const mark = (l) => (l.built ? '●' : l.hasCode || l.status ? '◐' : '○');
const sections = loadCurriculum().modules.map((module) => {
  const rows = lessons
    .filter((l) => l.module.id === module.id)
    .map((l) => {
      const title = `${l.star ? '★ ' : ''}${l.title}${l.optional ? ' (nice to know)' : ''}`;
      const page = l.built
        ? `[open](${SITE_URL}${lessonUrlPath(l.id)})`
        : l.status
          ? 'draft'
          : 'planned';
      const code = l.hasCode
        ? `[code](lessons/${l.id}/)`
        : exists(`lessons/${l.id}`)
          ? 'in progress'
          : 'planned';
      return `| ${mark(l)} | ${title} | ${l.summary} | ${page} | ${code} |`;
    });
  const number = Number(module.id.slice(1, 3));
  const own = lessons.filter((l) => l.module.id === module.id);
  const done = own.filter((l) => l.built).length;
  const count = done === own.length ? `${done} lessons` : `${done} of ${own.length} lessons`;
  return [
    '<details>',
    `<summary><b>${number}. ${module.title}</b> · ${module.summary} <sub>(${count})</sub></summary>`,
    '',
    '|  | Lesson | You will understand | Page | Code |',
    '| --- | --- | --- | --- | --- |',
    ...rows,
    '',
    '</details>',
  ].join('\n');
});
const legend = `${complete ? '' : '● built  ◐ in progress  ○ planned  '}★ has an animation you can also watch in the lesson's README`;
const courseMap = `${legend}\n\n${sections.join('\n\n')}`;

// ------------------------------------------------------------------------------ write
const file = path.join(ROOT, 'README.md');
const original = readFileSync(file, 'utf8');
let text = original;
for (const [name, content] of Object.entries({ board, stats, 'course-map': courseMap })) {
  const pattern = new RegExp(`(<!-- ${name}:start -->)[\\s\\S]*?(<!-- ${name}:end -->)`);
  if (!pattern.test(text)) {
    console.error(
      `build-readme: README.md has no <!-- ${name}:start --> … <!-- ${name}:end --> region.`,
    );
    process.exit(2);
  }
  text = text.replace(pattern, (_, start, end) => `${start}\n${content}\n${end}`);
}
void stripPrefix;

if (process.argv.includes('--check')) {
  if (text !== original) {
    console.error('README.md is out of date. Run `node scripts/build-readme.mjs`.');
    process.exit(1);
  }
  process.exit(0);
}
if (text !== original) writeFileSync(file, text);
console.log(
  `README.md: ${built}/${main.length} lessons built, ${withCode} with code, ${tiles.length} module tiles${text === original ? ' (unchanged)' : ''}.`,
);
