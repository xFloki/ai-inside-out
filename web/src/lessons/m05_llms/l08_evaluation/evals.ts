/**
 * Types of the l08_evaluation export and the statistics the pieces compute on it. They mirror
 * lessons/m05_llms/l08_evaluation/evaluation.py; evals.test.ts checks them against its numbers.
 */
import { createRng, randInt, shuffled } from '@core/rng';

export const LESSON = 'm05_llms/l08_evaluation';

export interface Bin {
  low: number;
  high: number;
  count: number;
  confidence: number | null;
  accuracy: number | null;
}

export interface Results {
  models: { key: string; id: string; label: string; parameters_m: number }[];
  tasks: { key: string; label: string; chance: number }[];
  chance: number;
  questions: { task: string; prompt: string; options: string[]; answer: number }[];
  /** probs[model][question][option] */
  probs: Record<string, number[][]>;
  summary: Record<
    string,
    { accuracy: number; low: number; high: number; n: number; ece: number; bins: Bin[] }
  >;
  /** Accuracy when each option's log-probability is divided by its number of tokens, in all and per task. */
  accuracy_per_token: Record<string, Record<string, number>>;
  comparisons: {
    a: string;
    b: string;
    difference: number;
    low: number;
    high: number;
    p_a_better: number;
  }[];
}

/** The option the model chose: the most probable one. */
export function choice(probs: readonly number[]): number {
  let best = 0;
  for (let i = 1; i < probs.length; i++) if (probs[i] > probs[best]) best = i;
  return best;
}

/** 1 for every question the model got right, 0 otherwise. */
export function correctAnswers(results: Results, model: string): number[] {
  return results.questions.map((q, i) => (choice(results.probs[model][i]) === q.answer ? 1 : 0));
}

/** The first `n` questions of a shuffled deck: the exam you would have written on another day. */
export function drawExam(indices: readonly number[], n: number, seed: number): number[] {
  if (n >= indices.length) return [...indices];
  return shuffled(createRng(seed * 7919 + 1), indices).slice(0, n);
}

export const mean = (xs: readonly number[]) =>
  xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : 0;

/** The middle 95% of the accuracies found by resampling the questions with replacement. */
export function bootstrapInterval(
  correct: readonly number[],
  seed = 0,
  nResamples = 1000,
): [number, number] {
  const rng = createRng(seed + 1);
  const n = correct.length;
  const scores = Array.from({ length: nResamples }, () => {
    let s = 0;
    for (let i = 0; i < n; i++) s += correct[randInt(rng, 0, n)];
    return s / n;
  }).sort((a, b) => a - b);
  const at = (q: number) => scores[Math.round(q * (nResamples - 1))];
  return [at(0.025), at(0.975)];
}

/** Answers grouped by how confident the model was, with how often it was right in each group. */
export function reliabilityBins(
  confidence: readonly number[],
  correct: readonly number[],
  nBins = 5,
): Bin[] {
  return Array.from({ length: nBins }, (_, b) => {
    const low = b / nBins;
    const high = (b + 1) / nBins;
    const inside = confidence.flatMap((c, i) =>
      Math.min(nBins - 1, Math.floor(c * nBins + 1e-9)) === b ? [i] : [],
    );
    const pick = (xs: readonly number[]) => (inside.length ? mean(inside.map((i) => xs[i])) : null);
    return {
      low,
      high,
      count: inside.length,
      confidence: pick(confidence),
      accuracy: pick(correct),
    };
  });
}
