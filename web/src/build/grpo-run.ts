/**
 * Trains the blacksmith of m10 l04 with the learner's functions: `pushes` decides which replies
 * become more likely, `leash` how hard each word is pulled back. The rest of the update is the
 * lesson's own (blacksmith.ts).
 */
import { createRng } from '@core/rng';
import {
  GROUP as SIZE,
  STEPS,
  copy,
  grpoEpoch,
  isGoodReply,
  logProbs,
  policyOf,
  smithyOf,
  write,
  type Reply,
  type Start,
} from '@lessons/m10_reinforcement_learning/l04_write_a_reward/blacksmith';
import type { DrawRequest, DrawResult } from './python/python';

export { STEPS };
export interface Round {
  /** Average points of the 64 replies. */
  paid: number;
  /** Share of them that are good. */
  good: number;
  /** The first reply to each customer. */
  shown: (Reply & { points: number; good: boolean })[];
}
export type Ask = (request: DrawRequest) => Promise<DrawResult>;

const numbers = (values: unknown[] | undefined) =>
  values?.every((v) => typeof v === 'number' || typeof v === 'boolean') ? values.map(Number) : null;

/** Yields one round at a time. Stops early if the learner's code fails on a reply. */
export async function* trainWith(
  ask: Ask,
  start: Start,
  beta: number,
  seed = 1,
): AsyncGenerator<Round> {
  const smithy = smithyOf(start);
  const reference = policyOf(start);
  const policy = copy(reference);
  const V = smithy.vocab.length;
  const rng = createRng(seed);
  const who = smithy.customers.flatMap((_, c) => Array.from({ length: SIZE }, () => c));
  for (let k = 0; k <= STEPS; k++) {
    const batch = write(smithy, policy, who, rng);
    const { replies } = batch;
    const got = await ask({
      ask: {
        points: ['reward', replies.map((r) => [r.words, r.customer])],
        pushes: [
          'pushes',
          smithy.customers.map((c, i) => [
            replies.slice(i * SIZE, (i + 1) * SIZE).map((r) => r.words),
            c,
          ]),
        ],
      },
    });
    const points = numbers(got.points);
    const pushes = numbers((got.pushes ?? []).flat());
    if (!points || pushes?.length !== replies.length) return;
    const scored = replies.map((r, i) => ({
      ...r,
      points: points[i],
      good: isGoodReply(smithy, r),
    }));
    yield {
      paid: points.reduce((a, p) => a + p, 0) / points.length,
      good: scored.filter((r) => r.good).length / scored.length,
      shown: scored.filter((_, i) => i % SIZE === 0),
    };
    if (k === STEPS) return;
    const old = logProbs(policy, V, batch);
    const first = logProbs(reference, V, batch);
    for (let epoch = 0; epoch < 2; epoch++) {
      let pulls: number[] = Array.from(old, () => 0);
      if (beta > 0) {
        const now = logProbs(policy, V, batch);
        const rows = Array.from(now, (p, i) => [Math.exp(p), Math.exp(first[i]), beta]);
        const answer = numbers((await ask({ ask: { pulls: ['leash', rows] } })).pulls);
        if (!answer) return;
        pulls = answer;
      }
      grpoEpoch(policy, V, batch, pushes, old, pulls, { lr: 0.5 });
    }
  }
}
