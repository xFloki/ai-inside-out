/**
 * The samplers of this lesson, in the browser. A port of
 * `lessons/m04_transformer/l06_generation/sampling.py`: same functions, same order,
 * and `sampling.test.ts` checks them against distributions exported from Python.
 */

/** Field names match the Python `SamplingConfig` so exported settings load as they are. */
export interface SamplingConfig {
  /** 0 means greedy: always the top token. */
  temperature: number;
  /** 0 means off. */
  top_k: number;
  /** 1 means off. */
  top_p: number;
  /** 1 means off. */
  repetition_penalty: number;
  /** How far back the repetition penalty looks. */
  penalty_window: number;
}

export const DEFAULT_SAMPLING: SamplingConfig = {
  temperature: 1,
  top_k: 0,
  top_p: 1,
  repetition_penalty: 1,
  penalty_window: 64,
};

export type Logits = Float64Array;

/** Scores to probabilities. A score of -Infinity becomes probability 0. */
export function softmax(logits: ArrayLike<number>): Float64Array {
  let max = -Infinity;
  for (let i = 0; i < logits.length; i++) if (logits[i] > max) max = logits[i];
  const out = new Float64Array(logits.length);
  let total = 0;
  for (let i = 0; i < out.length; i++) {
    out[i] = Math.exp(logits[i] - max);
    total += out[i];
  }
  for (let i = 0; i < out.length; i++) out[i] /= total;
  return out;
}

export function applyTemperature(logits: Logits, temperature: number): Logits {
  return logits.map((x) => x / temperature);
}

/** Keep the k highest logits and rule the rest out. */
export function topKFilter(logits: Logits, k: number): Logits {
  if (k <= 0 || k >= logits.length) return logits;
  const kthLargest = Float64Array.from(logits).sort()[logits.length - k];
  return logits.map((x) => (x < kthLargest ? -Infinity : x));
}

/** Indices from most to least likely; ties keep their original order. */
export function ranked(values: ArrayLike<number>): number[] {
  return Array.from({ length: values.length }, (_, i) => i).sort(
    (a, b) => values[b] - values[a] || a - b,
  );
}

/** Nucleus sampling: keep the smallest set of top tokens whose probability adds up to p. */
export function topPFilter(logits: Logits, p: number): Logits {
  if (p >= 1) return logits;
  const probs = softmax(logits);
  const out = new Float64Array(logits.length).fill(-Infinity);
  let massBefore = 0; // probability of everything ranked above the current token
  for (const i of ranked(logits)) {
    if (massBefore >= p) break;
    out[i] = logits[i];
    massBefore += probs[i];
  }
  return out;
}

/** Make every token that already appeared less likely (the rule from the CTRL paper). */
export function applyRepetitionPenalty(
  logits: Logits,
  previousIds: ArrayLike<number>,
  penalty: number,
): Logits {
  if (penalty === 1 || previousIds.length === 0) return logits;
  const out = Float64Array.from(logits);
  for (const id of new Set(Array.from(previousIds))) {
    out[id] = out[id] > 0 ? out[id] / penalty : out[id] * penalty;
  }
  return out;
}

/** The distribution after each setting has acted, in the order they are applied. */
export interface Stages {
  /** What the model said: softmax of the raw logits. */
  model: Float64Array;
  penalty: Float64Array;
  temperature: Float64Array;
  top_k: Float64Array;
  /** After top-p: the distribution the next token is drawn from. */
  final: Float64Array;
}

function onlyArgmax(logits: Logits): Float64Array {
  const out = new Float64Array(logits.length);
  out[ranked(logits)[0]] = 1;
  return out;
}

/** Runs the whole pipeline and keeps the distribution after every stage. */
export function samplingStages(
  rawLogits: ArrayLike<number>,
  previousIds: ArrayLike<number>,
  config: SamplingConfig,
): Stages {
  let logits: Logits = Float64Array.from(rawLogits);
  const model = softmax(logits);
  const recent =
    config.penalty_window > 0 ? Array.from(previousIds).slice(-config.penalty_window) : [];
  logits = applyRepetitionPenalty(logits, recent, config.repetition_penalty);
  const penalty = softmax(logits);
  if (config.temperature === 0) {
    const greedy = onlyArgmax(logits);
    return { model, penalty, temperature: greedy, top_k: greedy, final: greedy };
  }
  logits = applyTemperature(logits, config.temperature);
  const temperature = softmax(logits);
  logits = topKFilter(logits, config.top_k);
  const top_k = softmax(logits);
  logits = topPFilter(logits, config.top_p);
  return { model, penalty, temperature, top_k, final: softmax(logits) };
}

/** The distribution the next token is drawn from. */
export function nextTokenProbs(
  rawLogits: ArrayLike<number>,
  previousIds: ArrayLike<number>,
  config: SamplingConfig,
): Float64Array {
  return samplingStages(rawLogits, previousIds, config).final;
}

/** How undecided a distribution is, in bits. 0 is certain; log2(V) is uniform. */
export function entropyBits(probs: ArrayLike<number>): number {
  let h = 0;
  for (let i = 0; i < probs.length; i++) if (probs[i] > 0) h -= probs[i] * Math.log2(probs[i]);
  return h;
}
