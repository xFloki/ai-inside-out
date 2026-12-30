/**
 * The recorded gates and the recorded day, and the alarm of monitor.py in TypeScript so the
 * learner can set it. production.test.ts checks the alarm against Python's.
 */

export const LESSON = 'm15_ai_engineering/l06_from_laptop_to_production';

export const GATES = ['tests', 'container', 'answers', 'live'] as const;
export type Gate = (typeof GATES)[number];

export interface Result {
  passed: boolean;
  seconds: number;
  /** The last thing the gate printed. */
  says: string;
}

export interface Gates {
  needed: number;
  cases: number;
  edits: Record<string, string[]>;
  changes: Record<string, Partial<Record<Gate, Result>>>;
}

export interface Note {
  message: string;
  model: string;
  answer: string;
  problem: string | null;
  queue: string;
  order: string | null;
  ms: number;
  right: boolean;
}

export interface Live {
  window: number;
  limit: number;
  notes: Note[];
  alarms: { window: number; limit: number; at: number | null }[];
  shares: (number | null)[];
}

/** The model server was swapped after this many messages. */
export const swapAfter = (notes: Note[]): number =>
  notes.findIndex((note) => note.model !== notes[0].model);

/** After each message: the share of bad ones among the last `window`. */
export function recentShare(bad: boolean[], window: number): (number | null)[] {
  let count = 0;
  return bad.map((isBad, i) => {
    count += Number(isBad);
    if (i >= window) count -= Number(bad[i - window]);
    return i + 1 >= window ? count / window : null;
  });
}

/** The number of the message that sets the alarm off, counting from 1. */
export function firstAlarm(bad: boolean[], window: number, limit: number): number | null {
  const at = recentShare(bad, window).findIndex((share) => share !== null && share > limit);
  return at < 0 ? null : at + 1;
}

/** The middle value, as Python's statistics.median gives it. */
export function median(values: number[]): number {
  const sorted = [...values].sort((a, b) => a - b);
  const half = sorted.length / 2;
  return sorted.length % 2 ? sorted[Math.floor(half)] : (sorted[half - 1] + sorted[half]) / 2;
}
