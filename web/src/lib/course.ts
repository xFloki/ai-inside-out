/**
 * Server-side view of the course: the curriculum manifest joined with the
 * lessons that actually exist in the content collection. Used by pages and
 * layouts only (it imports astro:content), never by islands.
 */
import { getCollection, type CollectionEntry } from 'astro:content';
import { curriculum, findModule, type LessonSpec, type ModuleSpec } from '@/data/curriculum';
import { href, lessonHref, modulePath } from '@core/paths';
import type { ModuleQuestion } from '@kit/exercises/module-test';
import { defineQuestions, type TestQuestion } from '@kit/exercises/questions';

export type LessonEntry = CollectionEntry<'lessons'>;

/** available: published. draft: exists but only shown in dev. planned: not written yet. */
export type LessonState = 'available' | 'draft' | 'planned';

export interface CourseLesson {
  spec: LessonSpec;
  entry?: LessonEntry;
  state: LessonState;
  /** Set only when the page exists in this build. */
  href?: string;
  number: number;
}

export interface CourseModule {
  spec: ModuleSpec;
  lessons: CourseLesson[];
  /** Lessons that are ready to read. Drafts do not count, as in scripts/build-readme.mjs. */
  availableCount: number;
}

/**
 * Drafts are built in dev and when AIO_DRAFTS=1 (the verify script sets it),
 * and left out of a normal production build.
 */
export const SHOW_DRAFTS: boolean = import.meta.env.DEV || process.env.AIO_DRAFTS === '1';

export function isPublished(entry: LessonEntry): boolean {
  return entry.data.status !== 'draft' || SHOW_DRAFTS;
}

/** Lessons that get a page in this build. */
export async function getBuiltLessons(): Promise<LessonEntry[]> {
  const all = await getCollection('lessons');
  return all.filter(isPublished);
}

export async function getCourse(): Promise<CourseModule[]> {
  const built = await getBuiltLessons();
  const byId = new Map(built.map((e) => [e.id, e]));
  return curriculum.map((spec) => {
    const lessons = spec.lessons.map((lesson, i): CourseLesson => {
      const entry = byId.get(lesson.id);
      const state: LessonState = !entry
        ? 'planned'
        : entry.data.status === 'draft'
          ? 'draft'
          : 'available';
      return {
        spec: lesson,
        entry,
        state,
        href: entry ? lessonHref(lesson.id) : undefined,
        number: i + 1,
      };
    });
    return { spec, lessons, availableCount: lessons.filter((l) => l.state === 'available').length };
  });
}

/** Previous and next lessons that have a page, in course order. */
export async function getNeighbors(
  lessonId: string,
): Promise<{ prev?: CourseLesson; next?: CourseLesson }> {
  const course = await getCourse();
  const flat = course.flatMap((m) => m.lessons).filter((l) => l.href);
  const i = flat.findIndex((l) => l.spec.id === lessonId);
  if (i < 0) return {};
  return { prev: flat[i - 1], next: flat[i + 1] };
}

/** Every lesson's questions.ts, keyed by its path from here: "../lessons/<module>/<lesson>/questions.ts". */
const QUESTION_FILES = import.meta.glob<{ default: TestQuestion[] }>(
  '../lessons/*/*/questions.ts',
  { eager: true },
);

/**
 * The questions of a module's test: the `questions.ts` of every lesson of the module that has
 * a page in this build (so a draft's questions stay out of production), in lesson order.
 * An empty list means the module has no test page.
 */
export async function getModuleQuestions(moduleId: string): Promise<ModuleQuestion[]> {
  const built = new Set((await getBuiltLessons()).map((entry) => entry.id));
  const lessons = (findModule(moduleId)?.lessons ?? []).filter((lesson) => built.has(lesson.id));
  return lessons.flatMap((lesson) => {
    const file = QUESTION_FILES[`../lessons/${lesson.id}/questions.ts`];
    if (!file) return [];
    if (!Array.isArray(file.default)) {
      throw new Error(
        `web/src/lessons/${lesson.id}/questions.ts must "export default defineQuestions([...])".`,
      );
    }
    // Validated again here, so a file that skipped defineQuestions still fails the build.
    return defineQuestions(file.default).map((question) => ({
      key: `${lesson.id}#${question.id}`,
      lessonId: lesson.id,
      lessonTitle: lesson.title,
      lessonHref: lessonHref(lesson.id),
      question,
    }));
  });
}

/** The page of a module's test. It exists only when `getModuleQuestions` returns something. */
export function moduleTestHref(moduleId: string): string {
  return href(`${modulePath(moduleId)}test/`);
}

/** Rough reading time: 220 words a minute, plus two minutes of playing per lesson. */
export function estimateMinutes(body: string | undefined): number {
  const words = (body ?? '').split(/\s+/).filter(Boolean).length;
  return Math.max(5, Math.round(words / 220) + 2);
}
