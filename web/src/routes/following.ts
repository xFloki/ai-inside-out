/**
 * The route a learner follows, kept in this browser only:
 *
 *   localStorage["aio:route:v1"] = { "id": "<route id>", "at": { "<route id>": "<lesson id>" } }
 *
 * `id` is the route being followed, or absent. `at` keeps the learner's place on every route
 * they began, so trying the other one loses nothing. Lesson progress itself is read from the
 * kit's store and never written here. Every call is safe when storage is blocked.
 */
import { onProgress, lessonState, readProgress, type ProgressData } from '@kit/exercises/progress';

export const ROUTE_KEY = 'aio:route:v1';

export interface Following {
  id?: string;
  at: Record<string, string>;
}

export function parseFollowing(raw: string | null): Following {
  const out: Following = { at: {} };
  try {
    const value: unknown = JSON.parse(raw ?? 'null');
    if (typeof value !== 'object' || value === null) return out;
    const { id, at } = value as Record<string, unknown>;
    if (typeof id === 'string' && id) out.id = id;
    if (typeof at === 'object' && at !== null) {
      for (const [route, lesson] of Object.entries(at)) {
        if (typeof lesson === 'string') out.at[route] = lesson;
      }
    }
  } catch {
    // Not ours or broken: start clean.
  }
  return out;
}

export function readFollowing(): Following {
  try {
    return parseFollowing(localStorage.getItem(ROUTE_KEY));
  } catch {
    return { at: {} };
  }
}

function write(next: Following): void {
  try {
    localStorage.setItem(ROUTE_KEY, JSON.stringify(next));
  } catch {
    // Storage is blocked: the pages work, they just do not remember.
  }
}

/** Follows a route, from `lesson` if given, otherwise from where the learner was. */
export function follow(id: string, lesson?: string): void {
  const { at } = readFollowing();
  write({ id, at: lesson ? { ...at, [id]: lesson } : at });
}

/** Stops following, and keeps the place in case they come back. */
export function unfollow(): void {
  write({ at: readFollowing().at });
}

/**
 * Calls `paint` when the route or the progress may have changed: here, in another tab, or while
 * the page was in the Back button's cache. A progress reset clears the places too.
 */
export function onFollowing(paint: () => void): void {
  onProgress(() => {
    if (Object.keys(readProgress().lessons).length === 0) write({ at: {} });
    paint();
  });
  window.addEventListener('storage', (event) => {
    if (event.key === ROUTE_KEY) paint();
  });
  window.addEventListener('pageshow', (event) => {
    if (event.persisted) paint();
  });
}

/**
 * Where "Continue" goes: the stop the learner was at, or the next one that is not done.
 * Undefined after the last stop, even if an exercise was skipped earlier: the marks show that.
 */
export function resumeAt(
  stops: string[],
  progress: ProgressData,
  at: string | undefined,
  /** The stops with the optional ones, for a learner who is at one of those. */
  all: string[] = stops,
): string | undefined {
  const list = at !== undefined && !stops.includes(at) && all.includes(at) ? all : stops;
  const from = at === undefined ? 0 : Math.max(0, list.indexOf(at));
  return list.slice(from).find((id) => lessonState(progress.lessons[id]) !== 'done');
}
