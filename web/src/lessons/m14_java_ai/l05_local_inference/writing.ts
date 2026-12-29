/**
 * The recorded text (web/public/data/m14_java_ai/l05_local_inference/writing.json, written by
 * Export.java) and the running totals of the work behind it.
 */
export const LESSON = 'm14_java_ai/l05_local_inference';

export interface WritingStep {
  text: string;
  top: { text: string; probability: number }[];
  /** Multiplications for this character. */
  withCache: number;
  withoutCache: number;
}
export interface WritingData {
  prompt: string;
  weights: number;
  steps: WritingStep[];
}

/** Multiplications for the first `count` characters. */
export function totals(steps: WritingStep[], count: number) {
  let withCache = 0;
  let withoutCache = 0;
  for (const step of steps.slice(0, count)) {
    withCache += step.withCache;
    withoutCache += step.withoutCache;
  }
  return { withCache, withoutCache, ratio: withCache ? withoutCache / withCache : 1 };
}

export type CellState = 'read' | 'kept' | 'new' | 'later';

/** What happens to each character of the text while character `count` (from 1) is written. */
export function cellStates(prompt: number, total: number, count: number, cache: boolean) {
  const fresh = prompt + count - 1; // the index of the character being written
  return Array.from({ length: prompt + total }, (_, i): CellState => {
    if (i > fresh) return 'later';
    if (i === fresh) return 'new';
    const unread = count === 1 || i === fresh - 1;
    return cache && !unread ? 'kept' : 'read';
  });
}

/** A character as it is shown in a cell. */
export const visible = (text: string) => (text === '\n' ? '↵' : text === ' ' ? '␣' : text);
