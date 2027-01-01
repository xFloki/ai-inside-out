/** The ghost's head: weights that the learner's own Python makes from the laps in the garage. */
import type { Bench } from '../exercise';
import type { Garage } from './garage.svelte';
import { HAND, LINES, type GhostStageSpec } from './ghost';
import { PASSES, pairOf, pairWithLast, shuffled, type Weights } from './learner';

export type GhostBench = Bench<GhostStageSpec>;

/** Calls one of the learner's functions, once for each row of arguments. Null: no answer. */
export async function ask<T>(bench: GhostBench, fn: string, rows: unknown[][]) {
  try {
    const got = await bench.python.draw({ ask: { a: [fn, rows] }, limit: LINES });
    return (got.a as T[] | undefined) ?? null;
  } catch {
    return null; // Python was stopped; the next run asks again.
  }
}

/** Three rows of `width` numbers: what the learner's code gives back may be anything. */
export const isWeights = (w: unknown, width: number): w is Weights =>
  Array.isArray(w) &&
  w.length === 3 &&
  w.every((r) => Array.isArray(r) && r.length === width && r.every((v) => typeof v === 'number'));

export class Student {
  weights = $state.raw<Weights | null>(null);
  /** The ghost that is also told the last key, for step 5. */
  rival = $state.raw<Weights | null>(null);
  /** The share of moments in which each of the two presses what you pressed. */
  scores = $state.raw<{ plain: number; last: number } | null>(null);
  training = $state(false);
  /** Grows with every training, so that an old answer does not overwrite a newer one. */
  #job = 0;
  #bench: GhostBench;
  #garage: Garage;

  constructor(bench: GhostBench, garage: Garage) {
    this.#bench = bench;
    this.#garage = garage;
  }

  /** Forget the training that is running. */
  cancel() {
    this.#job += 1;
    this.training = false;
  }
  /** Another step: the ghosts of step 5 go. The first one stays, except for the first step. */
  newStep() {
    this.cancel();
    if (this.#bench.step.stage.show === 'hand') this.weights = null;
    this.rival = this.scores = null;
  }

  /** Trains with the learner's functions. False when something newer took its place. */
  async train(): Promise<boolean> {
    const job = ++this.#job;
    const { show } = this.#bench.step.stage;
    if (show === 'hand') {
      this.weights = HAND;
      return true;
    }
    this.training = true;
    const lap = shuffled(this.#garage.lap.map(pairOf));
    const fixes = shuffled(this.#garage.fixes.map(pairOf));
    let got: unknown[] | null = null;
    if (show !== 'lap') got = await ask(this.#bench, 'coach', [[lap, fixes, PASSES]]);
    got ??= await ask(this.#bench, 'train', [[lap, PASSES]]);
    if (job !== this.#job) return false;
    this.weights = isWeights(got?.[0], 10) ? got[0] : null;
    if (show === 'score' && !(await this.#trainRival(job))) return false;
    this.training = false;
    return true;
  }

  async #trainRival(job: number): Promise<boolean> {
    const all = [...this.#garage.lap, ...this.#garage.fixes];
    const got = await ask(this.#bench, 'train', [[shuffled(all.map(pairWithLast)), PASSES]]);
    if (job !== this.#job) return false;
    this.rival = isWeights(got?.[0], 13) ? got[0] : null;
    if (!this.weights || !this.rival) return true;
    const scores = await ask<number>(this.#bench, 'accuracy', [
      [all.map(pairOf), this.weights],
      [all.map(pairWithLast), this.rival],
    ]);
    if (job !== this.#job) return false;
    const [plain, last] = scores ?? [];
    this.scores = typeof plain === 'number' && typeof last === 'number' ? { plain, last } : null;
    return true;
  }
}
