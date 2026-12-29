/**
 * The exercise's math in TypeScript. It checks the learner's Python, drives the borrowed laps and
 * makes the measurements in measure.ts. The ghosts on the page never use it: the learner's own
 * functions drive those.
 */
import type { Moment } from './game.ts';
import type { Key } from './track.ts';

export type Weights = number[][];
/** A moment as the learner's Python gets it: what was seen, and the key. */
export type Pair = [view: number[], key: Key];

export const RATE = 0.15;
export const PASSES = 20;

const dot = (a: readonly number[], b: readonly number[]) => a.reduce((s, v, i) => s + v * b[i], 0);
export function chances(scores: readonly number[]): number[] {
  const top = Math.max(...scores);
  const grown = scores.map((s) => Math.exp(s - top));
  const total = grown.reduce((a, b) => a + b, 0);
  return grown.map((g) => g / total);
}
export const scoresOf = (view: readonly number[], weights: Weights) =>
  weights.map((row) => dot(row, view));
export function press(view: readonly number[], weights: Weights): Key {
  const scores = scoresOf(view, weights);
  return scores.indexOf(Math.max(...scores)) as Key;
}
/** One step of learning. Gives new weights and leaves the old ones alone. */
export function learn(view: readonly number[], key: Key, weights: Weights, rate = RATE): Weights {
  const sure = chances(scoresOf(view, weights));
  return weights.map((row, k) => {
    const miss = (k === key ? 1 : 0) - sure[k];
    return row.map((w, i) => w + rate * miss * view[i]);
  });
}
export function train(moments: readonly Pair[], passes = PASSES): Weights {
  let weights: Weights = [0, 1, 2].map(() => moments[0][0].map(() => 0));
  for (let p = 0; p < passes; p++)
    for (const [view, key] of moments) weights = learn(view, key, weights);
  return weights;
}
export const accuracy = (moments: readonly Pair[], weights: Weights) =>
  moments.filter(([view, key]) => press(view, weights) === key).length / moments.length;

/** A repeatable stream of numbers in [0, 1). */
export function random(seed: number): () => number {
  let s = seed | 0;
  return () => {
    s = (s + 0x6d2b79f5) | 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
/** The same shuffle every time, so that the same lap gives the same ghost. */
export function shuffled<T>(list: readonly T[]): T[] {
  const out = [...list];
  const next = random(7);
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(next() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

export const pairOf = (m: Moment): Pair => [m.view, m.key];
/** The same moment, for a driver that is also told which key was down a moment before. */
export const remembering = (view: readonly number[], last: Key) => [
  ...view,
  ...[0, 1, 2].map((k) => (k === last ? 1 : 0)),
];
export const pairWithLast = (m: Moment): Pair => [remembering(m.view, m.last), m.key];
