/**
 * The exercise's math in TypeScript. It checks the learner's Python, makes the network you play
 * with in step 1 and the measurements in measure.ts. From step 2 on, the learner's functions
 * train and read.
 */
import { random, shuffled } from '../ghost/learner.ts';
import { SIDE, moved, pixels, type Drawing, type Example, type Rune } from './rune.ts';

/** Two layers of weights. Each row belongs to one neuron and ends with its bias. */
export type Net = [hidden: number[][], out: number[][]];

export const HIDDEN = 16;
export const RATE = 0.05;
export const PASSES = 60;
/** Passes when every pass sees new versions of the drawings. */
export const MORE = 200;
/** The sizes and places `dice` picks for a varied drawing. */
export const DICE = { small: 0.45, large: 1.05, shift: 0.45 };

const dot = (a: readonly number[], b: readonly number[]) => {
  let sum = 0;
  for (let i = 0; i < a.length; i++) sum += a[i] * b[i];
  return sum;
};
export function chances(scores: readonly number[]): number[] {
  const top = Math.max(...scores);
  const grown = scores.map((s) => Math.exp(s - top));
  const total = grown.reduce((a, b) => a + b, 0);
  return grown.map((g) => g / total);
}
export const neuron = dot;
/** What the hidden neurons say, with the 1 at the end, and the four chances. */
export function look(net: Net, picture: readonly number[]): [seen: number[], sure: number[]] {
  const seen = [...net[0].map((w) => Math.max(0, dot(w, picture))), 1];
  return [seen, chances(net[1].map((w) => dot(w, seen)))];
}
export const surprise = (sure: readonly number[], rune: Rune) => -Math.log(sure[rune]);
export const blame = (j: number, miss: readonly number[], out: readonly number[][]) =>
  miss.reduce((sum, m, k) => sum + m * out[k][j], 0);

const nudge = (row: readonly number[], inputs: readonly number[], amount: number) => {
  const out = row.slice();
  for (let i = 0; i < out.length; i++) out[i] += amount * inputs[i];
  return out;
};
/** One step of learning. Gives a new network and leaves the old one alone. */
export function learn(net: Net, picture: readonly number[], rune: Rune): Net {
  const [hidden, out] = net;
  const [seen, sure] = look(net, picture);
  const miss = sure.map((s, k) => (k === rune ? 1 : 0) - s);
  return [
    hidden.map((w, j) => (seen[j] > 0 ? nudge(w, picture, RATE * blame(j, miss, out)) : w)),
    out.map((w, k) => nudge(w, seen, RATE * miss[k])),
  ];
}
export function train(net: Net, drawings: readonly Example[], passes: number): Net {
  const seen = drawings.map(([drawing, rune]) => [pixels(drawing), rune] as const);
  for (let p = 0; p < passes; p++)
    for (const [picture, rune] of seen) net = learn(net, picture, rune);
  return net;
}

/** A network that knows nothing: small random weights. */
export function fresh(seed = 3, hidden = HIDDEN): Net {
  const next = random(seed);
  // Four decimals: the network travels to Python as text.
  const small = (by: number) => Math.round((next() * 2 - 1) * by * 1e4) / 1e4;
  const inputs = SIDE * SIDE;
  return [
    Array.from({ length: hidden }, () => [...Array.from({ length: inputs }, () => small(0.2)), 0]),
    Array.from({ length: 4 }, () => [...Array.from({ length: hidden }, () => small(0.3)), 0]),
  ];
}
export function dice(next: () => number): [size: number, right: number, down: number] {
  const between = (a: number, b: number) => a + next() * (b - a);
  return [
    between(DICE.small, DICE.large),
    between(-DICE.shift, DICE.shift),
    between(-DICE.shift, DICE.shift),
  ];
}
export function trainVaried(
  net: Net,
  drawings: readonly Example[],
  passes: number,
  next: () => number,
): Net {
  for (let p = 0; p < passes; p++)
    net = train(
      net,
      drawings.map(([d, rune]): Example => [moved(d, ...dice(next)), rune]),
      1,
    );
  return net;
}

export const best = (list: readonly number[]) => list.indexOf(Math.max(...list)) as Rune;
export const readBy = (net: Net, drawing: Drawing) => best(look(net, pixels(drawing))[1]);
export const share = (net: Net, examples: readonly Example[]) =>
  examples.filter(([d, rune]) => readBy(net, d) === rune).length / examples.length;
export { random, shuffled };
