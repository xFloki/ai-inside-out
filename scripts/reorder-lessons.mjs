#!/usr/bin/env node
// Put the lessons of one or more modules in a new order, and renumber them to match.
//
//   node scripts/reorder-lessons.mjs scripts/reorder.json --dry-run    list what would change
//   node scripts/reorder-lessons.mjs scripts/reorder.json              do it, on a clean tree
//
// The JSON file gives, for each module, its lessons in the new order under their present names:
//
//   { "modules": { "m07_rag": ["l01_rag_from_scratch", "l07_text_from_files", "l02_chunking", …] },
//     "sentences": [{ "file": "…", "from": "of lesson 4,", "to": "of lesson 5," }] }
//
// The second lesson of the list becomes l02, and so on. That changes the folders (git mv), the ids in
// every tracked text file, the course map (curriculum.json, web/src/data/curriculum.ts), `order` in
// the front matter, and "lesson N" at the top of the READMEs. All ids change in one pass, so
// l02 -> l03 never chains into l03 -> l04. Page addresses stay: they never contained the number.
//
// It stops with an error when the list does not fit the repository (for example because it has
// already run) or when an old id is left at the end. Prose that says "lesson 4" cannot be changed
// safely by a program: the script lists it. Put the ones that need it in "sentences".
//
// Afterwards: node scripts/build-readme.mjs, pnpm format, then pnpm check.

import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { ROOT } from './lib/curriculum.mjs';

const git = (...args) =>
  execFileSync('git', args, { cwd: ROOT, encoding: 'utf8', maxBuffer: 1 << 28 });
const at = (file) => path.join(ROOT, file);
const escape = (text) => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

function die(message) {
  console.error(`reorder-lessons: ${message}`);
  process.exit(1);
}

const dry = process.argv.includes('--dry-run');
const input = process.argv.slice(2).find((arg) => !arg.startsWith('--'));
if (!input) die('usage: node scripts/reorder-lessons.mjs <order.json> [--dry-run]');
const plan = JSON.parse(readFileSync(path.resolve(input), 'utf8'));
const skip = new Set(['scripts/reorder-lessons.mjs', path.relative(ROOT, path.resolve(input))]);

// --- the old and the new name of every lesson that moves
const map = JSON.parse(readFileSync(at('curriculum.json'), 'utf8'));
const moves = []; // { module, from, to }
for (const [moduleId, order] of Object.entries(plan.modules)) {
  const module =
    map.modules.find((m) => m.id === moduleId) ?? die(`there is no module ${moduleId}.`);
  const present = module.lessons.map((lesson) => lesson.id.split('/')[1]);
  if ([...present].sort().join() !== [...order].sort().join()) {
    die(
      `the list for ${moduleId} is not the lessons it has now. Has this already run?\n` +
        `  now:  ${present.join(', ')}\n  list: ${order.join(', ')}`,
    );
  }
  order.forEach((from, i) => {
    const to = from.replace(/^([a-z])\d+/, (_, letter) => letter + String(i + 1).padStart(2, '0'));
    if (to !== from) moves.push({ module: moduleId, from, to });
  });
}
if (!moves.length) die('every lesson is already in this order.');
const byName = new Map();
for (const move of moves) {
  if (byName.has(move.from)) die(`two modules have a lesson called ${move.from}.`);
  byName.set(move.from, move.to);
}
for (const name of map.modules.flatMap((m) => m.lessons.map((l) => l.id))) {
  const [module, lesson] = name.split('/');
  if (byName.has(lesson) && !plan.modules[module])
    die(`${name} has the same name as one that moves.`);
}
if (!dry && git('status', '--porcelain').trim()) {
  die('the working tree has changes. Commit them first, so that a bad run can be thrown away.');
}

// --- text: every id at once
const oldNames = [...byName.keys()].map(escape).join('|');
const ids = new RegExp(`(?<![A-Za-z0-9])(${oldNames})(?![a-z0-9_])`, 'g');
// Notes also say "m07 l02" and "m07 l02 to l06".
const shortForms = Object.keys(plan.modules).map((moduleId) => {
  const numbers = new Map(
    moves.filter((m) => m.module === moduleId).map((m) => [m.from.slice(0, 3), m.to.slice(0, 3)]),
  );
  const one = String.raw`[lc]\d\d\b(?!_)`;
  const pattern = new RegExp(
    String.raw`\b${moduleId.slice(0, 3)}[ /]${one}(?:(?:, and |, | to | and | or |–)${one})*`,
    'g',
  );
  return (text) =>
    text.replace(pattern, (all) => all.replace(/\b[lc]\d\d\b/g, (n) => numbers.get(n) ?? n));
});
const renumber = (text) =>
  shortForms.reduce(
    (result, change) => change(result),
    text.replace(ids, (name) => byName.get(name)),
  );

const read = (file) => {
  const bytes = readFileSync(at(file));
  return bytes.includes(0) ? null : bytes.toString('utf8'); // null: images, tensors, PDFs
};
const tracked = () =>
  git('ls-files', '-z')
    .split('\0')
    .filter((file) => file && !skip.has(file) && existsSync(at(file)));
const changed = new Map();
for (const file of tracked()) {
  const before = read(file);
  if (before === null) continue;
  const after = renumber(before);
  if (after !== before) changed.set(file, after);
}
const edit = (file, change) => {
  const before = changed.get(file) ?? read(file);
  const after = change(before);
  if (after === before) die(`nothing to change in ${file}: has its format changed?`);
  changed.set(file, after);
};

// --- the course map: number and place
edit('curriculum.json', (text) => {
  const next = JSON.parse(text);
  for (const moduleId of Object.keys(plan.modules)) {
    const { lessons } = next.modules.find((m) => m.id === moduleId);
    const place = plan.modules[moduleId].map((name) => `${moduleId}/${byName.get(name) ?? name}`);
    lessons.sort((a, b) => place.indexOf(a.id) - place.indexOf(b.id));
    lessons.forEach((lesson, i) => (lesson.order = i + 1));
  }
  return `${JSON.stringify(next, null, 2)}\n`;
});
edit('web/src/data/curriculum.ts', (text) => {
  for (const [moduleId, order] of Object.entries(plan.modules)) {
    const names = order.map((name) => byName.get(name) ?? name);
    const start = text.search(new RegExp(`'${moduleId}'`));
    // One row per lesson: ['l02_chunking', …], on several lines or on one.
    const rows = names.map((name) => {
      const row = new RegExp(
        String.raw`\n {6}\[\s*'${name}',(?:[^\n]*\],(?=\n)|[\s\S]*?\n {6}\],)`,
      );
      const found = text.slice(start).match(row);
      if (!found) die(`no row for ${moduleId}/${name} in web/src/data/curriculum.ts`);
      return { at: start + found.index, text: found[0] };
    });
    const first = Math.min(...rows.map((row) => row.at));
    const last = Math.max(...rows.map((row) => row.at + row.text.length));
    if (last - first !== rows.reduce((sum, row) => sum + row.text.length, 0)) {
      die(`the rows of ${moduleId} in web/src/data/curriculum.ts are not next to each other.`);
    }
    text = text.slice(0, first) + rows.map((row) => row.text).join('') + text.slice(last);
  }
  return text;
});

// --- front matter and READMEs
for (const { module, from, to } of moves) {
  const order = Number(to.slice(1, 3));
  const page = `web/src/content/lessons/${module}/${from}.mdx`;
  if (existsSync(at(page))) edit(page, (text) => text.replace(/^order: \d+/m, `order: ${order}`));
  // "> Module 7, … · lesson 4 · …" or "Lesson 5 of 6 in …", near the top. Some READMEs have neither.
  const readme = `lessons/${module}/${from}/README.md`;
  if (existsSync(at(readme))) {
    const text = changed.get(readme) ?? read(readme);
    const [head, ...rest] = text.split(/(?=\n## )/);
    const next = head.replace(/(\blesson )\d+(?=( of \d+| ·))/i, `$1${order}`);
    if (next !== head) changed.set(readme, [next, ...rest].join(''));
  }
}
for (const { file, from, to } of plan.sentences ?? []) {
  edit(file, (text) => text.replace(from, to));
}

// --- prose a person has to look at
const settled = (plan.sentences ?? []).map((sentence) => sentence.to);
const suspects = tracked().flatMap((file) => {
  if (!Object.keys(plan.modules).some((moduleId) => file.includes(`/${moduleId}/`))) return [];
  if (!/\.(md|mdx|py|ts|svelte|java)$/.test(file)) return [];
  return (changed.get(file) ?? read(file)).split('\n').flatMap((line, i) => {
    const found = /\blessons? \d/i.test(line) && !/^> Module \d|\blesson \d+ of \d+/i.test(line);
    return found && !settled.some((s) => line.includes(s))
      ? [`${file}:${i + 1}: ${line.trim()}`]
      : [];
  });
});

const summary = moves.map((m) => `  ${m.module}/${m.from} -> ${m.to}`).join('\n');
console.log(
  `${changed.size} files ${dry ? 'would change' : 'change'}; lessons that move:\n${summary}`,
);
if (suspects.length) {
  console.log('\nThese lines name a lesson by its number. Check them by hand:');
  console.log(suspects.map((line) => `  ${line.slice(0, 200)}`).join('\n'));
}
if (dry) process.exit(0);

// A leftover folder at the new name (caches, usually) would make git put the lesson inside it.
const taken = moves
  .map(({ module, to }) => `lessons/${module}/${to}`)
  .filter((path) => existsSync(at(path)) && !git('ls-files', path).trim());
if (taken.length) die(`remove these leftover folders first:\n  ${taken.join('\n  ')}`);

for (const [file, text] of changed) writeFileSync(at(file), text);

// --- folders: through a temporary name, because l03 is taken until it has moved itself
const places = ['lessons', 'web/src/lessons', 'web/public/data', 'web/public/media'];
const renames = moves.flatMap(({ module, from, to }) =>
  [
    ...places.map((place) => [`${place}/${module}/${from}`, `${place}/${module}/${to}`]),
    [from, to].map((name) => `web/src/content/lessons/${module}/${name}.mdx`),
  ].filter(([old]) => git('ls-files', old).trim()),
);
for (const [from, to] of renames) git('mv', from, `${to}.moving`);
for (const [, to] of renames) git('mv', `${to}.moving`, to);
git('add', '-u');

// --- nothing old may be left. A new id can equal no old one, because the names differ.
const old = new RegExp(ids.source);
const left = tracked().filter((file) => old.test(file) || old.test(read(file) ?? ''));
if (left.length) die(`old ids are left in:\n  ${left.join('\n  ')}`);
console.log(
  `\n${renames.length} folders and pages moved. Next: node scripts/build-readme.mjs, pnpm format, pnpm check.`,
);
