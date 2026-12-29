/** The laps the learner drove. They stay in this browser, and the exercise trains on them. */
import { FLOCKS, type Moment } from './game.ts';
import { coached, lapOf } from './drivers.ts';
import { pairOf, press, shuffled, train } from './learner.ts';

const KEY = 'aio:build:ghost-driver:laps:v1';
/** The simulated driver whose laps you can borrow. */
const LENDER = 44;

const whole = (m: unknown): m is Moment => {
  const { view, last, key } = (m ?? {}) as Moment;
  return (
    Array.isArray(view) &&
    view.length === 10 &&
    view.every(Number.isFinite) &&
    [last, key].every((k) => k === 0 || k === 1 || k === 2)
  );
};

export class Garage {
  /** Moments of the learner's own lap, or null while they use the borrowed one. */
  ownLap = $state.raw<Moment[] | null>(null);
  /** Moments in which the learner took the wheel from the ghost, over all coached laps. */
  ownFixes = $state.raw<Moment[] | null>(null);
  #borrowed: { lap: Moment[]; fixes: Moment[] } | null = null;

  constructor() {
    try {
      const saved = JSON.parse(localStorage.getItem(KEY) ?? 'null');
      const read = (list: unknown) =>
        Array.isArray(list) && list.length > 0 && list.every(whole) ? (list as Moment[]) : null;
      this.ownLap = read(saved?.lap);
      this.ownFixes = this.ownLap && read(saved?.fixes);
    } catch {
      // No storage, or a broken value: start with the borrowed lap.
    }
  }
  #save() {
    try {
      localStorage.setItem(KEY, JSON.stringify({ lap: this.ownLap, fixes: this.ownFixes }));
    } catch {
      // Private windows may refuse. The laps then last until the page closes.
    }
  }
  get #lent() {
    if (!this.#borrowed) {
      const lap = lapOf(LENDER, LENDER).moments;
      const ghost = train(shuffled(lap.map(pairOf)));
      const { moments } = coached(LENDER, LENDER + 7, FLOCKS.first, (view) => press(view, ghost));
      this.#borrowed = { lap, fixes: moments };
    }
    return this.#borrowed;
  }
  get lap(): Moment[] {
    return this.ownLap ?? this.#lent.lap;
  }
  /** Corrections go with the ghost they corrected, so own ones never mix with a borrowed lap. */
  get fixes(): Moment[] {
    return this.ownFixes ?? this.#lent.fixes;
  }
  keepLap(moments: Moment[]) {
    this.ownLap = moments;
    this.ownFixes = null;
    this.#save();
  }
  addFixes(moments: Moment[]) {
    // The newest ones count: more than this would make training slow.
    this.ownFixes = [...(this.ownFixes ?? []), ...moments].slice(-400);
    this.#save();
  }
  dropFixes() {
    this.ownFixes = null;
    this.#save();
  }
}
