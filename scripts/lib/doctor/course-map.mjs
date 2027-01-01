// Rules for the whole repository: curriculum.json itself, and folders that belong to no module.

import { LESSON_ID } from '../curriculum.mjs';
import { curriculum, exists, isDir, listDir, moduleIds, read } from './repo.mjs';
import { error, lineAt } from './report.mjs';

/** curriculum.json is the only copy of the course map, so what it says must be complete and consistent. */
export function checkCurriculum() {
  const file = 'curriculum.json';
  const text = read(file);
  const problem = (id, message, fix) => {
    const at = text.indexOf(`"id": "${id}"`);
    error('curriculum', null, file, at < 0 ? null : lineAt(text, at), `${id}: ${message}`, fix);
  };
  const needText = (entry, keys) => {
    const missing = keys.filter((key) => typeof entry[key] !== 'string' || !entry[key].trim());
    if (missing.length)
      problem(
        entry.id,
        `no text in ${missing.map((key) => `"${key}"`).join(', ')}.`,
        'The README and the site show these texts. Copy the fields of a neighbor and fill them in.',
      );
  };
  const seen = new Set();
  const once = (id) => {
    if (seen.has(id)) problem(id, 'this id appears twice.', 'Every id is used once: rename one.');
    seen.add(id);
  };
  for (const module of curriculum.modules) {
    once(module.id);
    needText(module, ['title', 'summary']);
    module.lessons.forEach((lesson, i) => {
      once(lesson.id);
      needText(lesson, ['title', 'block', 'summary', 'code', 'piece']);
      if (!LESSON_ID.test(lesson.id) || !lesson.id.startsWith(`${module.id}/`))
        problem(
          lesson.id,
          `not a lesson id of ${module.id}.`,
          `Lesson ids have the form ${module.id}/l01_name.`,
        );
      if (![0, 1, 2].includes(lesson.star))
        problem(
          lesson.id,
          `"star" is ${JSON.stringify(lesson.star)}.`,
          'Use 0 for a regular piece, 1 for a star piece and 2 for the flagship.',
        );
      if (lesson.order !== i + 1)
        problem(
          lesson.id,
          `"order" is ${lesson.order}, but it is lesson ${i + 1} of its module.`,
          'Lessons are listed in learning order. To move one, use scripts/reorder-lessons.mjs.',
        );
    });
  }

  // The site's module only adds types and lookups. Comments there may name a lesson.
  const site = 'web/src/data/curriculum.ts';
  if (!exists(site)) return;
  const code = read(site).replace(/\/\*[\s\S]*?\*\//g, (comment) => comment.replace(/[^\n]/g, ' '));
  const copied = /['"`](?:m\d{2}_[a-z0-9_]+\/)?[lc]\d{2}_[a-z0-9_]+['"`]/.exec(code);
  if (copied)
    error(
      'curriculum',
      null,
      site,
      lineAt(code, copied.index),
      `Names the lesson ${copied[0]}: the course map has a second copy again.`,
      'Lesson data lives only in curriculum.json. Add a field there and read it here.',
    );
}

export function checkStrayFolders() {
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
