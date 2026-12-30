/**
 * Python in the browser, for the exercises in web/src/build/.
 *
 *   const python = new PythonRunner((state) => …);
 *   const result = await python.run({ pieces: [['1', code]], calls: ['predict(1, 1, 0)'] });
 *
 * The code runs in a worker (./worker.js), so the page never freezes. A program that is still
 * running after LIMIT_MS is stopped with its worker, and a new worker starts at once.
 */
import { asset } from '@core/paths';
import type { Grade } from '@kit/exercises/write-code';

/** A value that came back from Python. Infinity and NaN arrive as the text "inf" and "nan". */
export type Value = number | string | boolean | null | Value[] | { type: string };

/** One line of the learner's code, as it ran. Written by Recorder in harness.py. */
export interface Frame {
  line: number;
  /** Name of the Python syntax node: "Assign", "AugAssign", "For", "Return", "If", "While", "Expr". */
  kind: string;
  /** The names the line gives a value to. */
  names: string[];
  /** `seen[word]`, when the line fills one place in a list or a dict. */
  place?: string;
  /** The expression of the line with every name replaced by its value: "(-2) ** 2". */
  filled: string;
  /** What came out, rounded for reading. Missing if the line failed. */
  result?: string;
  op?: string;
  before?: string;
  /** A `for` line that found nothing left. */
  done?: boolean;
  where?: string;
  locals?: Record<string, number | string>;
  shown?: Record<string, string>;
}

export interface PyError {
  type: string;
  message: string;
  /** The step whose code failed, or null when the failure is outside the learner's code. */
  step: string | null;
  line: number | null;
  text?: string;
  where?: string;
  name?: string;
  near?: string | null;
  names?: Record<string, string>;
}

export interface RunRequest {
  /** [step, code] pairs that run in order in one namespace. The last one is recorded. */
  pieces: [step: string, code: string][];
  data?: Record<string, unknown>;
  /** Python the learner's code may call. It is neither shown line by line nor counted. */
  given?: string;
  /** Lines a program may run before it is stopped. Default: 200,000. */
  limit?: number;
  calls?: string[];
  watch?: string;
  spy?: string[];
}

export interface RunResult {
  ok: boolean;
  error: PyError | null;
  calls: Record<string, { value: Value } | { error: string }>;
  frames: Frame[];
  cut: boolean;
  /** [function, ...arguments] of every call to a function in `spy`. */
  spied: [string, ...Value[]][];
  printed: string;
  defined?: string[];
  watched?: Value;
}

export interface DrawRequest {
  ask: Record<string, [fn: string, rows: unknown[][]]>;
  limit?: number;
  /** Runs without counting lines, for training loops. See `draw` in harness.py. */
  fast?: boolean;
}
export type DrawResult = Record<string, Value[]>;

export interface GradeRequest {
  code: string;
  given?: string;
  data?: Record<string, unknown>;
  calls: string[];
  solution: string;
  mistakes: string[];
  after?: string;
}

export type RunnerState =
  | { kind: 'loading'; share: number }
  | { kind: 'ready'; version: string }
  | { kind: 'failed'; message: string };

const LIMIT_MS = 8000;

export class PythonRunner {
  #worker?: Worker;
  #ready!: Promise<void>;
  #waiting = new Map<number, { done: (r: never) => void; fail: (e: Error) => void }>();
  #id = 0;
  #listen: (state: RunnerState) => void;

  constructor(listen: (state: RunnerState) => void) {
    this.#listen = listen;
    this.#start();
  }

  #start() {
    this.#listen({ kind: 'loading', share: 0 });
    let share = 0;
    this.#ready = new Promise((resolve, reject) => {
      const broken = (message: string) => {
        this.#listen({ kind: 'failed', message });
        reject(new Error(message));
      };
      try {
        const worker = new Worker(asset('/py/worker.js'), { type: 'module' });
        this.#worker = worker;
        worker.onerror = (event) => broken(event.message || 'the worker did not start');
        worker.onmessage = ({ data }) => {
          if (data.kind === 'progress') {
            share = Math.min(1, Math.max(share, data.done / data.total));
            this.#listen({ kind: 'loading', share });
          } else if (data.kind === 'ready') {
            this.#listen({ kind: 'ready', version: data.version });
            resolve();
          } else if (data.kind === 'failed') broken(data.message);
          else {
            this.#waiting.get(data.id)?.done(data.result as never);
            this.#waiting.delete(data.id);
          }
        };
      } catch (error) {
        broken(String(error));
      }
    });
    this.#ready.catch(() => {});
  }

  async #ask<T>(kind: 'run' | 'draw' | 'grade', request: unknown): Promise<T> {
    await this.#ready;
    const id = ++this.#id;
    return new Promise<T>((done, fail) => {
      const timer = setTimeout(() => this.#restart(), LIMIT_MS);
      this.#waiting.set(id, {
        done: (r) => (clearTimeout(timer), done(r)),
        fail: (e) => (clearTimeout(timer), fail(e)),
      });
      this.#worker!.postMessage({ id, kind, request });
    });
  }

  #restart() {
    this.#worker?.terminate();
    const waiting = [...this.#waiting.values()];
    this.#waiting.clear();
    this.#start();
    for (const { fail } of waiting) fail(new Error('stopped'));
  }

  /** Tries again after a failed download. */
  retry() {
    this.#restart();
  }
  /** Rejects with "stopped" if the program had to be stopped. */
  run(request: RunRequest): Promise<RunResult> {
    return this.#ask('run', request);
  }
  /** Calls functions of the last program that ran, for the picture. */
  draw(request: DrawRequest): Promise<DrawResult> {
    return this.#ask('draw', request);
  }
  /** Compares a small program with its solution, for the `WriteCode` exercise in the lessons. */
  grade(request: GradeRequest): Promise<Grade> {
    return this.#ask('grade', request);
  }
  close() {
    this.#worker?.terminate();
  }
}
