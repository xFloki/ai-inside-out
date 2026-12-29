// Shared helpers for the scripts in this folder: the course map, lesson ids and paths.

import { readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
export const LESSON_ID = /^m\d{2}_[a-z0-9_]+\/[lc]\d{2}_[a-z0-9_]+$/;
export const SITE_URL = 'https://xfloki.github.io/ai-inside-out';
export const REPO_URL = 'https://github.com/xFloki/ai-inside-out';

let cached = null;

/** The parsed curriculum.json: { modules: [{ id, title, summary, lessons: [...] }] }. */
export function loadCurriculum() {
  cached ??= JSON.parse(readFileSync(path.join(ROOT, 'curriculum.json'), 'utf8'));
  return cached;
}

/** Every lesson with its module attached, in learning order. */
export function allLessons() {
  return loadCurriculum().modules.flatMap((module) =>
    module.lessons.map((lesson) => ({ ...lesson, module })),
  );
}

export function findLesson(lessonId) {
  return allLessons().find((lesson) => lesson.id === lessonId) ?? null;
}

/** Block ids in the order they first appear in a module (the first one owns the module's shared files). */
export function moduleOwner(moduleId) {
  const module = loadCurriculum().modules.find((m) => m.id === moduleId);
  if (!module) return null;
  // FW only owns the reference lesson; the module's shared files go to the first section block.
  return module.lessons.map((l) => l.block).find((b) => b !== 'FW') ?? module.lessons[0].block;
}

/** "m04_transformer" -> "transformer"; "l05_build_a_gpt" -> "build_a_gpt". */
export function stripPrefix(part) {
  return part.replace(/^[a-z]\d+_/, '');
}

/** "m04_transformer/l05_build_a_gpt" -> "/transformer/build-a-gpt/". */
export function lessonUrlPath(lessonId) {
  const [module, lesson] = lessonId.split('/');
  return `/${stripPrefix(module).replaceAll('_', '-')}/${stripPrefix(lesson).replaceAll('_', '-')}/`;
}

/** Normalises what people type: strips "lessons/", trailing slashes and ".mdx". */
export function normalizeLessonId(input) {
  return input
    .replace(/\\/g, '/')
    .replace(/^(\.\/)?(lessons|web\/src\/content\/lessons|web\/src\/lessons)\//, '')
    .replace(/\.mdx$/, '')
    .replace(/\/+$/, '');
}

/** The paths a lesson is made of, relative to the repo root. */
export function lessonPaths(lessonId) {
  return {
    python: `lessons/${lessonId}`,
    page: `web/src/content/lessons/${lessonId}.mdx`,
    components: `web/src/lessons/${lessonId}`,
    data: `web/public/data/${lessonId}`,
    media: `web/public/media/${lessonId}`,
  };
}

/** Suggests the closest known lesson ids for a mistyped one. */
export function suggestLessons(input, limit = 3) {
  const needle = input.toLowerCase();
  const tokens = needle.split(/[^a-z0-9]+/).filter((t) => t.length > 2 && !/^[mlc]\d+$/.test(t));
  return allLessons()
    .map((lesson) => ({
      id: lesson.id,
      score:
        tokens.filter((t) => lesson.id.includes(t)).length + (lesson.id.includes(needle) ? 5 : 0),
    }))
    .filter((x) => x.score > 0)
    .sort((a, b) => b.score - a.score)
    .slice(0, limit)
    .map((x) => x.id);
}
