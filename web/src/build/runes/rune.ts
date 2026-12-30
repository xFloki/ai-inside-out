/**
 * The four runes, the glass they are drawn on, and simulated hands that draw them.
 *
 * A drawing is a list of points on the glass. The middle is [0, 0], x goes right and y goes down,
 * and the edges are at -1 and 1. No clock, no page and no network here.
 */
import { random } from '../ghost/learner.ts';

export type Point = [x: number, y: number];
export type Drawing = Point[];
export type Rune = 0 | 1 | 2 | 3;
/** A drawing and what it was meant to be, as the learner's Python gets it. */
export type Example = [drawing: Drawing, rune: Rune];

export const RUNES = ['fire', 'water', 'bolt', 'open'] as const;
export const ALL: readonly Rune[] = [0, 1, 2, 3];
/** The network sees the glass as SIDE × SIDE squares, and a 1 at the end. */
export const SIDE = 12;
/** How far ink reaches from the middle of the line, in squares. */
export const NIB = 1.5;
/** Every drawing is kept as this many points, evenly spaced along the line. */
export const POINTS = 40;

const wave: Drawing = Array.from({ length: 33 }, (_, i) => {
  const t = i / 32;
  return [-0.75 + 1.5 * t, -0.42 * Math.sin(t * 4 * Math.PI)];
});
const ring: Drawing = Array.from({ length: 33 }, (_, i) => {
  const a = -Math.PI / 2 + (i / 32) * 2 * Math.PI;
  return [0.7 * Math.cos(a), 0.7 * Math.sin(a)];
});
/** How each rune looks in the book. One line, without lifting the pen. */
export const BOOK: readonly Drawing[] = [
  [
    [0, -0.7],
    [0.75, 0.62],
    [-0.75, 0.62],
    [0, -0.7],
  ],
  wave,
  [
    [0.35, -0.8],
    [-0.4, 0.05],
    [0.4, -0.05],
    [-0.35, 0.8],
  ],
  ring,
];

const span = (a: Point, b: Point) => Math.hypot(a[0] - b[0], a[1] - b[1]);
export const lengthOf = (line: Drawing) =>
  line.reduce((sum, p, i) => (i ? sum + span(line[i - 1], p) : 0), 0);

/** The same line as `count` points, evenly spaced. */
export function even(line: Drawing, count = POINTS): Drawing {
  const step = lengthOf(line) / (count - 1);
  if (!(step > 0)) return Array.from({ length: count }, () => [...line[0]] as Point);
  const out: Drawing = [[...line[0]] as Point];
  let before = 0;
  for (let i = 1; i < line.length && out.length < count; i++) {
    const [a, b] = [line[i - 1], line[i]];
    const long = span(a, b);
    while (out.length < count && before + long >= step * out.length - 1e-9) {
      const t = long ? (step * out.length - before) / long : 0;
      out.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]);
    }
    before += long;
  }
  while (out.length < count) out.push([...line[line.length - 1]] as Point);
  return out;
}

/** The ink in each square, 0 to 1, row by row, and a 1. The same as `pixels` in runes.ts. */
export function pixels(drawing: Drawing): number[] {
  const ink = Array<number>(SIDE * SIDE).fill(0);
  for (const [x, y] of drawing) {
    const [col, row] = [((x + 1) / 2) * SIDE - 0.5, ((y + 1) / 2) * SIDE - 0.5];
    const [r0, c0] = [Math.floor(row + 0.5), Math.floor(col + 0.5)];
    for (let r = Math.max(0, r0 - 1); r <= Math.min(SIDE - 1, r0 + 1); r++)
      for (let c = Math.max(0, c0 - 1); c <= Math.min(SIDE - 1, c0 + 1); c++) {
        const near = 1 - Math.hypot(r - row, c - col) / NIB;
        const at = r * SIDE + c;
        if (near > ink[at]) ink[at] = near;
      }
  }
  return [...ink, 1];
}

/** The same drawing at another size and place. */
export const moved = (d: Drawing, size: number, right: number, down: number): Drawing =>
  d.map(([x, y]) => [x * size + right, y * size + down]);

/** One made-up person: how they bend, lean and stretch each rune. */
export function hand(seed: number) {
  const own = random(seed * 7919 + 13);
  const spread = (next: () => number, by: number) => (next() * 2 - 1) * by;
  const style = BOOK.map((_, rune) => ({
    lean: spread(own, 0.16),
    wide: 1 + spread(own, 0.16),
    tall: 1 + spread(own, 0.16),
    corners: BOOK[rune].map(() => [spread(own, 0.07), spread(own, 0.07)]),
    flip: own() < 0.5,
  }));
  /** `care` 1 is a drawing for the book; 2 is one in a hurry. */
  return function draw(rune: Rune, next: () => number, care = 1): Drawing {
    const s = style[rune];
    const lean = s.lean + spread(next, 0.09 * care);
    const [cos, sin] = [Math.cos(lean), Math.sin(lean)];
    const loose = BOOK[rune].length > 6 ? 0 : 0.05 * care;
    const bend = [0, 1, 2, 3].map(() => spread(next, 0.05 * care));
    const line = BOOK[rune].map(([x, y], i): Point => {
      const [u, v] = [
        x * s.wide + s.corners[i][0] * (loose ? 1 : 0) + spread(next, loose),
        y * s.tall + s.corners[i][1] * (loose ? 1 : 0) + spread(next, loose),
      ];
      return [u * cos - v * sin, u * sin + v * cos];
    });
    const smooth = even(line).map(([x, y], i): Point => {
      const t = (i / (POINTS - 1)) * Math.PI;
      return [
        x + bend[0] * Math.sin(2 * t) + bend[1] * Math.sin(3 * t),
        y + bend[2] * Math.sin(2 * t) + bend[3] * Math.sin(3 * t),
      ];
    });
    return s.flip ? smooth.reverse() : smooth;
  };
}

/** Five drawings of each rune, as somebody fills in the practice page: large and in the middle. */
export function practice(seed: number, each = 5): Example[] {
  const draw = hand(seed);
  const next = random(seed * 31 + 5);
  const out: Example[] = [];
  for (let i = 0; i < each; i++)
    for (const rune of ALL) {
      const at = () => (next() * 2 - 1) * 0.06;
      out.push([moved(draw(rune, next), 0.93 + at(), at(), at()), rune]);
    }
  return out;
}

/** Drawings as they come in a game: in a hurry, in any size, anywhere on the glass. */
export function hurried(seed: number, count: number, smallest = 0.45): Example[] {
  const draw = hand(seed);
  const next = random(seed * 57 + 11);
  return Array.from({ length: count }, (_, i) => {
    const rune = (i % 4) as Rune;
    const size = smallest + next() * (1 - smallest);
    const room = Math.max(0.05, 0.9 - 0.8 * size);
    const at = () => (next() * 2 - 1) * room;
    return [moved(draw(rune, next, 1.6), size, at(), at()), rune];
  });
}
