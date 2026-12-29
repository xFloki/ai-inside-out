/**
 * The route a learner follows, kept in this browser only:
 *
 *   localStorage["aio:route:v1"] = { "id": "<route id>", "at": "<lesson id>" }
 *
 * `at` is the last stop they opened. Lesson progress itself is read from the kit's store and
 * never written here. Every call is safe when storage is blocked.
 */
import { lessonState, type ProgressData } from '@kit/exercises/progress';

export const ROUTE_KEY = 'aio:route:v1';
export const ROUTE_EVENT = 'aio:route';

export interface Following {
  id: string;
  at?: string;
}

export function parseFollowing(raw: string | null): Following | undefined {
  try {
    const value: unknown = JSON.parse(raw ?? 'null');
    if (typeof value !== 'object' || value === null) return undefined;
    const { id, at } = value as Record<string, unknown>;
    if (typeof id !== 'string' || !id) return undefined;
    return typeof at === 'string' ? { id, at } : { id };
  } catch {
    return undefined;
  }
}

export function readFollowing(): Following | undefined {
  try {
    return parseFollowing(localStorage.getItem(ROUTE_KEY));
  } catch {
    return undefined;
  }
}

export function follow(next: Following | undefined): void {
  try {
    if (next) localStorage.setItem(ROUTE_KEY, JSON.stringify(next));
    else localStorage.removeItem(ROUTE_KEY);
  } catch {
    return;
  }
  window.dispatchEvent(new CustomEvent(ROUTE_EVENT));
}

/**
 * Where "Continue" goes: the stop the learner was at, or the one after it once its exercises
 * are done. Without a last stop, the first one that is not done. Undefined when all are done.
 */
export function resumeAt(
  stops: string[],
  progress: ProgressData,
  at: string | undefined,
  /** The stops with the optional ones, for a learner who is at one of those. */
  all: string[] = stops,
): string | undefined {
  const open = (id: string) => lessonState(progress.lessons[id]) !== 'done';
  const list = at !== undefined && !stops.includes(at) && all.includes(at) ? all : stops;
  const from = at === undefined ? -1 : list.indexOf(at);
  return list.slice(Math.max(0, from)).find(open) ?? stops.find(open);
}
