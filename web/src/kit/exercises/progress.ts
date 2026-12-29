/**
 * Learner progress, kept in this browser only (localStorage, no account, no server).
 *
 * What is stored, under one key:
 *
 *   {
 *     v: 1,
 *     lessons: { "<lessonKey>": { seen: "<ISO date>", ids: ["<exerciseId>", …], done: { "<exerciseId>": "<ISO date>" } } },
 *     tests:   { "<moduleId>": { best: 7, total: 9, at: "<ISO date>" } }
 *   }
 *
 * `ids` is the list of exercises found on the lesson page the last time it was opened (the
 * lesson layout records it), so a course map can say "3 of 5" without loading the lesson.
 *
 * `lessonKey` is the lesson id without the lesson's number, so renumbering lessons keeps the
 * ticks. Records saved earlier under full ids are read as well. Look a lesson up with
 * `lessonProgress(data, lessonId)`, never with `data.lessons[lessonId]`.
 *
 * Everything here is safe to call on the server and when storage is blocked: reads return an
 * empty record and writes do nothing.
 */

export const PROGRESS_KEY = 'aio:progress:v1';
/** Fired on `window` after every write in this tab. Other tabs get the native `storage` event. */
export const PROGRESS_EVENT = 'aio:progress';
/** A module test counts as passed from this share of right answers. */
export const TEST_PASS_SHARE = 0.7;

export interface LessonProgress {
  /** When the lesson page was first opened. */
  seen?: string;
  /** Exercise ids present on the page at the last visit. */
  ids?: string[];
  /** Exercise id → when it was completed. */
  done: Record<string, string>;
}

export interface TestResult {
  best: number;
  total: number;
  at: string;
}

export interface ProgressData {
  v: 1;
  lessons: Record<string, LessonProgress>;
  tests: Record<string, TestResult>;
}

/** Stores of other pages that a reset clears as well. */
const COMPANION_KEYS = ['aio:known:v1', 'aio:tree:v1', 'aio:route:v1'];

export type LessonState = 'new' | 'seen' | 'started' | 'done';

/** `m06_x/l03_tool_use` → `m06_x/tool_use`. Anything that is not a lesson id stays as it is. */
export function lessonKey(lessonId: string): string {
  return lessonId.replace(/^(m\d+_[^/]+\/)[a-z]\d+_/, '$1');
}

/** What is saved about a lesson, by its id. */
export function lessonProgress(data: ProgressData, lessonId: string): LessonProgress | undefined {
  return data.lessons[lessonKey(lessonId)];
}

/** Two records of one lesson, saved under different numbers: earliest dates, every tick. */
function merge(a: LessonProgress, b: LessonProgress): LessonProgress {
  const out: LessonProgress = { done: { ...a.done } };
  for (const [exercise, at] of Object.entries(b.done)) {
    const before = out.done[exercise];
    if (!before || at < before) out.done[exercise] = at;
  }
  const seen = [a.seen, b.seen].filter((x) => x !== undefined).sort()[0];
  if (seen !== undefined) out.seen = seen;
  const ids = b.ids ?? a.ids;
  if (ids) out.ids = ids;
  return out;
}

function empty(): ProgressData {
  return { v: 1, lessons: {}, tests: {} };
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

/** Accepts whatever is in storage and returns a well-formed record (bad parts are dropped). */
export function parseProgress(raw: string | null | undefined): ProgressData {
  const out = empty();
  if (!raw) return out;
  let value: unknown;
  try {
    value = JSON.parse(raw);
  } catch {
    return out;
  }
  if (!isRecord(value) || value.v !== 1) return out;
  if (isRecord(value.lessons)) {
    for (const [id, entry] of Object.entries(value.lessons)) {
      if (!isRecord(entry)) continue;
      const lesson: LessonProgress = { done: {} };
      if (typeof entry.seen === 'string') lesson.seen = entry.seen;
      if (Array.isArray(entry.ids)) {
        lesson.ids = entry.ids.filter((x): x is string => typeof x === 'string');
      }
      if (isRecord(entry.done)) {
        for (const [exercise, at] of Object.entries(entry.done)) {
          if (typeof at === 'string') lesson.done[exercise] = at;
        }
      }
      const key = lessonKey(id);
      const other = out.lessons[key];
      out.lessons[key] = other ? merge(other, lesson) : lesson;
    }
  }
  if (isRecord(value.tests)) {
    for (const [id, entry] of Object.entries(value.tests)) {
      if (!isRecord(entry)) continue;
      const { best, total, at } = entry;
      if (typeof best !== 'number' || typeof total !== 'number') continue;
      // A score is a whole number of right answers, from 0 to a whole number of questions.
      if (
        Number.isInteger(best) &&
        Number.isInteger(total) &&
        total > 0 &&
        best >= 0 &&
        best <= total
      ) {
        out.tests[id] = { best, total, at: typeof at === 'string' ? at : '' };
      }
    }
  }
  return out;
}

/**
 * The store, or null on the server and where storage is blocked. In a browser that blocks
 * storage, merely reading `window.localStorage` throws, so even the check sits in a `try`.
 */
function storage(): Storage | null {
  try {
    return typeof localStorage === 'undefined' ? null : localStorage;
  } catch {
    return null;
  }
}

export function readProgress(): ProgressData {
  const store = storage();
  if (!store) return empty();
  try {
    return parseProgress(store.getItem(PROGRESS_KEY));
  } catch {
    return empty();
  }
}

function write(data: ProgressData): void {
  const store = storage();
  if (!store) return;
  try {
    store.setItem(PROGRESS_KEY, JSON.stringify(data));
  } catch {
    return; // Storage is full or blocked: the page works, it just does not remember.
  }
  window.dispatchEvent(new CustomEvent(PROGRESS_EVENT));
}

function update(change: (data: ProgressData) => boolean): void {
  const data = readProgress();
  if (change(data)) write(data);
}

function lessonOf(data: ProgressData, lessonId: string): LessonProgress {
  return (data.lessons[lessonKey(lessonId)] ??= { done: {} });
}

function now(): string {
  return new Date().toISOString();
}

/** Called by the lesson layout: remembers the visit and which exercises the page has. */
export function recordVisit(lessonId: string, exerciseIds: string[]): void {
  update((data) => {
    const lesson = lessonOf(data, lessonId);
    const ids = [...new Set(exerciseIds)];
    const same = lesson.ids?.length === ids.length && ids.every((id, i) => lesson.ids?.[i] === id);
    if (lesson.seen && same) return false;
    lesson.seen ??= now();
    lesson.ids = ids;
    return true;
  });
}

export function markDone(lessonId: string, exerciseId: string): void {
  update((data) => {
    const lesson = lessonOf(data, lessonId);
    if (lesson.done[exerciseId]) return false;
    lesson.done[exerciseId] = now();
    return true;
  });
}

export function isDone(lessonId: string, exerciseId: string): boolean {
  return Boolean(lessonProgress(readProgress(), lessonId)?.done[exerciseId]);
}

/** Keeps the best score of a module test. */
export function saveTestResult(moduleId: string, score: number, total: number): void {
  update((data) => {
    const before = data.tests[moduleId];
    if (before && before.total === total && before.best >= score) return false;
    data.tests[moduleId] = { best: score, total, at: now() };
    return true;
  });
}

export function testPassed(result: TestResult | undefined): boolean {
  return Boolean(result && result.best / result.total >= TEST_PASS_SHARE);
}

/** How many of the exercises currently on a lesson page are done. */
export function lessonCount(lesson: LessonProgress | undefined): { done: number; total: number } {
  if (!lesson) return { done: 0, total: 0 };
  const ids = lesson.ids ?? Object.keys(lesson.done);
  return { done: ids.filter((id) => lesson.done[id]).length, total: ids.length };
}

/**
 * new: never opened. seen: opened, nothing done (or nothing to do yet).
 * started: some exercises done. done: every exercise on the page done.
 * A lesson without exercises is "done" once it has been opened.
 */
export function lessonState(lesson: LessonProgress | undefined): LessonState {
  if (!lesson?.seen && !Object.keys(lesson?.done ?? {}).length) return 'new';
  const { done, total } = lessonCount(lesson);
  if (total === 0) return 'done';
  if (done === 0) return 'seen';
  return done >= total ? 'done' : 'started';
}

export function resetProgress(): void {
  const store = storage();
  if (!store) return;
  try {
    store.removeItem(PROGRESS_KEY);
    // What other pages remember about the learner: known lessons, the lit tree, the route.
    for (const key of COMPANION_KEYS) store.removeItem(key);
    for (const key of Object.keys(store)) if (key.startsWith('aio:code:')) store.removeItem(key);
    // The answers kept for this tab go too, or a reset lesson would still look solved.
    for (const key of Object.keys(sessionStorage)) {
      if (/^aio-(quiz|predict|order|fill):/.test(key)) sessionStorage.removeItem(key);
    }
  } catch {
    // Storage is blocked: there is nothing to clear.
  }
  window.dispatchEvent(new CustomEvent(PROGRESS_EVENT));
}

/** Calls `listener` after every change, in this tab or another. Returns the unsubscribe. */
export function onProgress(listener: () => void): () => void {
  if (typeof window === 'undefined') return () => {};
  const onStorage = (event: StorageEvent) => {
    if (event.key === null || event.key === PROGRESS_KEY) listener();
  };
  window.addEventListener(PROGRESS_EVENT, listener);
  window.addEventListener('storage', onStorage);
  return () => {
    window.removeEventListener(PROGRESS_EVENT, listener);
    window.removeEventListener('storage', onStorage);
  };
}

/**
 * The lesson an element belongs to: the id on the enclosing `[data-lesson]` (the lesson
 * layout sets it), or the page path for pages that are not lessons (the kit gallery).
 */
export function lessonIdOf(element: Element | null | undefined): string {
  const holder = element?.closest<HTMLElement>('[data-lesson]');
  if (holder?.dataset.lesson) return holder.dataset.lesson;
  return typeof location === 'undefined' ? 'page' : `page:${location.pathname}`;
}
