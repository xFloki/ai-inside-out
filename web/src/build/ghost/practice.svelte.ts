/** Step 2: three moments of a real lap, and what the learner's `learn` makes of each. */
import { drive, driver, someone } from './drivers';
import { BLANK } from './ghost';
import type { Weights } from './learner';
import { ask, isWeights, type GhostBench } from './student.svelte';
import type { Car, Key } from './track';

export interface Still {
  car: Car;
  view: number[];
  key: Key;
}

/** One moment for each key: the middle of the longest time it was held. */
function threeMoments(): Still[] {
  const hands = driver(someone(44), 44, []);
  const cars: Car[] = [];
  const { moments } = drive([], (run) => (cars.push(run.car), hands(run.car, run.near)));
  return ([0, 1, 2] as Key[]).map((key) => {
    let best = [0, 0];
    for (let i = 0, from = 0; i <= moments.length; i++)
      if (moments[i]?.key !== key) {
        if (i - from > best[1] - best[0]) best = [from, i];
        from = i + 1;
      }
    const at = (best[0] + best[1]) >> 1;
    return { car: cars[at], view: moments[at].view, key };
  });
}

export class Practice {
  readonly film = threeMoments();
  chosen = $state(0);
  /** How sure the code is of each key, once it has answered. */
  sure = $state.raw<number[] | null>(null);
  /** How many times it has learned from this moment. */
  lessons = $state(0);
  #rows: Weights = BLANK;
  #bench: GhostBench;

  constructor(bench: GhostBench) {
    this.#bench = bench;
  }
  get moment() {
    return this.film[this.chosen];
  }

  /** Another moment, or the same one again, with nothing learned. */
  choose(k: number) {
    this.chosen = k;
    this.#rows = BLANK;
    this.lessons = 0;
    void this.read();
  }
  async read() {
    const { view } = this.moment;
    const got = await ask<number>(
      this.#bench,
      'score',
      this.#rows.map((r) => [r, view]),
    );
    const c = got && (await ask<number[]>(this.#bench, 'chances', [[got]]));
    this.sure = c?.[0]?.every((v) => typeof v === 'number') ? c[0] : null;
  }
  async learn() {
    const { view, key } = this.moment;
    const got = await ask<Weights>(this.#bench, 'learn', [[view, key, this.#rows]]);
    if (!got || !isWeights(got[0], 10)) return;
    this.#rows = got[0];
    this.lessons += 1;
    await this.read();
  }
}
