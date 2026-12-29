/**
 * Lessons the learner says they know already, kept in this browser only:
 *
 *   localStorage["aio:known:v1"] = ["<lesson key>", …]
 *
 * They light up the tree but never count as exercises done: that is the kit's store. If storage
 * is blocked, the list lives as long as the page.
 */
import { lessonKey, onProgress } from '@kit/exercises/progress';

export const KNOWN_KEY = 'aio:known:v1';

let memory: string[] = [];

export function parseKnown(raw: string | null): string[] {
  try {
    const value: unknown = JSON.parse(raw ?? '[]');
    if (!Array.isArray(value)) return [];
    return [...new Set(value.filter((x): x is string => typeof x === 'string').map(lessonKey))];
  } catch {
    return [];
  }
}

export function readKnown(): Set<string> {
  try {
    return new Set(parseKnown(localStorage.getItem(KNOWN_KEY)));
  } catch {
    return new Set(memory);
  }
}

export function isKnown(known: Set<string>, lessonId: string): boolean {
  return known.has(lessonKey(lessonId));
}

function write(known: Set<string>): void {
  memory = [...known];
  try {
    localStorage.setItem(KNOWN_KEY, JSON.stringify(memory));
  } catch {
    // Storage is blocked: `memory` keeps it for this page.
  }
}

const TREE_KEY = 'aio:tree:v1';
let lastLit: string[] | undefined;

/**
 * Remembers which lamps are lit, and returns the ones lit since the last time. None on the first
 * visit: there is nothing to compare with.
 */
export function newlyLit(lit: string[]): string[] {
  const now = lit.map(lessonKey);
  let before = lastLit;
  lastLit = now;
  try {
    const raw = localStorage.getItem(TREE_KEY);
    before = raw === null ? undefined : parseKnown(raw);
    localStorage.setItem(TREE_KEY, JSON.stringify(now));
  } catch {
    // Storage is blocked: compare with what this page showed.
  }
  return before ? lit.filter((id) => !before.includes(lessonKey(id))) : [];
}

export function toggleKnown(lessonId: string): void {
  const known = readKnown();
  const key = lessonKey(lessonId);
  if (!known.delete(key)) known.add(key);
  write(known);
}

/** Calls `paint` when the list or the progress changes. `resetProgress` clears the list too. */
export function onKnown(paint: () => void): void {
  onProgress(paint);
  window.addEventListener('storage', (event) => {
    if (event.key === KNOWN_KEY) paint();
  });
  window.addEventListener('pageshow', (event) => {
    if (event.persisted) paint();
  });
}
