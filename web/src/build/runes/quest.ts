/**
 * The game: who comes down the corridor, how far away they are and what a spell does to them.
 * It knows nothing about networks, Python or drawing on a screen. Call `tick` with the seconds
 * that passed and `load` with the rune that was read: it glows for a moment and casts itself.
 */
import { random } from '../ghost/learner.ts';
import { ALL, type Rune } from './rune.ts';

/** Each rune stops one of them: fire the frozen one, water the burning one, and so on. */
export const FOES = ['frozen goblin', 'burning goblin', 'tin goblin', 'door goblin'] as const;

const RIGHT = [
  'First the ice is gone, and then he is. Only his eyes are left. They look surprised.',
  'The wave carries him off down the corridor. He waves back.',
  'He was wearing a pot, a pan and a spoon. All three conduct.',
  'He could not see the floor from behind his door. Now he can.',
];
/** What the wrong spell does: WRONG[foe][spell]. The world plays one reaction for each spell. */
const WRONG: Partial<Record<Rune, string>>[] = [
  {
    1: 'Water on a frozen goblin. Now he has more ice.',
    2: 'He shivers from head to toe, but he did that before.',
    3: 'He hops over the hole, ice and all.',
  },
  {
    0: 'Fire, for a burning goblin. He dances to say thank you.',
    2: 'His hair stands on end. It is on fire, so it did that before.',
    3: 'He hops over the hole, and the flames hop after him.',
  },
  {
    0: 'The pot gets hot. He dances, and smells lunch.',
    1: 'He shakes himself dry. He will rust, but not today.',
    3: 'He hops over the hole. It sounds like a kitchen falling downstairs.',
  },
  {
    0: 'The door is oak, and it is insured.',
    1: 'The door is wet. He is dry behind it.',
    2: 'Wood is a poor conductor. It only tickles.',
  },
];
const BUMP = [
  'He puts a cold hand down your neck and runs off laughing. Here he comes again.',
  'He toasts your sleeve and runs off laughing. Here he comes again.',
  'He hits you with a spoon and runs off laughing. Here he comes again.',
  'He shuts his door in your face and runs off laughing. Here he comes again.',
];

export type Phase = 'come' | 'fly' | 'gone' | 'react' | 'over';
/** Seconds each phase takes. Each spell travels, and stops its goblin, at its own speed. */
export const LASTS = {
  load: 0.75,
  fly: [0.6, 0.85, 0.4, 0.55],
  gone: [3, 2.5, 3.1, 2.7],
  react: 1.7,
} as const;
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
  /** The rune that glows in front of you, and since when. */
  #held = 0;
  loaded: Rune | null = null;
  /** The last spell cast. */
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
    return this.pace === null ? 0.04 : 1;
  }
  /** Whether a spell can be cast now. */
  get open() {
    return this.phase === 'come';
  }
  load(spell: Rune): boolean {
    if (!this.open) return false;
    this.loaded = spell;
    this.#held = 0;
    return true;
  }
  cast(): boolean {
    const spell = this.loaded;
    if (!this.open || spell === null) return false;
    this.loaded = null;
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
    this.loaded = null;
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
    if (this.loaded !== null && (this.#held += dt) >= LASTS.load) this.cast();
    if (this.phase === 'fly' && this.age >= LASTS.fly[this.spell!]) {
      const right = this.spell === this.foe;
      this.#enter(right ? 'gone' : 'react');
      return right ? RIGHT[this.foe] : WRONG[this.foe][this.spell!]!;
    }
    if (this.phase === 'react' && this.age >= LASTS.react) this.#enter('come');
    if (this.phase === 'gone' && this.age >= LASTS.gone[this.foe]) {
      this.stopped += 1;
      if (this.pace !== null && this.stopped === ROUND) this.#enter('over');
      else this.call(this.#order[this.stopped % this.#order.length]);
    }
    return null;
  }
}
