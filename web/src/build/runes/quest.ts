/**
 * The game: who comes down the corridor, how far away they are and what a spell does to them.
 * It knows nothing about networks, Python or drawing on a screen. Call `tick` with the seconds
 * that passed and `cast` with a rune.
 */
import { random } from '../ghost/learner.ts';
import { ALL, type Rune } from './rune.ts';

/** Each rune stops one of them: fire the snowman, water the candle, and so on. */
export const FOES = ['snowman', 'candle', 'armor', 'door'] as const;

const RIGHT = [
  'The snowman melts. The hat stays.',
  'The candle goes out. It smells like a birthday.',
  'The armor falls apart. Nobody was in it.',
  'The door opens. It only wanted to be asked.',
];
/** What the wrong spell does: WRONG[foe][spell]. */
const WRONG: Partial<Record<Rune, string>>[] = [
  {
    1: 'Water on a snowman. Now there is more of him.',
    2: 'His carrot spins once. He is fine.',
    3: 'He opens his arms. He would like a hug.',
  },
  {
    0: 'Fire, for a candle. It says thank you.',
    2: 'It lights up. It already was.',
    3: 'It opens up about its feelings. It is still in the way.',
  },
  {
    0: 'He is warm now. He had been cold for 600 years.',
    1: 'He rusts a little, and squeaks.',
    3: 'The visor opens. Nobody is in there. He keeps walking.',
  },
  {
    0: 'It is an oak door, and it is insured.',
    1: 'The wood swells. It is more shut than before.',
    2: 'Somebody inside shouts that the bell works.',
  },
];
const BUMP = [
  'The snowman hugs you. It is cold in there. Again.',
  'The candle leans on you and drips. Again.',
  'The armor bumps into you and apologizes. Again.',
  'You have walked into a door. Again.',
];

export type Phase = 'come' | 'fly' | 'gone' | 'react' | 'over';
/** Seconds each phase takes. */
export const LASTS = { fly: 0.45, gone: 1.5, react: 1.6 };
export const ROUND = 8;

export class Quest {
  foe: Rune;
  /** 1: at the far end of the corridor. 0: in front of you. */
  far: number;
  phase: Phase = 'come';
  /** Seconds since this phase began. */
  age = 0;
  /** Seconds since this foe showed up. */
  here = 0;
  spell: Rune | null = null;
  /** Foes stopped, spells cast, spells that were the right one, and how often one reached you. */
  stopped = 0;
  casts = 0;
  hits = 0;
  bumps = 0;
  seconds = 0;
  #order: Rune[];

  /**
   * `pace`: seconds a foe needs to reach you, or null if they stand still and never stop coming.
   * `first`: the foe to start with.
   */
  constructor(
    readonly pace: number | null,
    seed = 1,
    first?: Rune,
  ) {
    const next = random(seed);
    this.#order = [];
    while (this.#order.length < ROUND) {
      const four = [...ALL];
      for (let i = 3; i > 0; i--) {
        const j = Math.floor(next() * (i + 1));
        [four[i], four[j]] = [four[j], four[i]];
      }
      if (four[0] === this.#order.at(-1)) four.reverse();
      this.#order.push(...four);
    }
    if (first !== undefined) {
      const at = this.#order.indexOf(first);
      this.#order = [...this.#order.slice(at), ...this.#order.slice(0, at)];
    }
    this.foe = this.#order[0];
    this.far = this.#start;
  }
  get #start() {
    return this.pace === null ? 0.3 : 1;
  }
  /** Whether a spell can be cast now. */
  get open() {
    return this.phase === 'come';
  }
  cast(spell: Rune): boolean {
    if (!this.open) return false;
    this.casts += 1;
    if (spell === this.foe) this.hits += 1;
    this.spell = spell;
    this.#enter('fly');
    return true;
  }
  /** Puts another foe in the corridor at once. */
  call(foe: Rune) {
    this.foe = foe;
    this.far = this.#start;
    this.here = 0;
    this.#enter('come');
  }
  #enter(phase: Phase) {
    this.phase = phase;
    this.age = 0;
  }
  /** Moves the game on. Gives a sentence when something happened. `slow` while you draw. */
  tick(dt: number, slow = false): string | null {
    this.age += dt;
    this.here += dt;
    if (this.phase === 'over') return null;
    if (this.pace !== null) this.seconds += dt;
    if (this.phase === 'come' && this.pace !== null) {
      this.far -= (dt * (slow ? 0.3 : 1)) / this.pace;
      if (this.far <= 0) {
        this.far = 0.55;
        this.bumps += 1;
        return BUMP[this.foe];
      }
    }
    if (this.phase === 'fly' && this.age >= LASTS.fly) {
      const right = this.spell === this.foe;
      this.#enter(right ? 'gone' : 'react');
      return right ? RIGHT[this.foe] : WRONG[this.foe][this.spell!]!;
    }
    if (this.phase === 'react' && this.age >= LASTS.react) this.#enter('come');
    if (this.phase === 'gone' && this.age >= LASTS.gone) {
      this.stopped += 1;
      if (this.pace !== null && this.stopped === ROUND) this.#enter('over');
      else this.call(this.#order[this.stopped % this.#order.length]);
    }
    return null;
  }
}
