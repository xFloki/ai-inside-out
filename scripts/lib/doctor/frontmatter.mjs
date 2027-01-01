// The rule for a page's frontmatter: exactly the agreed fields, with valid values.

import { STATUSES } from './page-file.mjs';
import { courseOrder, lessonsById } from './repo.mjs';
import { error, warn } from './report.mjs';

const SUMMARY_MAX = 220;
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

export function checkFrontmatter({ id, lesson, file, data, yamlError }) {
  if (!data || typeof data !== 'object') {
    error(
      'frontmatter',
      id,
      file,
      1,
      `The frontmatter could not be read (${yamlError ?? 'it is empty'}).`,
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
}
