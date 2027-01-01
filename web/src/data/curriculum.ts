/**
 * The course map for the site: types and lookups over curriculum.json, at the root of the
 * repository. The lessons and every text about them live there, and only there.
 *
 * A lesson becomes available when its MDX exists in src/content/lessons/<id>.mdx with a status
 * other than "draft"; nobody edits the course map to publish a lesson.
 */
import courseMap from '../../../curriculum.json';

export interface LessonSpec {
  /** Full lesson id: "m04_transformer/l05_build_a_gpt". */
  id: string;
  title: string;
  /** What the learner understands afterwards: `summary` in curriculum.json. */
  understand: string;
  /** The runnable code that comes with the lesson. */
  code: string;
  /** The interactive piece. */
  piece: string;
  /** 0 = regular piece, 1 = star piece (captured to video), 2 = the flagship. */
  star: 0 | 1 | 2;
  /** The block (thread) that owns the lesson. */
  block: string;
  /** Nice to know: no other lesson needs it, and every page that lists it says so. */
  optional: boolean;
}

export interface ModuleSpec {
  /** Module id: "m04_transformer". */
  id: string;
  title: string;
  /** One line that says why the module exists: `summary` in curriculum.json. */
  tagline: string;
  lessons: LessonSpec[];
}

export const curriculum: ModuleSpec[] = courseMap.modules.map((module) => ({
  id: module.id,
  title: module.title,
  tagline: module.summary,
  lessons: module.lessons.map((lesson) => ({
    id: lesson.id,
    title: lesson.title,
    understand: lesson.summary,
    code: lesson.code,
    piece: lesson.piece,
    star: lesson.star as LessonSpec['star'],
    block: lesson.block,
    optional: Boolean('optional' in lesson && lesson.optional),
  })),
}));

export const allLessons: LessonSpec[] = curriculum.flatMap((m) => m.lessons);

/** How many lessons the course has, without the optional ones. */
export const lessonCount = allLessons.filter((lesson) => !lesson.optional).length;

export function findModule(moduleId: string): ModuleSpec | undefined {
  return curriculum.find((m) => m.id === moduleId);
}

export function findLesson(lessonId: string): LessonSpec | undefined {
  return allLessons.find((l) => l.id === lessonId);
}

/** Two-digit module number shown in the course map: "m04_transformer" -> "04". */
export function moduleNumber(moduleId: string): string {
  return moduleId.slice(1, 3);
}

/** Position of a lesson inside its module, starting at 1. */
export function lessonNumber(lessonId: string): number {
  const m = findModule(lessonId.split('/')[0]);
  return m ? m.lessons.findIndex((l) => l.id === lessonId) + 1 : 0;
}
