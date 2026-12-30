/** The practice page: five drawings of each rune. It stays in this browser. */
import { ALL, POINTS, practice, type Drawing, type Example, type Rune } from './rune';

const KEY = 'aio:build:rune-spells:page:v1';
export const EACH = 5;
/** Drawings you add from the game, at most. More would make training slow. */
const EXTRA = 20;
/** The made-up hand whose page you can borrow. */
export const LENDER = 12;

const whole = (e: unknown): e is Example =>
  Array.isArray(e) &&
  (ALL as unknown[]).includes(e[1]) &&
  Array.isArray(e[0]) &&
  e[0].length === POINTS &&
  e[0].every((p: unknown) => Array.isArray(p) && p.length === 2 && p.every(Number.isFinite));

export class Notebook {
  /** The learner's own drawings, complete or not. */
  drawn = $state.raw<Example[]>([]);
  /** Drawings from the game that the network misread. */
  extra = $state.raw<Example[]>([]);
  readonly borrowed = practice(LENDER, EACH);

  constructor() {
    try {
      const saved = JSON.parse(localStorage.getItem(KEY) ?? 'null');
      const read = (list: unknown) => (Array.isArray(list) ? list.filter(whole) : []);
      this.drawn = read(saved?.drawn);
      this.extra = read(saved?.extra);
    } catch {
      // No storage, or a broken value: start with an empty page.
    }
  }
  #save() {
    try {
      localStorage.setItem(KEY, JSON.stringify({ drawn: this.drawn, extra: this.extra }));
    } catch {
      // Private windows may refuse. The page then lasts until the tab closes.
    }
  }
  of(rune: Rune): Drawing[] {
    return this.drawn.filter(([, r]) => r === rune).map(([d]) => d);
  }
  /** The rune the page still needs, or null when it is full. They take turns. */
  get wanted(): Rune | null {
    const counts = ALL.map((r) => this.of(r).length);
    const least = Math.min(...counts);
    return least >= EACH ? null : (counts.indexOf(least) as Rune);
  }
  get own(): boolean {
    return this.wanted === null;
  }
  /** What the network learns from: your page if it is full, and what you added in the game. */
  get page(): Example[] {
    return [...(this.own ? this.drawn : this.borrowed), ...this.extra];
  }
  /** Keeps a drawing, with two or three digits a number, because it is saved as text. */
  add(drawing: Drawing, rune: Rune) {
    this.drawn = [...this.drawn, [rounded(drawing), rune]];
    this.#save();
  }
  undo() {
    this.drawn = this.drawn.slice(0, -1);
    this.#save();
  }
  addExtra(drawing: Drawing, rune: Rune) {
    this.extra = [...this.extra, [rounded(drawing), rune] as Example].slice(-EXTRA);
    this.#save();
  }
  clear() {
    this.drawn = [];
    this.extra = [];
    this.#save();
  }
}
const rounded = (d: Drawing): Drawing =>
  d.map(([x, y]) => [Math.round(x * 1000) / 1000, Math.round(y * 1000) / 1000]);
