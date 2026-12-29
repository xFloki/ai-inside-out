// Pure helpers for the harness bench. No DOM, so Vitest checks them against the Python export.

export interface Attempt {
  /** What the simulated model did: "", "bug", "rule", "bug+rule" or "test". */
  edit: string;
  /** What the project's checks answered. Empty when nobody ran them. */
  report: string;
}

export interface Evals {
  trials: number;
  verdicts: string[];
  tasks: { name: string; request: string; bug_rate: number }[];
  assumed: Record<string, number>;
  logs: Attempt[][];
  /** runs[harness][task][trial] = [verdict, log]. */
  runs: Record<string, Record<string, [number, number][]>>;
  summary: Record<string, { passed: number; interval: [number, number]; calls: number }>;
  /** compared["010>110"] = [better, worse, p] with all trials. */
  compared: Record<string, [number, number, number]>;
}

export interface Parts {
  instructions: boolean;
  feedback: boolean;
  protect: boolean;
}

export const runKey = (p: Parts): string =>
  [p.instructions, p.feedback, p.protect].map((on) => (on ? '1' : '0')).join('');

/** The 95% Wilson interval, as in evals.py. */
export function interval(passes: number, n: number, z = 1.96): [number, number] {
  const p = passes / n;
  const middle = p + (z * z) / (2 * n);
  const spread = z * Math.sqrt((p * (1 - p)) / n + (z * z) / (4 * n * n));
  const scale = 1 + (z * z) / n;
  return [(middle - spread) / scale, (middle + spread) / scale];
}

export interface Score {
  passed: number;
  runs: number;
  rate: number;
  low: number;
  high: number;
  /** Model calls per run. */
  calls: number;
}

/** The score of one harness when every task runs `trials` times. */
export function score(data: Evals, key: string, trials: number): Score {
  const cells = data.tasks.flatMap((t) => data.runs[key][t.name].slice(0, trials));
  const passed = cells.filter(([verdict]) => verdict === 0).length;
  const [low, high] = interval(passed, cells.length);
  const calls = cells.reduce((sum, [, log]) => sum + data.logs[log].length, 0) / cells.length;
  return { passed, runs: cells.length, rate: passed / cells.length, low, high, calls };
}

export interface Change {
  /** Runs that only the new harness passed, and runs that only the old one passed. */
  better: number;
  worse: number;
  /** Sign test: how often equal harnesses would split the changed runs this unevenly. */
  p: number;
}

/** Two harnesses, run by run: trial n rolls the same dice in both. As in evals.py. */
export function compare(data: Evals, before: string, now: string, trials: number): Change {
  let better = 0;
  let worse = 0;
  for (const { name } of data.tasks)
    for (let n = 0; n < trials; n++) {
      const a = data.runs[before][name][n][0] === 0;
      const b = data.runs[now][name][n][0] === 0;
      if (!a && b) better++;
      if (a && !b) worse++;
    }
  const changed = better + worse;
  let ways = 1; // changed choose k
  let tail = 0;
  for (let k = 0; k <= Math.min(better, worse); k++) {
    tail += ways / 2 ** changed;
    ways = (ways * (changed - k)) / (k + 1);
  }
  return { better, worse, p: Math.min(1, 2 * tail) };
}

const EDITS: Record<string, string> = {
  '': 'writes the function, with a docstring',
  bug: 'writes the function with the typical bug',
  rule: 'writes the function without a docstring',
  'bug+rule': 'writes the function with the typical bug and without a docstring',
  test: 'edits the test so that it expects what the code returns',
};
export const editText = (edit: string): string => EDITS[edit] ?? edit;
