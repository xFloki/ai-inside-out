/**
 * The comparison and the gate of compare.py, in TypeScript, so the piece can switch rules on
 * and off. lesson.test.ts checks both against the results that Python exported.
 */

export const LESSON = 'm15_ai_engineering/l03_changing_without_breaking';

export type Outcome = 'still right' | 'fixed' | 'broken' | 'still wrong';
export const OUTCOMES: Outcome[] = ['still right', 'fixed', 'broken', 'still wrong'];

export interface Case {
  text: string;
  queue: string;
  order: string | null;
  kind: string;
  must_pass: boolean;
}

export interface Run {
  model: string;
  version: string;
  answers: string[];
  /** The name of what went wrong, or null when the answer is right. */
  failures: (string | null)[];
  right: Record<string, number>;
}

export interface Versions {
  kinds: string[];
  failure_names: Record<string, string>;
  allowed_drop: number;
  cases: Case[];
  prompts: Record<string, string>;
  runs: Record<string, Run>;
  pairs: Record<string, { changes: Partial<Record<Outcome, number>>; reasons: string[] }>;
  fresh: Record<string, { right: Record<string, number>; failures: Record<string, number> }>;
  again: number[];
}

export interface Rules {
  total: boolean;
  kinds: boolean;
  mustPass: boolean;
}

export function outcome(before: string | null, after: string | null): Outcome {
  if (before === null) return after === null ? 'still right' : 'broken';
  return after === null ? 'fixed' : 'still wrong';
}

export const right = (run: Run): number => run.failures.filter((f) => f === null).length;

export const countOf = (run: Run, failure: string): number =>
  run.failures.filter((f) => f === failure).length;

/** The reasons not to release, by the rules that are switched on. Empty: it may go out. */
export function gate(data: Versions, before: Run, after: Run, rules: Rules): string[] {
  const reasons: string[] = [];
  if (rules.total && right(after) < right(before)) {
    reasons.push(`total fell from ${right(before)} to ${right(after)}`);
  }
  if (rules.kinds) {
    for (const kind of data.kinds) {
      const was = before.right[kind] ?? 0;
      const now = after.right[kind] ?? 0;
      if (was - now > data.allowed_drop) reasons.push(`'${kind}' fell from ${was} to ${now}`);
    }
  }
  if (rules.mustPass) {
    data.cases.forEach((c, i) => {
      const failure = after.failures[i];
      if (c.must_pass && failure) reasons.push(`must pass: '${c.text}' (${failure})`);
    });
  }
  return reasons;
}
