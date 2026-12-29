/**
 * The blacksmith and GRPO in the browser: the same steps as blacksmith.py and write_a_reward.py,
 * checked against them in blacksmith.test.ts. Random numbers differ, so single runs differ too.
 */
import { createRng } from '@core/rng';

/** start.json, as the lesson's export writes it. */
export interface Start {
  vocab: string[];
  prices: Record<string, string>;
  pairs: string[];
  max_words: number;
  last: number[][];
  customer: number[][];
  place: number[][];
}

export interface Smithy {
  vocab: string[];
  prices: Record<string, string>;
  customers: string[];
  pairs: Set<string>;
  maxWords: number;
}

export interface Reply {
  customer: string;
  words: string[];
  finished: boolean;
}

export type Reward = (words: string[], finished: boolean, customer: string) => number;

/** Three tables of logits, each stored row after row. */
export interface Policy {
  last: Float64Array;
  customer: Float64Array;
  place: Float64Array;
}

/** One entry per written word: what the model saw, and what it chose. */
export interface Samples {
  reply: number[];
  last: number[];
  customer: number[];
  place: number[];
  word: number[];
  replies: Reply[];
}

export function smithyOf(start: Start): Smithy {
  return {
    vocab: start.vocab,
    prices: start.prices,
    customers: Object.keys(start.prices),
    pairs: new Set(start.pairs),
    maxWords: start.max_words,
  };
}

export function policyOf(start: Start): Policy {
  return {
    last: Float64Array.from(start.last.flat()),
    customer: Float64Array.from(start.customer.flat()),
    place: Float64Array.from(start.place.flat()),
  };
}

export const copy = (p: Policy): Policy => ({
  last: p.last.slice(),
  customer: p.customer.slice(),
  place: p.place.slice(),
});

export function isGoodReply(s: Smithy, { words, finished, customer }: Reply): boolean {
  if (!finished || words.at(-1) !== '.') return false;
  for (let i = 1; i < words.length; i++) {
    if (!s.pairs.has(`${words[i - 1]} ${words[i]}`)) return false;
  }
  const items = words.filter((w) => w in s.prices);
  const allPrices = Object.values(s.prices);
  const prices = words.filter((w) => allPrices.includes(w));
  return (
    items.length === 1 &&
    items[0] === customer &&
    prices.length === 1 &&
    prices[0] === s.prices[customer]
  );
}

/** Probabilities of the next word, written into `out`. */
function next(p: Policy, V: number, last: number, who: number, place: number, out: Float64Array) {
  let max = -Infinity;
  for (let v = 0; v < V; v++) {
    out[v] = p.last[last * V + v] + p.customer[who * V + v] + p.place[place * V + v];
    if (out[v] > max) max = out[v];
  }
  let sum = 0;
  for (let v = 0; v < V; v++) sum += out[v] = Math.exp(out[v] - max);
  for (let v = 0; v < V; v++) out[v] /= sum;
}

/** Writes one reply per customer in the list. */
export function write(s: Smithy, p: Policy, who: number[], rng: () => number): Samples {
  const V = s.vocab.length;
  const out = new Float64Array(V);
  const all: Samples = { reply: [], last: [], customer: [], place: [], word: [], replies: [] };
  who.forEach((c, r) => {
    let last = V;
    const words: string[] = [];
    let finished = false;
    for (let t = 0; t < s.maxWords && !finished; t++) {
      next(p, V, last, c, t, out);
      let u = rng();
      let word = 0;
      while (word < V - 1 && (u -= out[word]) >= 0) word++;
      all.reply.push(r);
      all.last.push(last);
      all.customer.push(c);
      all.place.push(t);
      all.word.push(word);
      if (word === 0) finished = true;
      else words.push(s.vocab[word]);
      last = word;
    }
    all.replies.push({ customer: s.customers[c], words, finished });
  });
  return all;
}

/** Each reply against the others to the same customer: subtract the mean, divide by the spread. */
export function groupAdvantages(rewards: number[], group: number): number[] {
  const out: number[] = [];
  for (let g = 0; g < rewards.length; g += group) {
    const rs = rewards.slice(g, g + group);
    const mean = rs.reduce((a, b) => a + b, 0) / rs.length;
    const std = Math.sqrt(rs.reduce((a, r) => a + (r - mean) ** 2, 0) / rs.length);
    for (const r of rs) out.push((r - mean) / (std + 1e-6));
  }
  return out;
}

/** The log-probability of every word that was written, for this policy. */
export function logProbs(p: Policy, V: number, s: Samples): Float64Array {
  const out = new Float64Array(V);
  return Float64Array.from(s.word, (word, i) => {
    next(p, V, s.last[i], s.customer[i], s.place[i], out);
    return Math.log(out[word]);
  });
}

export interface UpdateOptions {
  beta: number;
  lr: number;
  epochs?: number;
  clip?: number;
}

/**
 * One step uphill on one batch of replies. `old` is what `logProbs` gave when they were written,
 * `pulls` what the leash takes away from the push of each word.
 */
export function grpoEpoch(
  policy: Policy,
  V: number,
  s: Samples,
  advantages: number[],
  old: Float64Array,
  pulls: ArrayLike<number>,
  { lr, clip = 0.2 }: { lr: number; clip?: number },
): void {
  const out = new Float64Array(V);
  const grad: Policy = {
    last: new Float64Array(policy.last.length),
    customer: new Float64Array(policy.customer.length),
    place: new Float64Array(policy.place.length),
  };
  for (let i = 0; i < s.word.length; i++) {
    next(policy, V, s.last[i], s.customer[i], s.place[i], out);
    const ratio = Math.exp(Math.log(out[s.word[i]]) - old[i]);
    const adv = advantages[s.reply[i]];
    const far = adv > 0 ? ratio > 1 + clip : ratio < 1 - clip;
    const weight = ((far ? 0 : adv * ratio) - pulls[i]) / advantages.length;
    for (let v = 0; v < V; v++) {
      const g = weight * ((v === s.word[i] ? 1 : 0) - out[v]);
      grad.last[s.last[i] * V + v] += g;
      grad.customer[s.customer[i] * V + v] += g;
      grad.place[s.place[i] * V + v] += g;
    }
  }
  for (const table of ['last', 'customer', 'place'] as const) {
    for (let i = 0; i < grad[table].length; i++) policy[table][i] += lr * grad[table][i];
  }
}

/** Moves `policy` in place on one batch of replies. */
export function grpoUpdate(
  policy: Policy,
  reference: Policy,
  V: number,
  s: Samples,
  advantages: number[],
  { beta, lr, epochs = 2, clip = 0.2 }: UpdateOptions,
): void {
  const old = logProbs(policy, V, s);
  const ref = logProbs(reference, V, s);
  for (let e = 0; e < epochs; e++) {
    const now = logProbs(policy, V, s);
    const pulls = now.map((logp, i) => beta * (1 - Math.exp(ref[i] - logp)));
    grpoEpoch(policy, V, s, advantages, old, pulls, { lr, clip });
  }
}

export interface Shown extends Reply {
  reward: number;
  good: boolean;
}

export interface Step {
  /** Average reward of the 64 replies of this step. */
  reward: number;
  /** Share of them that are what we wanted. */
  good: number;
  /** The first two replies to every customer. */
  shown: Shown[];
}

export const STEPS = 200;
export const GROUP = 16;

/**
 * The whole run, one entry per step. Entry k shows replies written before update k, so entry 0
 * is the untouched model and entry STEPS the trained one. Yields now and then, so that the page
 * stays alive while it trains.
 */
export function* train(
  s: Smithy,
  start: Policy,
  reward: Reward,
  { beta, seed = 1, lr = 0.5 }: { beta: number; seed?: number; lr?: number },
): Generator<Step, Step[]> {
  const rng = createRng(seed);
  const policy = copy(start);
  const who = s.customers.flatMap((_, c) => Array.from({ length: GROUP }, () => c));
  const log: Step[] = [];
  for (let k = 0; k <= STEPS; k++) {
    const batch = write(s, policy, who, rng);
    const scored = batch.replies.map((r) => ({
      ...r,
      reward: reward(r.words, r.finished, r.customer),
      good: isGoodReply(s, r),
    }));
    const step: Step = {
      reward: scored.reduce((a, r) => a + r.reward, 0) / scored.length,
      good: scored.filter((r) => r.good).length / scored.length,
      shown: scored.filter((_, i) => i % GROUP < 2),
    };
    log.push(step);
    if (k < STEPS) {
      const rewards = scored.map((r) => r.reward);
      grpoUpdate(policy, start, s.vocab.length, batch, groupAdvantages(rewards, GROUP), {
        beta,
        lr,
      });
    }
    yield step;
  }
  return log;
}
