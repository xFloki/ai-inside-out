/**
 * What an exercise of web/src/build/ is made of. The first one is ./line-fit.ts.
 *
 * All text may hold `backticks`, which the page sets as code.
 */
import type { DataKind } from '@kit/kinds';
import type { Frame, PythonRunner, RunResult } from './python/python';

export interface Verdict {
  right: boolean;
  /** What the teacher says: what the code did, and what that means. Never only "wrong". */
  say: string;
}

export interface BuildStep<S = unknown> {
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
  /** Names the code finds ready, such as `xs` and `ys`. Anything JSON can carry. */
  data: Record<string, unknown>;
  /** Expressions the check reads. */
  calls: string[];
  /** The call that "Watch it run" shows line by line. */
  watch: string;
  /** What that call is about, in one sentence, shown while the learner watches it. */
  watchNote?: string;
  /** On a phone the picture comes before the code: this step starts by playing with it. */
  pictureFirst?: boolean;
  /** Functions whose arguments are recorded during `watch`. */
  spy?: string[];
  /** Reads what the learner's code returned. Runs only when it finished without an error. */
  check: (result: RunResult, code: string) => Verdict;
  /** A step where some error is the goal, such as training that blows up. */
  checkError?: (type: string) => Verdict | null;
  /** What this step tells its picture. The workbench does not look inside. */
  stage: S;
}

export interface BuildExercise<S = unknown> {
  id: string;
  /** Names that get a color in the editor: the color of the same thing in the picture. */
  inks: Partial<Record<string, DataKind>>;
  steps: BuildStep<S>[];
  /** Ready-made Python every step may call. */
  given?: string;
  /** Shown when every step is done. `setup` goes above the program when it is copied. */
  end: { title: string; text: string; setup: string };
}

/** What the picture of an exercise sees. Every field is reactive. */
export interface Bench<S = unknown> {
  readonly step: BuildStep<S>;
  /** The last run of this step, or null once the code has changed. */
  readonly result: RunResult | null;
  /** The line on screen in "Watch it run". */
  readonly frame: Frame | null | undefined;
  /** Grows when Python holds new functions. Ask them again with `python.draw`. 0: not ready yet. */
  readonly version: number;
  readonly python: PythonRunner;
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
