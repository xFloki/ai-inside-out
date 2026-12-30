#!/usr/bin/env node
// The lesson doctor: a structural linter for lessons.
//
//   node scripts/check-lessons.mjs                       every lesson that has any file
//   node scripts/check-lessons.mjs <lessonId> [...]      only those lessons
//   node scripts/check-lessons.mjs --block B04           also: this branch only changed B04's paths
//                                                          (a thread with two blocks: --block B01,B17)
//   node scripts/check-lessons.mjs --files <path> [...]  the lessons those files belong to (commit hook)
//   node scripts/check-lessons.mjs --block B04 --changed <path> [...]   ownership of exactly these files
//   node scripts/check-lessons.mjs --rules               list every rule
//
// Options: --base <git ref>   what --block compares against (default: the trunk)
//          --root <dir>       run against another checkout (used by the doctor's own tests)
//          --quiet            print errors only
//
// Every finding names the file, the rule and how to fix it. Errors fail the run; warnings do not.
// A line can opt out of one rule with a reason, and reviewers read those reasons:
//     // doctor-allow raw-color: canvas gradient stops need numeric values
// Rules are documented in docs/CONVENTIONS.md; change both together.

import { execFileSync } from 'node:child_process';
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

// ------------------------------------------------------------------ configuration

const MB = 1024 * 1024;
const MAX_DATA_FILE = 5 * MB;
const MAX_DATA_LESSON = 15 * MB;
const MAX_GIF = 4 * MB;
const MAX_MEDIA_FILE = 8 * MB;
const MAX_MEDIA_LESSON = 24 * MB;
const WORDS_MIN = 900;
const WORDS_MAX = 1800;
/** <Optional> sections are counted apart from the page. */
const OPTIONAL_MAX = 2;
const OPTIONAL_WORDS_MAX = 300;
const SUMMARY_MAX = 220;
const TRUNK = 'origin/claude/project-thread-dj56k0';

const LESSON_ID = /^m\d{2}_[a-z0-9_]+\/[lc]\d{2}_[a-z0-9_]+$/;
const LESSON_ID_ANYWHERE = /\bm\d{2}_[a-z0-9_]+\/[lc]\d{2}_[a-z0-9_]+\b/g;
const FRONTMATTER_REQUIRED = [
  'title',
  'summary',
  'module',
  'order',
  'block',
  'level',
  'prerequisites',
  'status',
  'updated',
];
const FRONTMATTER_OPTIONAL = ['minutes'];
const LEVELS = ['intro', 'core', 'advanced'];
const STATUSES = ['draft', 'ready', 'reviewed'];

// The anatomy of a lesson page: these h2 headings, in this order (docs/CONVENTIONS.md, section 7).
// The hook has no heading: it is whatever comes before the first h2.
const SECTIONS = [
  { name: 'The idea in one sentence', pattern: /^the idea in one sentence$/i },
  { name: 'Intuition', pattern: /^intuition\b/i },
  { name: 'Inside', pattern: /^inside\b/i },
  { name: 'Code', pattern: /^code\b/i },
  { name: 'Pitfalls', pattern: /^pitfalls\b/i },
  { name: 'Check yourself', pattern: /^check yourself$/i },
  { name: 'Go deeper', pattern: /^go deeper$/i },
];

// Lessons whose curriculum entry says "Code: none".
const NO_PYTHON = new Set(['m00_start_here/l01_map_of_ai']);

// Paths a block owns beyond its lessons (docs/PLAN.md, section 8).
const EXTRA_OWNERSHIP = {
  B04: [
    /^web\/src\/lessons\/m04_transformer\/_shared\/gpt[^/]*$/,
    /^web\/src\/lessons\/m04_transformer\/_shared\/gpt\//,
  ],
  // B06 also keeps the shared files of module 15, whose first lesson belongs to another block.
  B06: [
    /^lessons\/common\/llm[^/]*\.py$/,
    /^lessons\/common\/test_llm[^/]*\.py$/,
    /^lessons\/m15_ai_engineering\/(README\.md|__init__\.py)$/,
  ],
  // The Java module is one Maven reactor: its parent pom and helper module belong to its block.
  B22: [/^lessons\/m14_java_ai\//],
  // FV is the visual layer (prose patterns, lesson shell, landing page). It shares web/ with FW;
  // the two threads agreed the file split between themselves.
  FV: [/^web\//, /^docs\/(DESIGN|PATTERNS)\.md$/, /^docs\/research\//],
};
// Blocks that own no lesson of their own.
const PLATFORM_BLOCKS = ['FV'];
// Commit subjects that may touch shared files (the "smallest fix" rule).
const SHARED_FIX = /^fix\((kit|harness|web|docs)\)!?: /;

// File names that would shadow the standard library when a script is run by path.
const STDLIB_SHADOWS = new Set(
  `abc argparse array ast asyncio base64 bisect builtins calendar cmath code codecs collections
   copy csv ctypes dataclasses datetime decimal difflib dis email enum fractions functools glob
   gzip hashlib heapq html http inspect io itertools json keyword linecache logging math numbers
   operator os pathlib pickle platform pprint profile queue random re secrets select shutil signal
   socket sqlite3 statistics string struct symbol sys tempfile test textwrap threading time
   timeit token tokenize trace types typing unittest uuid warnings weakref zipfile zlib`.split(
    /\s+/,
  ),
);

// American spelling, so prose matches identifiers and papers (`tokenizer`, `normalize`, `color`).
const BRITISH_STEMS =
  `tokenis normalis regularis quantis optimis generalis visualis initialis parallelis
  vectoris summaris memoris minimis maximis organis recognis standardis specialis randomis penalis
  linearis discretis factoris categoris characteris realis utilis customis serialis synchronis
  prioritis binaris diagonalis orthogonalis marginalis`.split(/\s+/);
const BRITISH_WORDS = {
  colour: 'color',
  colours: 'colors',
  coloured: 'colored',
  behaviour: 'behavior',
  behaviours: 'behaviors',
  neighbour: 'neighbor',
  neighbours: 'neighbors',
  neighbouring: 'neighboring',
  neighbourhood: 'neighborhood',
  favour: 'favor',
  favourite: 'favorite',
  centre: 'center',
  centres: 'centers',
  centred: 'centered',
  labelled: 'labeled',
  labelling: 'labeling',
  modelling: 'modeling',
  modelled: 'modeled',
  maths: 'math',
  grey: 'gray',
  licence: 'license',
  analyse: 'analyze',
  analysed: 'analyzed',
  analysing: 'analyzing',
  emphasise: 'emphasize',
  emphasised: 'emphasized',
  artefact: 'artifact',
  artefacts: 'artifacts',
  catalogue: 'catalog',
  whilst: 'while',
  learnt: 'learned',
  travelling: 'traveling',
  cancelled: 'canceled',
  programme: 'program',
  defence: 'defense',
  fulfil: 'fulfill',
};
const SPELLING = new RegExp(
  `\\b(?:(${BRITISH_STEMS.join('|')})(e|ed|es|er|ers|ing|ation|ations|able)|(${Object.keys(BRITISH_WORDS).join('|')}))\\b`,
  'gi',
);
const HYPE =
  /\b(revolutionary|game-?chang(?:er|ing)|mind-?blowing|magical(?:ly)?|obviously|trivially|seamless(?:ly)?|supercharge[sd]?|unleash(?:es|ed)?|cutting-edge|blazing(?:ly)?|delve[sd]?|effortless(?:ly)?)\b/gi;

const RULES = {
  'curriculum-sync':
    'curriculum.json and web/src/data/curriculum.ts list the same lessons and blocks',
  'unknown-lesson': 'every lesson folder and page is a lesson id from curriculum.json',
  'python-structure': 'a lesson folder has __init__.py, README.md and at least one test_*.py',
  'java-structure':
    'a Java lesson is a Maven module with pom.xml, README.md, code and a *Test.java, and no target/',
  'python-names': 'no file or folder shadows a standard-library module',
  'python-imports': 'a lesson imports only itself, lessons.common and third-party packages',
  'export-data': 'data on disk comes from an export.py, and an export.py has data on disk',
  'data-format': 'data files were written by lessons.common.export',
  'data-budget': 'at most 5 MB per data file and 15 MB per lesson',
  'media-budget': 'GIFs under 4 MB, other media under 8 MB, 24 MB per lesson',
  readme: 'the lesson README has a title, a link to the page and a "Run it" section',
  'star-media': 'a finished star lesson has captured media and its README embeds the GIF',
  frontmatter: 'the page frontmatter has exactly the agreed fields with valid values',
  sections: 'the page has the anatomy headings, in order',
  'has-piece': 'the page has at least one interactive piece',
  'hands-on': 'a finished page has a hands-on exercise and questions for the module test',
  'code-from-repo': 'every CodeFromRepo points at an existing file and region',
  'word-count': `a finished page has ${WORDS_MIN} to ${WORDS_MAX} words of prose`,
  optional: `at most ${OPTIONAL_MAX} <Optional> sections a page, of ${OPTIONAL_WORDS_MAX} words each`,
  'lesson-links': 'lesson ids mentioned on a page exist, and links go to pages that are built',
  'page-python': 'a finished page has its Python folder, tests and README',
  'raw-color': 'lesson components use design tokens, never raw color values',
  'unknown-token': 'every var(--token) used by a lesson exists in the design tokens',
  'base-path': 'links, assets and fetches go through the base-path helpers',
  'cross-imports': 'lesson web code imports only itself, its module _shared, the kit and lib/core',
  'svelte-runes': 'Svelte components use runes, not Svelte 4 syntax',
  'remote-url': 'lesson code loads nothing from other hosts at runtime',
  'wall-clock': 'scenes are a function of time or step, not of timers',
  'scaffold-todo': 'no TODO(scaffold) placeholders are left in a finished lesson',
  spelling: 'prose uses American spelling, like the code and the papers (tokenization, color)',
  voice: 'prose avoids hype words, exclamation marks and emoji (docs/WRITING.md)',
  ownership: 'the branch only changed files its block owns',
};

// ------------------------------------------------------------------------- set-up

const argv = process.argv.slice(2);
const options = {
  lessons: [],
  block: null,
  base: null,
  root: null,
  quiet: false,
  files: null,
  changed: null,
};
for (let i = 0; i < argv.length; i++) {
  const a = argv[i];
  if (a === '--block') options.block = argv[++i];
  else if (a === '--base') options.base = argv[++i];
  else if (a === '--root') options.root = argv[++i];
  else if (a === '--quiet') options.quiet = true;
  else if (a === '--changed')
    ((options.changed = argv.slice(i + 1).filter((f) => !f.startsWith('-'))), (i = argv.length));
  else if (a === '--files')
    ((options.files = argv.slice(i + 1).filter((f) => !f.startsWith('-'))), (i = argv.length));
  else if (a === '--rules') {
    for (const [rule, text] of Object.entries(RULES)) console.log(`${rule.padEnd(18)} ${text}`);
    process.exit(0);
  } else if (a.startsWith('-')) usage(`unknown option ${a}`);
  else
    options.lessons.push(
      a
        .replace(/\\/g, '/')
        .replace(/^(\.\/)?lessons\//, '')
        .replace(/\.mdx$/, '')
        .replace(/\/+$/, ''),
    );
}

function usage(message) {
  console.error(
    `check-lessons: ${message}\nSee the header of scripts/check-lessons.mjs for usage.`,
  );
  process.exit(2);
}

const ROOT = path.resolve(
  options.root ?? path.join(path.dirname(fileURLToPath(import.meta.url)), '..'),
);
const abs = (...parts) => path.join(ROOT, ...parts);
const read = (relative) => readFileSync(abs(relative), 'utf8');
const exists = (relative) => existsSync(abs(relative));
const isDir = (relative) => exists(relative) && statSync(abs(relative)).isDirectory();

function listDir(relative) {
  return isDir(relative) ? readdirSync(abs(relative)).sort() : [];
}

/** Every file under a folder, as repo-relative posix paths. Skips caches. */
function walk(relative) {
  const out = [];
  for (const entry of listDir(relative)) {
    if (['__pycache__', 'node_modules', '.DS_Store', 'target'].includes(entry)) continue;
    const child = `${relative}/${entry}`;
    if (isDir(child)) out.push(...walk(child));
    else out.push(child);
  }
  return out;
}

let YAML;
try {
  YAML = (await import('yaml')).default;
} catch {
  console.error(
    'check-lessons: the "yaml" package is missing. Run `pnpm install` at the repo root (or `pnpm run setup`).',
  );
  process.exit(2);
}

if (!exists('curriculum.json')) usage(`no curriculum.json in ${ROOT}`);
const curriculum = JSON.parse(read('curriculum.json'));
const lessonsById = new Map();
const moduleIds = new Set();
for (const module of curriculum.modules) {
  moduleIds.add(module.id);
  for (const lesson of module.lessons)
    lessonsById.set(lesson.id, { ...lesson, moduleId: module.id });
}
const courseOrder = [...lessonsById.keys()];

if (options.files) {
  // Map file paths to the lessons they belong to; files outside any lesson are ignored.
  const ids = new Set();
  for (const file of options.files) {
    const relative = path.relative(ROOT, path.resolve(file)).split(path.sep).join('/');
    const match =
      /^(?:lessons|web\/src\/content\/lessons|web\/src\/lessons|web\/public\/(?:data|media))\/(m\d{2}_[a-z0-9_]+\/[lc]\d{2}_[a-z0-9_]+)(?:[./]|$)/.exec(
        relative,
      );
    if (match) ids.add(match[1]);
  }
  if (ids.size === 0) process.exit(0);
  options.lessons = [...ids].sort();
}

for (const id of options.lessons) {
  if (!LESSON_ID.test(id))
    usage(`"${id}" is not a lesson id (expected m04_transformer/l05_build_a_gpt)`);
}

// ----------------------------------------------------------------------- findings

const findings = [];

function report(severity, rule, lesson, file, line, message, fix) {
  if (!(rule in RULES)) throw new Error(`doctor bug: unknown rule ${rule}`);
  findings.push({ severity, rule, lesson, file, line, message, fix });
}
const error = (rule, lesson, file, line, message, fix) =>
  report('error', rule, lesson, file, line, message, fix);
const warn = (rule, lesson, file, line, message, fix) =>
  report('warning', rule, lesson, file, line, message, fix);

/** Line number (1-based) of a character offset. */
function lineAt(text, index) {
  let line = 1;
  for (let i = 0; i < index && i < text.length; i++) if (text.charCodeAt(i) === 10) line++;
  return line;
}

/** True when the line, or the line above it, carries `doctor-allow <rule>: <reason>`. */
function allowed(lines, lineNumber, rule) {
  const pattern = new RegExp(`doctor-allow\\s+${rule}\\s*:\\s*\\S`);
  return pattern.test(lines[lineNumber - 1] ?? '') || pattern.test(lines[lineNumber - 2] ?? '');
}

/** Runs a global regex over text and calls back with (match, lineNumber) for lines not opted out. */
function scan(text, regex, rule, callback) {
  const lines = text.split('\n');
  for (const match of text.matchAll(regex)) {
    const line = lineAt(text, match.index);
    if (!allowed(lines, line, rule)) callback(match, line);
  }
}

// ---------------------------------------------------------------------- discovery

function discoverLessons() {
  const found = new Set();
  for (const module of listDir('lessons')) {
    if (!/^m\d{2}_/.test(module) || !isDir(`lessons/${module}`)) continue;
    for (const lesson of listDir(`lessons/${module}`)) {
      if (/^[lc]\d{2}_/.test(lesson) && isDir(`lessons/${module}/${lesson}`))
        found.add(`${module}/${lesson}`);
    }
  }
  for (const base of ['web/src/lessons', 'web/public/data', 'web/public/media']) {
    for (const module of listDir(base)) {
      if (!isDir(`${base}/${module}`)) continue;
      for (const lesson of listDir(`${base}/${module}`)) {
        if (/^[lc]\d{2}_/.test(lesson) && isDir(`${base}/${module}/${lesson}`))
          found.add(`${module}/${lesson}`);
      }
    }
  }
  for (const module of listDir('web/src/content/lessons')) {
    for (const file of listDir(`web/src/content/lessons/${module}`)) {
      if (file.endsWith('.mdx')) found.add(`${module}/${file.slice(0, -4)}`);
    }
  }
  return [...found].sort();
}

function pagePath(id) {
  return `web/src/content/lessons/${id}.mdx`;
}

/** Splits an MDX file into frontmatter (parsed) and body, with the body's first line number. */
function parsePage(id) {
  const file = pagePath(id);
  if (!exists(file)) return null;
  const text = read(file);
  const match = /^---\r?\n([\s\S]*?)\r?\n---\r?\n?/.exec(text);
  if (!match)
    return { file, text, data: null, body: text, bodyLine: 1, yamlError: 'no frontmatter block' };
  let data = null;
  let yamlError = null;
  try {
    data = YAML.parse(match[1]);
  } catch (e) {
    yamlError = e.message.split('\n')[0];
  }
  return {
    file,
    text,
    data,
    body: text.slice(match[0].length),
    bodyLine: lineAt(text, match[0].length),
    yamlError,
  };
}

const pageCache = new Map();
function page(id) {
  if (!pageCache.has(id)) pageCache.set(id, parsePage(id));
  return pageCache.get(id);
}

/** 'draft' | 'ready' | 'reviewed' | null (no page yet). */
function statusOf(id) {
  const p = page(id);
  if (!p) return null;
  const status = p.data?.status ?? 'draft';
  return STATUSES.includes(status) ? status : 'draft';
}
const isFinished = (id) => ['ready', 'reviewed'].includes(statusOf(id));

/** MDX body with code fences, math, imports, JSX tags and expressions blanked out (line count kept). */
function proseOf(body) {
  const blank = (s) => s.replace(/[^\n]/g, ' ');
  return body
    .replace(/^(```|~~~)[\s\S]*?^\1[^\n]*$/gm, blank)
    .replace(/\$\$[\s\S]*?\$\$/g, blank)
    .replace(/^(import|export)\s[^\n]*$/gm, blank)
    .replace(/\{\/\*[\s\S]*?\*\/\}/g, blank)
    .replace(/<!--[\s\S]*?-->/g, blank)
    .replace(/<\/?[A-Za-z][^<>]*?(\{[^{}]*(\{[^{}]*\}[^{}]*)*\}[^<>]*?)*\/?>/g, blank)
    .replace(/\$[^$\n]+\$/g, blank)
    .replace(/`[^`\n]*`/g, (s) => s.replace(/[^`\n]/g, 'x').replace(/x+/, 'code'))
    .replace(/\]\([^)\n]*\)/g, (s) => blank(s));
}

function countWords(body) {
  return (proseOf(body).match(/[\p{L}\p{N}][\p{L}\p{N}'’-]*/gu) ?? []).length;
}

/** One finding per file that still has scaffolder placeholders. An error once the lesson is finished. */
function checkScaffoldTodos(id, file, text) {
  const lines = [];
  scan(text, /TODO\(scaffold\)/g, 'scaffold-todo', (match, line) => lines.push(line));
  if (lines.length === 0) return;
  const count =
    lines.length === 1
      ? 'A TODO(scaffold) placeholder is'
      : `${lines.length} TODO(scaffold) placeholders are`;
  (isFinished(id) ? error : warn)(
    'scaffold-todo',
    id,
    file,
    lines[0],
    `${count} still here (line${lines.length === 1 ? '' : 's'} ${lines.join(', ')}).`,
    'Replace each one with real content. The scaffolder leaves these markers so that nothing generic ships; a lesson cannot be marked ready while one remains.',
  );
}

/** Markdown with code fences, inline code, HTML comments and link targets blanked out. */
function plainProse(text) {
  const blank = (m) => m.replace(/[^\n]/g, ' ');
  return text
    .replace(/^(```|~~~)[\s\S]*?^\1[^\n]*$/gm, blank)
    .replace(/<!--[\s\S]*?-->/g, blank)
    .replace(/`[^`\n]*`/g, blank)
    .replace(/\]\([^)\n]*\)/g, blank)
    .replace(/https?:\/\/\S+/g, blank);
}

/** Spelling and voice checks on prose that has already had code and markup blanked out. */
function checkProse(id, file, prose, firstLine = 1) {
  const finished = isFinished(id);
  const misspelled = new Map();
  scan(prose, SPELLING, 'spelling', (match, line) => {
    const word = match[0];
    const american = match[3]
      ? BRITISH_WORDS[match[3].toLowerCase()]
      : `${match[1].slice(0, -1)}z${match[2]}`;
    if (!misspelled.has(word.toLowerCase()))
      misspelled.set(word.toLowerCase(), { word, american, line: firstLine + line - 1 });
  });
  if (misspelled.size) {
    const list = [...misspelled.values()]
      .map(({ word, american, line }) => `${word} → ${american} (line ${line})`)
      .join(', ');
    (finished ? error : warn)(
      'spelling',
      id,
      file,
      [...misspelled.values()][0].line,
      `British spelling: ${list}.`,
      'The course uses American spelling everywhere, so prose matches identifiers and papers (tokenizer, normalize, color). See docs/WRITING.md.',
    );
  }
  scan(prose, HYPE, 'voice', (match, line) => {
    warn(
      'voice',
      id,
      file,
      firstLine + line - 1,
      `Hype word "${match[0]}".`,
      'Say what it does, with a number if you have one. See "Voice" in docs/WRITING.md.',
    );
  });
  const shouts = [];
  scan(prose, /[\p{L}\p{N})]!(?=\s|$)/gmu, 'voice', (match, line) =>
    shouts.push(firstLine + line - 1),
  );
  if (shouts.length)
    warn(
      'voice',
      id,
      file,
      shouts[0],
      `Exclamation mark${shouts.length === 1 ? '' : 's'} in prose (line${shouts.length === 1 ? '' : 's'} ${shouts.join(', ')}).`,
      'The course voice is calm and direct. Use a full stop.',
    );
  const emoji = [];
  scan(prose, /\p{Extended_Pictographic}\uFE0F?/gu, 'voice', (match, line) => {
    if (!/[©®™↔↗↘✓✗★☆]/u.test(match[0])) emoji.push(firstLine + line - 1);
  });
  if (emoji.length)
    warn(
      'voice',
      id,
      file,
      emoji[0],
      `Emoji in prose (line${emoji.length === 1 ? '' : 's'} ${[...new Set(emoji)].join(', ')}).`,
      'Remove them. Meaning is carried by words and by the data palette.',
    );
}

// -------------------------------------------------------------------- global rules

function checkCurriculumSync() {
  const file = 'web/src/data/curriculum.ts';
  if (!exists(file)) return;
  const text = read(file);
  const seen = new Map();
  let currentModule = null;
  const token =
    /mod\(\s*'(m\d{2}_[a-z0-9_]+)'|\[\s*'([lc]\d{2}_[a-z0-9_]+)',\s*(?:'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*"),\s*'([A-Z][A-Z0-9]+)'/g;
  for (const match of text.matchAll(token)) {
    if (match[1]) currentModule = match[1];
    else if (currentModule)
      seen.set(`${currentModule}/${match[2]}`, {
        block: match[3],
        line: lineAt(text, match.index),
        offset: match.index,
      });
  }
  if (seen.size === 0) {
    warn(
      'curriculum-sync',
      null,
      file,
      1,
      'Could not read any lesson from curriculum.ts, so it was not compared with curriculum.json.',
      'If the format of curriculum.ts changed, update checkCurriculumSync() in scripts/check-lessons.mjs.',
    );
    return;
  }
  for (const [id, lesson] of lessonsById) {
    const other = seen.get(id);
    if (!other)
      error(
        'curriculum-sync',
        null,
        file,
        1,
        `${id} is in curriculum.json but not in curriculum.ts.`,
        'Add it to curriculum.ts, or remove it from curriculum.json if the course map changed. The two files must agree.',
      );
    else if (other.block !== lesson.block)
      error(
        'curriculum-sync',
        null,
        file,
        other.line,
        `${id} belongs to block ${other.block} here but to ${lesson.block} in curriculum.json.`,
        'Make the two files agree (docs/PLAN.md section 8 is the source).',
      );
  }
  // Nice-to-know lessons carry a flag in both files, and stand after the others of their module.
  const flagged = new Set();
  for (const [id, other] of seen) {
    const row = text.slice(text.indexOf(`'${id.split('/')[1]}'`, other.offset));
    if (/^[^\]]*?'optional',?\s*\]/.test(row)) flagged.add(id);
  }
  for (const module of curriculum.modules) {
    let optionalSeen = false;
    for (const lesson of module.lessons) {
      const optional = lesson.optional === true;
      if (seen.has(lesson.id) && optional !== flagged.has(lesson.id))
        error(
          'curriculum-sync',
          null,
          file,
          seen.get(lesson.id).line,
          `${lesson.id} is marked optional in only one of curriculum.json and curriculum.ts.`,
          'Write "optional": true in curriculum.json and \'optional\' as the last field of its row in curriculum.ts.',
        );
      if (optionalSeen && !optional)
        error(
          'curriculum-sync',
          null,
          'curriculum.json',
          1,
          `${lesson.id} comes after an optional lesson of its module.`,
          'Put the optional lessons last (scripts/reorder-lessons.mjs).',
        );
      optionalSeen ||= optional;
    }
  }
  for (const [id, other] of seen) {
    if (!lessonsById.has(id))
      error(
        'curriculum-sync',
        null,
        file,
        other.line,
        `${id} is in curriculum.ts but not in curriculum.json.`,
        'Add it to curriculum.json at the repo root (owner: integrator).',
      );
  }
}

function checkStrayFolders() {
  for (const base of [
    'lessons',
    'web/src/lessons',
    'web/public/data',
    'web/public/media',
    'web/src/content/lessons',
  ]) {
    for (const entry of listDir(base)) {
      if (!isDir(`${base}/${entry}`)) continue;
      if (
        base === 'lessons' &&
        (entry === 'common' || entry.startsWith('.') || entry === '__pycache__')
      )
        continue;
      if (!moduleIds.has(entry)) {
        error(
          'unknown-lesson',
          null,
          `${base}/${entry}`,
          null,
          `"${entry}" is not a module id from curriculum.json.`,
          `Module folders are named exactly like the module id (for example ${[...moduleIds][4]}). Rename or remove this folder.`,
        );
      }
    }
  }
}

// ------------------------------------------------------------------ per-lesson rules

const isJava = (id) => lessonsById.get(id)?.language === 'java';
/** The file that writes a lesson's data: export.py, or the Export class of a Java lesson. */
function exporterOf(id) {
  const dir = `lessons/${id}`;
  if (!isJava(id)) return exists(`${dir}/export.py`) ? `${dir}/export.py` : null;
  return walk(dir).find((f) => /\/src\/main\/java\/.*\/Export\w*\.java$/.test(f)) ?? null;
}

function checkJava(id) {
  const dir = `lessons/${id}`;
  const moduleDir = `lessons/${id.split('/')[0]}`;
  const lessonFolder = id.split('/')[1];
  const names = walk(dir).map((f) => f.slice(dir.length + 1));
  const problem = (file, message, fix) => error('java-structure', id, file, null, message, fix);

  if (!exists(`${moduleDir}/pom.xml`))
    problem(
      moduleDir,
      'The Java module has no parent pom.xml.',
      'Java lessons are modules of one Maven reactor. See lessons/AGENTS.md, "Java lessons".',
    );
  else if (!read(`${moduleDir}/pom.xml`).includes(`<module>${lessonFolder}</module>`))
    problem(
      `${moduleDir}/pom.xml`,
      `The parent pom does not list <module>${lessonFolder}</module>, so Maven never builds or tests this lesson.`,
      `Add <module>${lessonFolder}</module> to the <modules> of ${moduleDir}/pom.xml.`,
    );
  if (!names.includes('pom.xml'))
    problem(
      dir,
      'Missing pom.xml.',
      `Run \`pnpm new:lesson ${id} --python\` (it creates the Java files for a Java lesson and adds missing ones only).`,
    );
  const main = names.filter((n) => n.startsWith('src/main/java/') && n.endsWith('.java'));
  const tests = names.filter((n) => n.startsWith('src/test/java/') && /Test\.java$/.test(n));
  if (main.length && tests.length === 0)
    problem(
      dir,
      'The lesson has code but no *Test.java under src/test/java.',
      'Add a JUnit test that checks something a learner could verify by hand. Tests run offline: use a scripted model, never a real API.',
    );
  for (const name of names) {
    if (name.endsWith('.py'))
      problem(
        `${dir}/${name}`,
        'A Java lesson has no Python files.',
        'Write the export as an Export class that calls aiinsideout.common.DataExport, and remove this file.',
      );
    if (name.endsWith('.class') || name.endsWith('.jar'))
      problem(
        `${dir}/${name}`,
        'Compiled output is committed.',
        'Remove it; build output is never committed.',
      );
  }
  let tracked = '';
  try {
    tracked = git('ls-files', '--', `${dir}/target`);
  } catch {
    // not a git checkout (the doctor's own fixtures): nothing can be committed
  }
  if (tracked)
    problem(`${dir}/target`, 'target/ is committed.', `Run \`git rm -r --cached ${dir}/target\`.`);
  for (const name of [...main, ...tests])
    checkScaffoldTodos(id, `${dir}/${name}`, read(`${dir}/${name}`));
}

function checkPython(id, lesson) {
  const dir = `lessons/${id}`;
  if (!isDir(dir)) return;
  const files = walk(dir);
  // Git leaves __pycache__ behind when a branch switch removes a lesson: that is not a lesson.
  if (files.length === 0) return;
  const names = files.map((f) => f.slice(dir.length + 1));
  const java = isJava(id);
  if (java) checkJava(id);

  if (!java && !names.includes('__init__.py'))
    error(
      'python-structure',
      id,
      dir,
      null,
      'Missing __init__.py.',
      `Create ${dir}/__init__.py with a one-line docstring (or run \`pnpm new:lesson ${id} --python\`, which adds missing files only).`,
    );
  if (!java && !exists(`lessons/${id.split('/')[0]}/__init__.py`))
    error(
      'python-structure',
      id,
      `lessons/${id.split('/')[0]}`,
      null,
      'The module folder has no __init__.py.',
      'Create it with a one-line docstring.',
    );
  if (!names.includes('README.md'))
    error(
      'python-structure',
      id,
      dir,
      null,
      'Missing README.md.',
      `Run \`pnpm new:lesson ${id} --python\` to create it from the template, then fill it in.`,
    );
  // A Java lesson has no Python: checkJava already reported any .py file it found.
  const pythonFiles = java ? [] : names.filter((n) => n.endsWith('.py'));
  const hasCode = pythonFiles.some(
    (n) => n !== '__init__.py' && !path.basename(n).startsWith('test_'),
  );
  if (hasCode && !pythonFiles.some((n) => path.basename(n).startsWith('test_'))) {
    error(
      'python-structure',
      id,
      dir,
      null,
      'The lesson has code but no test_*.py.',
      'Add a test that checks something a learner could verify: a shape, a hand-computed value, a loss that goes down. See lessons/AGENTS.md.',
    );
  }

  for (const name of java ? [] : names) {
    for (const part of name.split('/')) {
      const stem = part.replace(/\.py$/, '');
      if ((part.endsWith('.py') || !part.includes('.')) && STDLIB_SHADOWS.has(stem)) {
        error(
          'python-names',
          id,
          `${dir}/${name}`,
          null,
          `"${part}" has the same name as the standard-library module "${stem}".`,
          `Rename it (for example ${stem}_scratch.py or my_${stem}.py). When a script in this folder is run by path, Python would import this file instead of the real "${stem}".`,
        );
      }
    }
  }

  const own = `lessons.${id.replace('/', '.')}`;
  for (const name of pythonFiles) {
    const file = `${dir}/${name}`;
    const text = read(file);
    scan(
      text,
      /^[ \t]*(?:from|import)[ \t]+(lessons(?:\.[A-Za-z0-9_]+)*)/gm,
      'python-imports',
      (match, line) => {
        const target = match[1];
        if (
          target === 'lessons' ||
          target === own ||
          target.startsWith(`${own}.`) ||
          target === 'lessons.common' ||
          target.startsWith('lessons.common.')
        )
          return;
        error(
          'python-imports',
          id,
          file,
          line,
          `Imports ${target}, which is another lesson.`,
          `A lesson imports only itself (${own}), lessons.common and third-party packages. Copy the small piece you need into this lesson, or export your own small version, and link to the other lesson in the README.`,
        );
      },
    );
    checkScaffoldTodos(id, file, text);
  }

  // README
  if (names.includes('README.md')) {
    const file = `${dir}/README.md`;
    const text = read(file);
    if (!/^# \S/m.test(text))
      error(
        'readme',
        id,
        file,
        1,
        'The README has no "# Title" heading.',
        `Start it with "# ${lesson?.title ?? 'Lesson title'}".`,
      );
    const runner = java ? 'mvn' : 'uv run';
    if (!/^## Run it\b/im.test(text) || !text.includes(`${runner} `))
      error(
        'readme',
        id,
        file,
        null,
        `The README has no "## Run it" section with \`${runner}\` commands.`,
        `Add a "## Run it" section with the exact commands (demo, export, tests) and the expected output. See scripts/templates/${java ? 'java' : 'python'}/README.md.tmpl.`,
      );
    const urlPath = `/${id
      .split('/')
      .map((p) => p.replace(/^[a-z]\d+_/, '').replaceAll('_', '-'))
      .join('/')}/`;
    if (!text.includes(urlPath))
      warn(
        'readme',
        id,
        file,
        null,
        'The README does not link to the interactive page.',
        `Link to https://xfloki.github.io/ai-inside-out${urlPath} near the top.`,
      );
    checkScaffoldTodos(id, file, text);
    checkProse(id, file, plainProse(text));
    // Images in the README must exist (GitHub would show a broken image).
    for (const match of text
      .replace(/<!--[\s\S]*?-->/g, (s) => s.replace(/[^\n]/g, ' '))
      .matchAll(/!\[[^\]]*\]\(([^)\s]+)[^)]*\)/g)) {
      const target = match[1];
      if (/^https?:/.test(target)) continue;
      const resolved = path.posix.normalize(`${dir}/${target}`);
      if (!exists(resolved))
        (isFinished(id) ? error : warn)(
          'readme',
          id,
          file,
          lineAt(text, match.index),
          `The image ${target} does not exist.`,
          `Images in a lesson README are captured media under web/public/media/${id}/. Run \`pnpm capture ${id}\` or fix the path (from this README it starts with ../../../web/public/media/).`,
        );
    }
    if (lesson?.star && isFinished(id)) {
      const gifs = walk(`web/public/media/${id}`).filter((f) => f.endsWith('.gif'));
      if (gifs.length === 0)
        error(
          'star-media',
          id,
          `web/public/media/${id}`,
          null,
          'This is a star lesson marked as finished, but it has no captured GIF.',
          `Run \`pnpm capture ${id}\` and commit web/public/media/${id}/.`,
        );
      else if (!/!\[[^\]]*\]\([^)]*web\/public\/media\/[^)]*\.gif[^)]*\)/.test(text))
        error(
          'star-media',
          id,
          file,
          null,
          'The README of a finished star lesson does not embed its GIF.',
          `Add ![${lesson.title}](../../../${gifs[0]}) under the summary.`,
        );
    }
  }

  // export.py <-> data
  const dataFiles = walk(`web/public/data/${id}`);
  const exporter = exporterOf(id);
  if (exporter && dataFiles.length === 0) {
    (isFinished(id) ? error : warn)(
      'export-data',
      id,
      exporter,
      null,
      `${path.basename(exporter)} exists but web/public/data/${id}/ is empty.`,
      java
        ? "Run the Export class (the command is in the lesson's README) and commit the files it writes."
        : `Run \`uv run python -m ${own}.export\` and commit the files it writes.`,
    );
  }
}

function checkData(id) {
  const dir = `web/public/data/${id}`;
  const files = walk(dir);
  if (files.length === 0) return;
  if (!exporterOf(id)) {
    error(
      'export-data',
      id,
      dir,
      null,
      `There is data for this lesson but no ${isJava(id) ? 'Export class' : 'export.py'} that produces it.`,
      isJava(id)
        ? `Every data file is written by an Export class under lessons/${id}/src/main/java through aiinsideout.common.DataExport, so it can be regenerated. Never add data by hand.`
        : `Every data file is written by lessons/${id}/export.py through lessons.common.export, so it can be regenerated. Never add data by hand.`,
    );
  }
  let total = 0;
  for (const file of files) {
    const size = statSync(abs(file)).size;
    total += size;
    if (size > MAX_DATA_FILE)
      error(
        'data-budget',
        id,
        file,
        null,
        `${(size / MB).toFixed(1)} MB; the limit is 5 MB per file.`,
        'Export less: fewer steps or checkpoints, fewer digits, a smaller model, int8 weights, or split into files loaded on demand. Do not raise the budget.',
      );
    if (file.endsWith('.json')) {
      let document = null;
      try {
        document = JSON.parse(read(file));
      } catch {
        error(
          'data-format',
          id,
          file,
          null,
          'This file is not valid JSON.',
          'Regenerate it with the export script.',
        );
        continue;
      }
      const format = document?.meta?.format;
      if (format !== 'aio-data/1' && format !== 'aio-tensors/1') {
        warn(
          'data-format',
          id,
          file,
          null,
          'This JSON was not written by lessons.common.export (no meta.format).',
          'Write it with write_json() or write_tensors() so it carries its provenance. Third-party files (a tokenizer.json, a model config) are fine as they are.',
        );
      } else if (document.meta.lesson !== id) {
        error(
          'data-format',
          id,
          file,
          null,
          `meta.lesson is "${document.meta.lesson}" but the file lives in ${id}.`,
          "Pass this lesson's id to write_json()/write_tensors(); a lesson never writes into another lesson's folder.",
        );
      }
      if (format === 'aio-tensors/1') {
        const bin = `${dir}/${document.file}`;
        if (!exists(bin))
          error(
            'data-format',
            id,
            file,
            null,
            `The manifest points at ${document.file}, which does not exist.`,
            'Run the export script again and commit both files.',
          );
        else if (statSync(abs(bin)).size !== document.byteLength)
          error(
            'data-format',
            id,
            file,
            null,
            `${document.file} is ${statSync(abs(bin)).size} bytes but the manifest says ${document.byteLength}.`,
            'The .bin and its manifest are out of sync. Run the export script again and commit both.',
          );
      }
    }
  }
  if (total > MAX_DATA_LESSON)
    error(
      'data-budget',
      id,
      dir,
      null,
      `${(total / MB).toFixed(1)} MB in total; the limit is 15 MB per lesson.`,
      'Delete files the page no longer loads, or export less. Do not raise the budget.',
    );
}

function checkMedia(id) {
  const dir = `web/public/media/${id}`;
  let total = 0;
  for (const file of walk(dir)) {
    const size = statSync(abs(file)).size;
    total += size;
    if (file.endsWith('.gif') && size > MAX_GIF)
      error(
        'media-budget',
        id,
        file,
        null,
        `${(size / MB).toFixed(1)} MB; a GIF must stay under 4 MB.`,
        'Capture at most 8 seconds at 12 fps and 720 px wide (the defaults of `pnpm capture`), or shorten the scene.',
      );
    else if (size > MAX_MEDIA_FILE)
      error(
        'media-budget',
        id,
        file,
        null,
        `${(size / MB).toFixed(1)} MB; the limit is 8 MB per media file.`,
        'Shorten the capture or lower its bitrate.',
      );
  }
  if (total > MAX_MEDIA_LESSON)
    error(
      'media-budget',
      id,
      dir,
      null,
      `${(total / MB).toFixed(1)} MB of media; the limit is 24 MB per lesson.`,
      'Keep one GIF, one MP4 and one poster per star piece.',
    );
}

function checkPage(id, lesson) {
  const p = page(id);
  if (!p) return;
  const { file, data, body, bodyLine } = p;
  const finished = isFinished(id);

  // --- frontmatter
  if (!data || typeof data !== 'object') {
    error(
      'frontmatter',
      id,
      file,
      1,
      `The frontmatter could not be read (${p.yamlError ?? 'it is empty'}).`,
      'Start the file with a YAML block between two --- lines. Copy it from the reference lesson.',
    );
  } else {
    for (const key of FRONTMATTER_REQUIRED) {
      if (!(key in data))
        error(
          'frontmatter',
          id,
          file,
          1,
          `Missing frontmatter field "${key}".`,
          `Fields are exactly: ${FRONTMATTER_REQUIRED.join(', ')} (optional: ${FRONTMATTER_OPTIONAL.join(', ')}).`,
        );
    }
    for (const key of Object.keys(data)) {
      if (!FRONTMATTER_REQUIRED.includes(key) && !FRONTMATTER_OPTIONAL.includes(key))
        error(
          'frontmatter',
          id,
          file,
          1,
          `Unknown frontmatter field "${key}".`,
          `Remove it. Fields are exactly: ${FRONTMATTER_REQUIRED.join(', ')} (optional: ${FRONTMATTER_OPTIONAL.join(', ')}).`,
        );
    }
    const [moduleId] = id.split('/');
    if ('module' in data && data.module !== moduleId)
      error(
        'frontmatter',
        id,
        file,
        1,
        `module is "${data.module}" but the file is in ${moduleId}.`,
        `Set module: ${moduleId}`,
      );
    if (lesson) {
      if ('order' in data && data.order !== lesson.order)
        error(
          'frontmatter',
          id,
          file,
          1,
          `order is ${data.order} but curriculum.json says ${lesson.order}.`,
          `Set order: ${lesson.order}`,
        );
      if ('block' in data && data.block !== lesson.block)
        error(
          'frontmatter',
          id,
          file,
          1,
          `block is "${data.block}" but curriculum.json says ${lesson.block}.`,
          `Set block: ${lesson.block}`,
        );
    }
    if ('title' in data && (typeof data.title !== 'string' || !data.title.trim()))
      error(
        'frontmatter',
        id,
        file,
        1,
        'title must be a non-empty string.',
        `For example: title: ${lesson?.title ?? 'Lesson title'}`,
      );
    if ('summary' in data) {
      if (typeof data.summary !== 'string' || !data.summary.trim())
        error(
          'frontmatter',
          id,
          file,
          1,
          'summary must be a non-empty string.',
          'One sentence that says what the learner will understand.',
        );
      else if (data.summary.length > SUMMARY_MAX)
        error(
          'frontmatter',
          id,
          file,
          1,
          `summary has ${data.summary.length} characters; the limit is ${SUMMARY_MAX}.`,
          'Shorten it to one sentence. It is shown on cards in the course map.',
        );
    }
    if ('level' in data && !LEVELS.includes(data.level))
      error(
        'frontmatter',
        id,
        file,
        1,
        `level is "${data.level}".`,
        `Use one of: ${LEVELS.join(', ')}.`,
      );
    if ('status' in data && !STATUSES.includes(data.status))
      error(
        'frontmatter',
        id,
        file,
        1,
        `status is "${data.status}".`,
        `Use one of: ${STATUSES.join(', ')}.`,
      );
    if ('minutes' in data && !(Number.isInteger(data.minutes) && data.minutes > 0))
      error(
        'frontmatter',
        id,
        file,
        1,
        'minutes must be a positive whole number.',
        'Remove it to have it estimated from the word count.',
      );
    if ('updated' in data) {
      const date = new Date(data.updated);
      if (Number.isNaN(date.getTime()))
        error(
          'frontmatter',
          id,
          file,
          1,
          `updated ("${data.updated}") is not a date.`,
          'Use the form 2026-12-29.',
        );
      else if (date.getTime() > Date.now() + 2 * 86400e3)
        error('frontmatter', id, file, 1, 'updated is in the future.', "Use today's date.");
    }
    if ('prerequisites' in data) {
      if (!Array.isArray(data.prerequisites))
        error(
          'frontmatter',
          id,
          file,
          1,
          'prerequisites must be a list of lesson ids (use [] for none).',
          'For example: prerequisites: [m02_neural_networks/l03_backprop]',
        );
      else {
        for (const prerequisite of data.prerequisites) {
          if (!lessonsById.has(prerequisite))
            error(
              'frontmatter',
              id,
              file,
              1,
              `prerequisite "${prerequisite}" is not a lesson id from curriculum.json.`,
              'Use full lesson ids such as m02_neural_networks/l03_backprop. List them with `pnpm new:lesson --list`.',
            );
          else if (prerequisite === id)
            error(
              'frontmatter',
              id,
              file,
              1,
              'A lesson cannot be its own prerequisite.',
              'Remove it.',
            );
          else if (courseOrder.indexOf(prerequisite) > courseOrder.indexOf(id))
            warn(
              'frontmatter',
              id,
              file,
              1,
              `prerequisite ${prerequisite} comes later in the course than this lesson.`,
              'Prerequisites should come earlier. Explain the idea briefly here instead, and link forward in the text.',
            );
        }
      }
    }
  }

  // --- sections, in order
  const prose = proseOf(body);
  const proseLines = prose.split('\n');
  const headings = [];
  proseLines.forEach((line, i) => {
    const match = /^##\s+(.+?)\s*#*\s*$/.exec(line);
    if (match) headings.push({ text: match[1].replace(/[*_`]/g, '').trim(), line: bodyLine + i });
  });
  let cursor = 0;
  const missing = [];
  for (const section of SECTIONS) {
    const index = headings.findIndex((h, i) => i >= cursor && section.pattern.test(h.text));
    if (index === -1) {
      const elsewhere = headings.find((h) => section.pattern.test(h.text));
      if (elsewhere)
        error(
          'sections',
          id,
          file,
          elsewhere.line,
          `The section "${section.name}" is out of order.`,
          `The order is: ${SECTIONS.map((s) => s.name).join(' → ')}.`,
        );
      else missing.push(section.name);
    } else {
      cursor = index + 1;
    }
  }
  if (missing.length) {
    (finished ? error : warn)(
      'sections',
      id,
      file,
      null,
      `Missing section${missing.length === 1 ? '' : 's'}: ${missing.map((m) => `"## ${m}"`).join(', ')}.`,
      `Every lesson has these h2 sections, in order: ${SECTIONS.map((s) => s.name).join(' → ')}. A heading may add a subtitle after the name ("## Intuition: three points and a line"). Copy the structure of the reference lesson.`,
    );
  }
  const firstHeadingLine = headings[0]?.line ?? Infinity;

  // --- at least one piece, and the hook has one
  const islands = [
    ...body.matchAll(/<([A-Z][A-Za-z0-9.]*)\b[^<>]*?\bclient:(load|visible|idle|only|media)\b/g),
  ].map((m) => ({ name: m[1], line: bodyLine + lineAt(body, m.index) - 1 }));
  if (islands.length === 0) {
    (finished ? error : warn)(
      'has-piece',
      id,
      file,
      null,
      'The page has no interactive piece (no component with a client: directive).',
      'Put the star piece in the hook, before the first h2: <YourPiece client:visible />. Play first, theory after.',
    );
  } else if (islands[0].line > firstHeadingLine) {
    (finished ? error : warn)(
      'has-piece',
      id,
      file,
      islands[0].line,
      'The first interactive piece comes after the first heading.',
      'The hook is one question and a piece that can be played immediately, before "## The idea in one sentence".',
    );
  }

  // --- CodeFromRepo
  for (const match of body.matchAll(/<CodeFromRepo\b([^>]*)\/?>/g)) {
    const line = bodyLine + lineAt(body, match.index) - 1;
    const attribute = (name) =>
      new RegExp(`\\b${name}\\s*=\\s*(?:"([^"]*)"|'([^']*)'|\\{\\s*["'\`]([^"'\`]*)["'\`]\\s*\\})`)
        .exec(match[1])
        ?.slice(1)
        .find((v) => v !== undefined);
    const target = attribute('file') ?? attribute('path') ?? attribute('src');
    const region = attribute('region');
    if (!target) {
      error(
        'code-from-repo',
        id,
        file,
        line,
        'CodeFromRepo has no file attribute.',
        `Use <CodeFromRepo file="lessons/${id}/model.py" region="name" />.`,
      );
      continue;
    }
    const candidates = [target, `lessons/${target}`, `lessons/${id}/${target}`].map((c) =>
      path.posix.normalize(c),
    );
    const resolved = candidates.find((c) => exists(c) && !isDir(c));
    if (!resolved) {
      error(
        'code-from-repo',
        id,
        file,
        line,
        `CodeFromRepo points at "${target}", which does not exist.`,
        `Give the path from the repo root, for example lessons/${id}/model.py.`,
      );
      continue;
    }
    if (!resolved.startsWith(`lessons/${id}/`) && !resolved.startsWith('lessons/common/')) {
      error(
        'code-from-repo',
        id,
        file,
        line,
        `CodeFromRepo shows ${resolved}, which belongs to another lesson.`,
        `Show code from lessons/${id}/ or lessons/common/ only. Link to the other lesson instead.`,
      );
    }
    if (region) {
      const source = read(resolved);
      const escaped = region.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      const start = new RegExp(`^[ \\t]*(#|//)\\s*region:\\s*${escaped}\\s*$`, 'm').exec(source);
      if (!start) {
        const known = [...source.matchAll(/^[ \t]*(?:#|\/\/)\s*region:\s*(\S+)\s*$/gm)].map(
          (m) => m[1],
        );
        error(
          'code-from-repo',
          id,
          file,
          line,
          `${resolved} has no region "${region}".`,
          known.length
            ? `Regions in that file: ${known.join(', ')}. Mark one with "# region: ${region}" and "# endregion".`
            : `Mark the code with "# region: ${region}" on the line before it and "# endregion" on the line after it.`,
        );
      } else if (
        !/^[ \t]*(#|\/\/)\s*endregion\b/m.test(source.slice(start.index + start[0].length))
      ) {
        error(
          'code-from-repo',
          id,
          file,
          line,
          `Region "${region}" in ${resolved} is never closed.`,
          'Add "# endregion" after the last line of the region.',
        );
      }
    }
  }

  // --- spelling and voice
  checkProse(id, file, prose, bodyLine);

  // --- word count
  const extras = body.match(/<Optional\b[\s\S]*?<\/Optional>/g) ?? [];
  const words = countWords(extras.reduce((text, extra) => text.replace(extra, ''), body));
  const longest = Math.max(0, ...extras.map(countWords));
  if (extras.length > OPTIONAL_MAX || longest > OPTIONAL_WORDS_MAX)
    error(
      'optional',
      id,
      file,
      null,
      `The page has ${extras.length} <Optional> section(s), the longest of about ${longest} words.`,
      `At most ${OPTIONAL_MAX} a page and ${OPTIONAL_WORDS_MAX} words each. A bigger topic is an optional lesson.`,
    );
  if (words < WORDS_MIN || words > WORDS_MAX) {
    const message = `The page has about ${words} words of prose; the range is ${WORDS_MIN} to ${WORDS_MAX}.`;
    if (finished)
      error(
        'word-count',
        id,
        file,
        null,
        message,
        words < WORDS_MIN
          ? 'The lesson is too thin to teach its idea. Deepen "Intuition" and "Inside" with a worked example in small numbers.'
          : 'One idea per lesson. Cut, or move material to the lesson it belongs to and link there.',
      );
    else if (words > WORDS_MAX)
      warn('word-count', id, file, null, message, 'One idea per lesson. Cut, or split.');
  }

  // --- practice: warnings, because lessons finished before the exercises existed are catching up
  if (finished && exists('web/src/kit/exercises/Predict.svelte')) {
    const components = walk(`web/src/lessons/${id}`).filter((f) => f.endsWith('.svelte'));
    if (
      !/<(Predict|OrderSteps|FillCode)\b/.test(body) &&
      !components.some((f) => /<Goal\b/.test(read(f)))
    )
      warn(
        'hands-on',
        id,
        file,
        null,
        'The page has no hands-on exercise, only quizzes.',
        'Add at least one of Predict, OrderSteps or FillCode (from \'@kit\', with client:visible), or a Goal inside a piece. Examples: /kit/, group "Exercises".',
      );
    if (!exists(`web/src/lessons/${id}/questions.ts`))
      warn(
        'hands-on',
        id,
        file,
        null,
        'The lesson adds no questions to the module test.',
        `Create web/src/lessons/${id}/questions.ts with two or three questions, like the reference lesson's.`,
      );
  }

  // --- lesson ids mentioned in the body
  for (const match of body.matchAll(LESSON_ID_ANYWHERE)) {
    const mentioned = match[0];
    const line = bodyLine + lineAt(body, match.index) - 1;
    if (!lessonsById.has(mentioned)) {
      error(
        'lesson-links',
        id,
        file,
        line,
        `"${mentioned}" is not a lesson id from curriculum.json.`,
        'Check the id with `pnpm new:lesson --list`.',
      );
    }
  }
  // Links between lessons go through LessonLink, which stays plain text until the target is published.
  scan(
    body,
    /href=\{\s*lessonHref\([^)]*\)\s*\}|\]\(\s*\.\.\/[a-z0-9-]+\/[^)\s]*\)/g,
    'lesson-links',
    (match, line) => {
      warn(
        'lesson-links',
        id,
        file,
        bodyLine + line - 1,
        `${match[0].replace(/^\]/, '')} links to another lesson directly.`,
        'Use <LessonLink id="m04_transformer/l02_self_attention">text</LessonLink> from \'@kit/prose\'. A direct link is dead in production while its target is a draft.',
      );
    },
  );
  // Markdown links must not hard-code site paths: the base path would be missing.
  scan(prose.replace(/ +/g, ' ') && body, /\]\(\s*(\/[^)\s]*)/g, 'base-path', (match, line) => {
    error(
      'base-path',
      id,
      file,
      bodyLine + line - 1,
      `The link "${match[1]}" is a hard-coded absolute path.`,
      "The site is served under a base path, so this link would break. Link to a lesson with the kit's lesson link component (see the reference lesson), and to other pages with href() from @core/paths.",
    );
  });
  scan(body, /\b(?:href|src|poster)\s*=\s*(["'])(\/[^"']*)\1/g, 'base-path', (match, line) => {
    error(
      'base-path',
      id,
      file,
      bodyLine + line - 1,
      `${match[0].split('=')[0].trim()}="${match[2]}" is a hard-coded absolute path.`,
      'Use href(), asset(), dataUrl() or mediaUrl() from @core/paths so the base path is added.',
    );
  });

  // --- MDX imports
  checkWebImports(id, file, body, bodyLine);

  // --- TODO(scaffold)
  checkScaffoldTodos(id, file, p.text);

  // --- a finished page needs its Python side
  if (finished && !NO_PYTHON.has(id)) {
    if (!isDir(`lessons/${id}`))
      error(
        'page-python',
        id,
        file,
        1,
        `The page is marked "${statusOf(id)}" but lessons/${id}/ does not exist.`,
        `Every lesson has runnable code. Run \`pnpm new:lesson ${id} --python\`.`,
      );
  }
}

function checkWebImports(id, file, text, firstLine = 1) {
  const [moduleId, lessonFolder] = id.split('/');
  const ownAlias = `@lessons/${id}`;
  const sharedAlias = `@lessons/${moduleId}/_shared`;
  const ownDir = `web/src/lessons/${id}`;
  const sharedDir = `web/src/lessons/${moduleId}/_shared`;
  const fix = `Lesson code may import: its own folder (${ownAlias}/…), its module's shared folder (${sharedAlias}/…), the kit (@kit/…), @core/… and npm packages. If another lesson has what you need, copy the small part, or list it under "Kit candidates" in your status file.`;
  const importPattern =
    /(?:^|[\s;])(?:import|export)\s+(?:[^'"`;]*?\sfrom\s+)?['"]([^'"]+)['"]|import\(\s*['"]([^'"]+)['"]\s*\)/g;
  scan(text, importPattern, 'cross-imports', (match, line) => {
    const specifier = match[1] ?? match[2];
    const at = firstLine + line - 1;
    if (specifier.startsWith('@lessons/')) {
      const ok =
        specifier === ownAlias ||
        specifier.startsWith(`${ownAlias}/`) ||
        specifier === sharedAlias ||
        specifier.startsWith(`${sharedAlias}/`);
      if (!ok)
        error(
          'cross-imports',
          id,
          file,
          at,
          `Imports "${specifier}", which belongs to another lesson or module.`,
          fix,
        );
    } else if (specifier.startsWith('@/')) {
      const target = `web/src/${specifier.slice(2)}`;
      const ok = [ownDir, sharedDir, 'web/src/kit', 'web/src/lib/core', 'web/src/styles'].some(
        (allowed) => target === allowed || target.startsWith(`${allowed}/`),
      );
      if (!ok)
        error(
          'cross-imports',
          id,
          file,
          at,
          `Imports "${specifier}", which is outside what a lesson may use.`,
          fix,
        );
    } else if (specifier.startsWith('.')) {
      const target = path.posix.normalize(`${path.posix.dirname(file)}/${specifier}`);
      const ok = [ownDir, sharedDir, 'web/src/kit', 'web/src/lib/core'].some(
        (allowed) => target === allowed || target.startsWith(`${allowed}/`),
      );
      if (!ok)
        error(
          'cross-imports',
          id,
          file,
          at,
          `The relative import "${specifier}" leaves the lesson folder (it resolves to ${target}).`,
          `${fix} Prefer the aliases over long relative paths.`,
        );
    }
  });
  void lessonFolder;
}

let tokenCache = null;
/** Custom properties defined by the design system (web/src/styles/*.css). Null if there are none yet. */
function designTokens() {
  if (tokenCache !== null) return tokenCache || null;
  const defined = new Set();
  for (const file of walk('web/src/styles').filter((f) => f.endsWith('.css'))) {
    for (const match of read(file).matchAll(/(--[A-Za-z0-9_-]+)\s*:/g)) defined.add(match[1]);
  }
  tokenCache = defined.size ? defined : false;
  return tokenCache || null;
}

const COLOR_PROPERTY =
  '(?:color|fill|stroke|background|background-color|border|border-[a-z-]+|outline|outline-color|stop-color|flood-color|caret-color|accent-color|text-decoration-color|box-shadow|text-shadow)';
const COLOR_NAMES =
  '(?:white|black|red|green|blue|yellow|orange|purple|pink|gr[ae]y|cyan|magenta|teal|navy|lime|maroon|olive|silver|gold|crimson|tomato|coral|salmon|violet|indigo|turquoise|steelblue|dodgerblue|hotpink|limegreen|orangered|royalblue|skyblue|slategr[ae]y|lightgr[ae]y|darkgr[ae]y|dimgr[ae]y|whitesmoke)';

function checkComponents(id, files, { shared = false } = {}) {
  const tokens = designTokens();
  for (const file of files) {
    if (!/\.(svelte|ts|js|mjs|astro|css)$/.test(file)) continue;
    const isTest = /\.(test|spec)\.[a-z]+$/.test(file);
    const text = read(file);

    // raw colors
    const colorFix =
      'Lesson components use design tokens only: var(--c-token | --c-vector | --c-attention | --c-param | --c-grad | --c-prob | --c-tool) for data, and the surface tokens for everything else. For a tint, use color-mix(in oklab, var(--c-vector) 30%, transparent). In SVG or inline styles use kindVar(kind), kindMix(kind, strength) or signMix(value) from @kit. For canvas, read the color with readToken(element, "--grid") or kindColor(element, kind) from @kit and redraw with onThemeChange. See docs/DESIGN.md.';
    if (!isTest) {
      scan(
        text,
        /(?<![\w&])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b(?![\w-])/g,
        'raw-color',
        (match, line) => {
          const lineText = text.split('\n')[line - 1];
          // "#abc" inside a URL fragment or an id selector is not a color.
          if (
            new RegExp(
              `(?:href|xlink:href|url\\(|getElementById|querySelector(?:All)?)[^\\n]*${match[0]}`,
            ).test(lineText)
          )
            return;
          error('raw-color', id, file, line, `Raw color ${match[0]}.`, colorFix);
        },
      );
      scan(
        text,
        /\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch)\(\s*[-\d.]/g,
        'raw-color',
        (match, line) => {
          error('raw-color', id, file, line, `Raw color function ${match[0].trim()}…).`, colorFix);
        },
      );
      scan(
        text,
        new RegExp(
          `(?<![\\w-])${COLOR_PROPERTY}\\s*[:=]\\s*["'\`]?\\s*${COLOR_NAMES}\\b(?!\\s*[-(\\w])`,
          'gi',
        ),
        'raw-color',
        (match, line) => {
          error('raw-color', id, file, line, `Named color in "${match[0].trim()}".`, colorFix);
        },
      );
    }

    // unknown tokens
    if (tokens) {
      const local = new Set([...text.matchAll(/(--[A-Za-z0-9_-]+)\s*[:=]/g)].map((m) => m[1]));
      for (const match of text.matchAll(/style:(--[A-Za-z0-9_-]+)/g)) local.add(match[1]);
      for (const match of text.matchAll(/setProperty\(\s*['"`](--[A-Za-z0-9_-]+)/g))
        local.add(match[1]);
      scan(text, /var\(\s*(--[A-Za-z0-9_-]+)/g, 'unknown-token', (match, line) => {
        if (tokens.has(match[1]) || local.has(match[1])) return;
        const family = match[1].split('-').slice(0, 3).join('-');
        const close = [...tokens].filter((t) => t.startsWith(family)).slice(0, 8);
        error(
          'unknown-token',
          id,
          file,
          line,
          `var(${match[1]}) is not a design token.`,
          `It is not defined in web/src/styles/ and not set in this file, so it would resolve to nothing. ${close.length ? `Tokens that start alike: ${close.join(', ')}.` : 'See docs/DESIGN.md for the token list.'}`,
        );
      });
    }

    // base-path safety
    scan(text, /\bfetch\(\s*(["'`])(\/[^"'`]*)/g, 'base-path', (match, line) => {
      error(
        'base-path',
        id,
        file,
        line,
        `fetch("${match[2]}…") uses a hard-coded absolute path.`,
        'Load exported data with loadData(lessonId, file) from @core/data, or build the URL with dataUrl() / asset() from @core/paths. The site is served under a base path.',
      );
    });
    scan(
      text,
      /\b(?:href|src|poster|action)\s*=\s*(["'])(\/[^"'/][^"']*|\/)\1/g,
      'base-path',
      (match, line) => {
        error(
          'base-path',
          id,
          file,
          line,
          `${match[0]} is a hard-coded absolute path.`,
          'Use href(), lessonHref(), asset(), dataUrl() or mediaUrl() from @core/paths so the base path is added.',
        );
      },
    );
    scan(text, /import\.meta\.env\.BASE_URL/g, 'base-path', (match, line) => {
      error(
        'base-path',
        id,
        file,
        line,
        'Uses import.meta.env.BASE_URL directly.',
        'BASE_URL has no trailing slash with our config, which is easy to get wrong. Go through the helpers in @core/paths.',
      );
    });

    // nothing from other hosts at runtime
    scan(
      text,
      /(?:\bfetch\(\s*|\bimport\(\s*|\bsrc\s*=\s*|\bnew\s+Worker\(\s*)(["'`])(https?:\/\/[^"'`\s]+)/g,
      'remote-url',
      (match, line) => {
        error(
          'remote-url',
          id,
          file,
          line,
          `Loads ${match[2]} at runtime.`,
          'The site is static and self-contained: no CDNs, no third-party requests. Add the file to the repo through export.py, or use an npm package. The only allowed downloads are optional models through @huggingface/transformers, started by a click that states the size.',
        );
      },
    );

    checkWebImports(id, file, text);

    if (file.endsWith('.svelte')) {
      const runesFix =
        'This project uses Svelte 5 runes: `let { value } = $props()`, `$state`, `$derived`, `$effect`, `onclick={…}`, and snippets ({#snippet} / {@render}) instead of slots.';
      const checks = [
        [/^\s*export\s+let\s+\w+/gm, '`export let` (Svelte 4 props)'],
        [/^\s*\$:\s/gm, '`$:` reactive statement (Svelte 4)'],
        [/\son:[a-z]+(?:\|[a-z|]+)?\s*=/g, '`on:event` directive (Svelte 4)'],
        [/\bcreateEventDispatcher\b/g, '`createEventDispatcher` (Svelte 4)'],
        [/<slot[\s/>]/g, '`<slot>` (Svelte 4)'],
      ];
      for (const [pattern, what] of checks) {
        scan(text, pattern, 'svelte-runes', (match, line) =>
          error('svelte-runes', id, file, line, `Uses ${what}.`, runesFix),
        );
      }
      const name = path.basename(file, '.svelte');
      if (!/^[A-Z][A-Za-z0-9]*$/.test(name))
        error(
          'svelte-runes',
          id,
          file,
          null,
          `Component file "${name}.svelte" is not PascalCase.`,
          'Name component files like the component: AttentionHeatmap.svelte.',
        );
    }

    if (!isTest && !shared) {
      scan(text, /\b(setInterval|setTimeout)\s*\(/g, 'wall-clock', (match, line) => {
        warn(
          'wall-clock',
          id,
          file,
          line,
          `Uses ${match[1]}().`,
          'A scene must be a function of time or step so it can be paused, scrubbed and captured frame by frame. Drive animation with the kit\'s Scene (or a Tween), not with timers. Add "doctor-allow wall-clock: reason" if this timer is not animation (for example a debounce).',
        );
      });
    }

    checkScaffoldTodos(id, file, text);
  }
}

// ------------------------------------------------------------------------ ownership

function gitRaw(...args) {
  return execFileSync('git', args, {
    cwd: ROOT,
    encoding: 'utf8',
    stdio: ['ignore', 'pipe', 'pipe'],
  });
}
const git = (...args) => gitRaw(...args).trim();

function ownedBy(block) {
  const patterns = [new RegExp(`^docs/status/${block}\\.md$`), ...(EXTRA_OWNERSHIP[block] ?? [])];
  const escape = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  for (const [id, lesson] of lessonsById) {
    if (lesson.block !== block) continue;
    const e = escape(id);
    patterns.push(
      new RegExp(`^lessons/${e}/`),
      new RegExp(`^web/src/content/lessons/${e}\\.mdx$`),
      new RegExp(`^web/src/lessons/${e}/`),
      new RegExp(`^web/public/data/${e}/`),
      new RegExp(`^web/public/media/${e}/`),
    );
  }
  for (const module of curriculum.modules) {
    const owner =
      module.lessons.map((l) => l.block).find((b) => b !== 'FW') ?? module.lessons[0].block;
    if (owner !== block) continue;
    const e = escape(module.id);
    patterns.push(
      new RegExp(`^lessons/${e}/README\\.md$`),
      new RegExp(`^web/src/lessons/${e}/_shared/`),
    );
  }
  if (block === 'FW') {
    // FW and FV share the site and its docs (docs/CONVENTIONS.md, section 3).
    patterns.push(...EXTRA_OWNERSHIP.FV);
  }
  return patterns;
}

/** `blocks`: usually one; a thread that holds two passes both, as `--block B01,B17`. */
function checkOwnership(blocks) {
  const block = blocks.join(' and ');
  const known = new Set([...[...lessonsById.values()].map((l) => l.block), ...PLATFORM_BLOCKS]);
  const stranger = blocks.find((b) => !known.has(b));
  if (stranger !== undefined)
    usage(
      `--block ${stranger}: no lesson in curriculum.json belongs to that block (known: ${[...known].sort().join(', ')})`,
    );
  if (options.changed) {
    // The caller (the integrator's merge tool) already knows which files a merge would change.
    const patterns = blocks.flatMap(ownedBy);
    for (const file of options.changed) {
      if (!patterns.some((p) => p.test(file))) {
        error(
          'ownership',
          null,
          file,
          null,
          `Block ${block} changed this file, but does not own it.`,
          `A block edits only its own lesson paths and docs/status/${blocks[0]}.md (docs/CONVENTIONS.md, section 3).`,
        );
      }
    }
    return;
  }
  let base = options.base;
  try {
    if (!base) {
      base = [TRUNK, 'origin/main'].find((ref) => {
        try {
          git('rev-parse', '--verify', '--quiet', ref);
          return true;
        } catch {
          return false;
        }
      });
    }
    if (!base) {
      warn(
        'ownership',
        null,
        null,
        null,
        'Could not find the trunk to compare against, so ownership was not checked.',
        'Run `git fetch origin claude/project-thread-dj56k0`, or pass --base <ref>.',
      );
      return;
    }
    const mergeBase = git('merge-base', 'HEAD', base);
    const patterns = blocks.flatMap(ownedBy);
    const owns = (file) => patterns.some((p) => p.test(file));
    const outside = new Map(); // file -> where it was changed
    const exempt = new Map();

    const commits = git('log', '--no-merges', '--format=%H%x09%s', `${mergeBase}..HEAD`)
      .split('\n')
      .filter(Boolean);
    for (const entry of commits) {
      const [sha, subject] = entry.split('\t');
      const files = git('diff-tree', '--no-commit-id', '--name-only', '-r', sha)
        .split('\n')
        .filter(Boolean);
      for (const file of files) {
        if (owns(file)) continue;
        if (SHARED_FIX.test(subject)) exempt.set(file, `${sha.slice(0, 7)} ${subject}`);
        else outside.set(file, `commit ${sha.slice(0, 7)} "${subject}"`);
      }
    }
    // Porcelain lines are "XY path" and X or Y may be a space, so this output must not be trimmed.
    const uncommitted = gitRaw('status', '--porcelain', '--untracked-files=all')
      .split('\n')
      .filter(Boolean)
      .map((l) => l.slice(3).split(' -> ').pop().replace(/^"|"$/g, ''));
    for (const file of uncommitted)
      if (!owns(file) && !outside.has(file)) outside.set(file, 'uncommitted change');

    // A file changed outside and later restored to the trunk's version is not a problem.
    for (const [file, where] of outside) {
      let unchanged = false;
      try {
        unchanged = git('diff', '--name-only', mergeBase, '--', file) === '';
      } catch {
        /* keep it as a finding */
      }
      if (unchanged && where !== 'uncommitted change') continue;
      const isLock = /(^|\/)(uv\.lock|pnpm-lock\.yaml)$/.test(file);
      error(
        'ownership',
        null,
        file,
        null,
        `Block ${block} changed this file (${where}), but does not own it.`,
        isLock
          ? `Lockfiles are committed by the integrator (uv.lock) or by FW (web/pnpm-lock.yaml). Restore it with \`git checkout ${base} -- ${file}\`. If you really added a dependency, say so under "Dependencies added" in docs/status/${blocks[0]}.md.`
          : `A block edits only its own lesson paths and docs/status/${blocks[0]}.md (docs/CONVENTIONS.md, section 3). Restore the file with \`git checkout ${base} -- ${file}\`, or, if a shared bug blocks you, put the smallest fix in a commit of its own whose subject starts with "fix(kit): " or "fix(harness): " and note it in your status file.`,
      );
    }
    for (const [file, where] of exempt) {
      warn(
        'ownership',
        null,
        file,
        null,
        `Shared file changed by a declared fix (${where}).`,
        `Make sure docs/status/${blocks[0]}.md lists it under "Shared files touched".`,
      );
    }
  } catch (e) {
    warn(
      'ownership',
      null,
      null,
      null,
      `Ownership could not be checked (${String(e.message).split('\n')[0]}).`,
      'Run inside the git checkout, with the trunk fetched.',
    );
  }
}

// ------------------------------------------------------------------------------ run

const discovered = discoverLessons();
const targets = options.lessons.length ? options.lessons : discovered;

if (options.lessons.length === 0) {
  checkCurriculumSync();
  checkStrayFolders();
}

for (const id of targets) {
  const lesson = lessonsById.get(id) ?? null;
  if (!lesson) {
    error(
      'unknown-lesson',
      id,
      null,
      null,
      `"${id}" is not a lesson id from curriculum.json.`,
      'Lesson ids are fixed by the course map. List them with `pnpm new:lesson --list`, and rename or remove the files of this one.',
    );
    continue;
  }
  const hasAnything =
    isDir(`lessons/${id}`) ||
    exists(pagePath(id)) ||
    isDir(`web/src/lessons/${id}`) ||
    isDir(`web/public/data/${id}`);
  if (!hasAnything) {
    if (options.lessons.length)
      error(
        'unknown-lesson',
        id,
        null,
        null,
        'This lesson has no files yet.',
        `Create them with \`pnpm new:lesson ${id}\`.`,
      );
    continue;
  }
  checkPython(id, lesson);
  checkData(id);
  checkMedia(id);
  checkPage(id, lesson);
  checkComponents(id, walk(`web/src/lessons/${id}`));
}

// Module-level shared web code is checked once per module, under the first lesson of that module in scope.
const sharedDone = new Set();
for (const id of targets) {
  const [moduleId] = id.split('/');
  if (sharedDone.has(moduleId) || !lessonsById.has(id)) continue;
  sharedDone.add(moduleId);
  const files = walk(`web/src/lessons/${moduleId}/_shared`);
  if (files.length) checkComponents(`${moduleId}/_shared`, files, { shared: true });
}

if (options.block) checkOwnership(options.block.split(','));

// ---------------------------------------------------------------------------- output

const color =
  process.stdout.isTTY || process.env.FORCE_COLOR
    ? (code, s) => `\x1b[${code}m${s}\x1b[0m`
    : (code, s) => s;
const errors = findings.filter((f) => f.severity === 'error');
const warnings = findings.filter((f) => f.severity === 'warning');
const shown = options.quiet ? errors : findings;

const groups = new Map();
for (const finding of shown) {
  const key = finding.lesson ?? '(repository)';
  if (!groups.has(key)) groups.set(key, []);
  groups.get(key).push(finding);
}
for (const [group, items] of groups) {
  console.log(`\n${color(1, group)}`);
  const fixesShown = new Set();
  for (const f of items) {
    const where = f.file ? `${f.file}${f.line ? `:${f.line}` : ''}` : '';
    const mark = f.severity === 'error' ? color(31, '✖ error  ') : color(33, '▲ warning');
    console.log(`  ${mark} ${color(2, `[${f.rule}]`)} ${where}`);
    console.log(`      ${f.message}`);
    const fixKey = `${f.rule}\n${f.fix}`;
    if (f.fix && !fixesShown.has(fixKey)) console.log(`      ${color(36, 'fix:')} ${f.fix}`);
    else if (f.fix) console.log(`      ${color(36, 'fix:')} same as above`);
    fixesShown.add(fixKey);
  }
}

const checked = `${targets.length} lesson${targets.length === 1 ? '' : 's'}`;
if (errors.length) {
  console.log(
    `\n${color(31, `Lesson doctor: ${errors.length} error(s)`)}, ${warnings.length} warning(s) in ${checked}.`,
  );
  process.exit(1);
}
console.log(
  `\n${color(32, 'Lesson doctor: no errors')}${warnings.length ? `, ${warnings.length} warning(s)` : ''} in ${checked}.`,
);
