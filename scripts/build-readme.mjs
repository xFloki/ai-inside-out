#!/usr/bin/env node
// Regenerates the parts of README.md that are derived from the repository:
// the progress line, the gallery of captured GIFs and the course map.
//
//   node scripts/build-readme.mjs          rewrite the regions between <!-- name:start --> and <!-- name:end -->
//   node scripts/build-readme.mjs --check  exit 1 if README.md is out of date
//
// Sources: curriculum.json (modules, lessons, stars), the lesson pages' frontmatter (status),
// lessons/<id>/ (code exists) and web/public/media/<id>/*.gif (captured media).
// The integrator runs it after merging; nobody edits those regions by hand.

import { existsSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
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

function gifsOf(lessonId) {
  const dir = path.join(ROOT, 'web/public/media', lessonId);
  if (!existsSync(dir)) return [];
  return readdirSync(dir)
    .filter((f) => f.endsWith('.gif'))
    .sort()
    .map((f) => `web/public/media/${lessonId}/${f}`);
}

const lessons = allLessons().map((lesson) => {
  const status = pageStatus(lesson.id);
  const hasCode = exists(`lessons/${lesson.id}/README.md`);
  const built = status === 'ready' || status === 'reviewed';
  return { ...lesson, status, hasCode, built, gifs: gifsOf(lesson.id) };
});

// ---------------------------------------------------------------------------- stats
const main = lessons.filter((l) => !l.optional);
const built = main.filter((l) => l.built).length;
const reviewed = main.filter((l) => l.status === 'reviewed').length;
const withCode = main.filter((l) => l.hasCode).length;
const nice = lessons.filter((l) => l.optional && l.built).length;
const stats =
  `**${built} of ${main.length} lessons** have their interactive page (${reviewed} of them passed the full review loop), ` +
  `and ${withCode} have runnable code and tests. Lessons not built yet are listed as planned.` +
  (nice
    ? ` ${nice} more ${nice === 1 ? 'is' : 'are'} nice to know: optional, last in their module.`
    : '');

// -------------------------------------------------------------------------- gallery
// One picture per stop of the course, in course order, so that the first screen of the README shows
// its whole range. If one is missing, the next captured lessons fill its place.
const PICKS = [
  'm01_learning_from_data/l01_linear_regression',
  'm02_neural_networks/l03_backprop',
  'm03_text_to_numbers/l02_word_embeddings',
  'm04_transformer/l01_attention_intuition',
  'm04_transformer/l05_build_a_gpt',
  'm05_llms/l04_fine_tuning_lora',
  'm07_rag/l04_vector_search',
  'm08_agents/l08_agent_graphs',
  'm09_generative_media/l03_diffusion',
  'm10_reinforcement_learning/l01_q_learning',
  'm11_beyond_transformers/l02_text_diffusion',
  'm13_capstones/c05_secret_word',
];
const captured = lessons.filter((l) => l.built && l.gifs.length);
const chosen = new Set(
  [
    ...captured.filter((l) => PICKS.includes(l.id)),
    ...captured.filter((l) => !PICKS.includes(l.id)),
  ].slice(0, PICKS.length),
);
const featured = captured.filter((l) => chosen.has(l));
let gallery = '';
if (featured.length) {
  const cells = featured.map(
    (l) =>
      `<td width="33%" valign="top"><a href="${SITE_URL}${lessonUrlPath(l.id)}"><img src="${l.gifs[0]}" alt="${l.title}: animated capture of the interactive piece" width="100%"></a><br><sub><b>${l.title}</b><br>${l.summary}</sub></td>`,
  );
  const rows = [];
  for (let i = 0; i < cells.length; i += 3)
    rows.push(`<tr>\n${cells.slice(i, i + 3).join('\n')}\n</tr>`);
  gallery = `<table>\n${rows.join('\n')}\n</table>\n\n<sub>Every animation above is a capture of a piece you can play with on the site, made with \`pnpm capture\`.</sub>`;
} else {
  gallery = '_Captured animations of the interactive pieces appear here as lessons are finished._';
}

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
  // Optional lessons are listed, but a module is complete without them.
  const main = lessons.filter((l) => l.module.id === module.id && !l.optional);
  const done = main.filter((l) => l.built).length;
  return [
    `<details${done ? ' open' : ''}>`,
    `<summary><b>${number}. ${module.title}</b> · ${module.summary} <sub>(${done}/${main.length})</sub></summary>`,
    '',
    '|  | Lesson | You will understand | Page | Code |',
    '| --- | --- | --- | --- | --- |',
    ...rows,
    '',
    '</details>',
  ].join('\n');
});
const courseMap = `● built  ◐ in progress  ○ planned  ★ has a star piece (captured as an animation)\n\n${sections.join('\n\n')}`;

// ------------------------------------------------------------------------------ write
const file = path.join(ROOT, 'README.md');
const original = readFileSync(file, 'utf8');
let text = original;
for (const [name, content] of Object.entries({ stats, gallery, 'course-map': courseMap })) {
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
  `README.md: ${built}/${main.length} lessons built, ${withCode} with code, ${featured.length} GIF(s) in the gallery${text === original ? ' (unchanged)' : ''}.`,
);
