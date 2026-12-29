/**
 * What a `WriteCode` exercise is made of. A lesson keeps its own in
 * `src/lessons/<lessonId>/write.ts`, which runs at build time only, so it may read the lesson's
 * exported data with `node:fs`. src/build/write-code.test.ts runs every one of them in Python.
 *
 * All text may hold `backticks`, which the page sets as code.
 */
import type { PyError } from '../../build/python/python';

export interface WriteSpec {
  /** Unique on the page. Lowercase, digits, dashes. */
  id: string;
  /** What to write, in one sentence. */
  question: string;
  /** One or two sentences more, if the task needs them. */
  task?: string;
  /** Python that runs first and that the learner sees above the editor. Keep it short. */
  given?: string;
  /** What the editor starts with. It runs without an error, and it is not right yet. */
  starter: string;
  solution: string;
  /** From a push in the right direction to nearly the answer. The answer comes after the last. */
  hints: string[];
  /** Names the calls may use. The learner sees them only through `calls`. */
  data?: Record<string, unknown>;
  /**
   * Expressions that are tried on the learner's code and on `solution`: the results must agree.
   * They are shown as they are, so keep them readable.
   */
  calls: string[];
  /** Mistakes worth a sentence of their own: the wrong program, and what it does. First match wins. */
  mistakes: { code: string; say: string }[];
  /** Said when every call agrees: what the function is good for. */
  right: string;
  /** Python that uses the learner's function on something larger, and prints it. */
  after?: { code: string; say: string };
  /** What Python in the browser cannot do for this lesson. */
  limit?: string;
}

/** What Python says about one try. Written by `grade` in src/build/python/harness.py. */
export interface Grade {
  ok: boolean;
  error: PyError | null;
  cases: { call: string; got: string; want: string; right: boolean }[];
  /** Which of `mistakes` gives the same results as the learner's code. */
  mistake: number | null;
  /** Every call gave None. */
  nothing: boolean;
  printed: string;
  /** What `after` printed. */
  after: string | null;
}
