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
// Options: --base <git ref>   what --block compares against (default: origin/main)
//          --root <dir>       run against another checkout (used by the doctor's own tests)
//          --quiet            print errors only
//
// Every finding names the file, the rule and how to fix it. Errors fail the run; warnings do not.
// A line can opt out of one rule with a reason, and reviewers read those reasons:
//     // doctor-allow raw-color: canvas gradient stops need numeric values
// Rules are documented in docs/CONVENTIONS.md; change both together.
//
// The rules live in scripts/lib/doctor/, one file per part of a lesson.

import path from 'node:path';
import { LESSON_ID } from './lib/curriculum.mjs';
import { options, ROOT, usage } from './lib/doctor/options.mjs';
import { checkComponents } from './lib/doctor/components.mjs';
import { checkCurriculum, checkStrayFolders } from './lib/doctor/course-map.mjs';
import { checkData, checkMedia } from './lib/doctor/data-media.mjs';
import { checkOwnership } from './lib/doctor/ownership.mjs';
import { checkPage } from './lib/doctor/page.mjs';
import { pagePath } from './lib/doctor/page-file.mjs';
import { checkPython } from './lib/doctor/python.mjs';
import { discoverLessons, exists, isDir, lessonsById, walk } from './lib/doctor/repo.mjs';
import { error, printReport } from './lib/doctor/report.mjs';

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

const discovered = discoverLessons();
const targets = options.lessons.length ? options.lessons : discovered;

if (options.lessons.length === 0) {
  checkCurriculum();
  checkStrayFolders();
}

for (const id of targets) {
  const lesson = lessonsById.get(id) ?? null;
  if (!lesson) {
    // git leaves __pycache__ behind when a lesson is renamed: a folder with only caches is no lesson.
    const left = ['lessons', 'web/src/lessons', 'web/public/data', 'web/public/media']
      .flatMap((base) => walk(`${base}/${id}`))
      .concat(exists(pagePath(id)) ? [pagePath(id)] : []);
    if (options.lessons.length === 0 && left.length === 0) continue;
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

if (!printReport(targets.length)) process.exit(1);
