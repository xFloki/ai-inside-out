/**
 * What an exercise of web/src/build/ is made of. The first one is ./line-fit.ts.
 *
 * All text may hold `backticks`, which the page sets as code.
 */
import type { DataKind } from '@kit/kinds';
import type { RunResult } from './python/python';

export interface Verdict {
  right: boolean;
  /** What the teacher says: what the code did, and what that means. Never only "wrong". */
  say: string;
}

export interface BuildStep {
  id: string;
  /** Short name for the row of steps. */
  short: string;
  title: string;
  /** What to write, one paragraph per item. */
  task: string[];
  starter: string;
  solution: string;
  /** From a push in the right direction to nearly the answer. The solution comes after the last. */
  hints: string[];
  questions: { q: string; a: string }[];
  /** Which data xs and ys hold: the three points you can check by hand, or the lesson's 20. */
  data: 'three' | 'twenty';
  /** Expressions the check reads. */
  calls: string[];
  /** The call that "Watch it run" shows line by line. */
  watch: string;
  /** Functions whose arguments are recorded during `watch`. */
  spy?: string[];
  /** Reads what the learner's code returned. Runs only when it finished without an error. */
  check: (result: RunResult, code: string) => Verdict;
  /** A step where some error is the goal, such as training that blows up. */
  checkError?: (type: string) => Verdict | null;
  /** The knobs of the picture when the step opens. */
  knobs: { w: number; b: number };
  /** Shows the loss map beside the points. */
  map: boolean;
}

export interface BuildExercise {
  id: string;
  /** Names that get a color in the editor: the color of the same thing in the picture. */
  inks: Partial<Record<string, DataKind>>;
  steps: BuildStep[];
}

/** The number a call gave, or null if it gave anything else. */
export function num(result: RunResult, call: string): number | null {
  const got = result.calls[call];
  return got && 'value' in got && typeof got.value === 'number' ? got.value : null;
}

/** The pair of numbers a call gave, or null. */
export function pair(result: RunResult, call: string): [number, number] | null {
  const got = result.calls[call];
  if (!got || !('value' in got) || !Array.isArray(got.value) || got.value.length !== 2) return null;
  const [a, b] = got.value;
  return typeof a === 'number' && typeof b === 'number' ? [a, b] : null;
}

export const near = (a: number, b: number) => Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b));

/**
 * The first known mistake that explains every number the learner got. Comparing on several calls
 * matters: at one input, `w + x + b` and `w * x + b` can agree by luck.
 */
export function whichMistake<T>(
  got: readonly (number | null)[],
  inputs: readonly T[],
  mistakes: readonly { gives: (input: T) => number; say: string }[],
): string | null {
  if (got.some((g) => g === null)) return null;
  return mistakes.find((m) => inputs.every((x, i) => near(got[i]!, m.gives(x))))?.say ?? null;
}
