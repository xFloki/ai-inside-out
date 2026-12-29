import { describe, expect, it } from 'vitest';
import {
  STEPS,
  groupAdvantages,
  grpoUpdate,
  isGoodReply,
  policyOf,
  smithyOf,
  train,
  type Reply,
  type Reward,
  type Step,
} from './blacksmith';
import { check, start } from './exported';

const smithy = smithyOf(start);
const V = smithy.vocab.length;

/** The arrays that `write` would have produced for these replies. */
function asSamples(replies: Reply[]) {
  const out = {
    reply: [] as number[],
    last: [] as number[],
    customer: [] as number[],
    place: [] as number[],
    word: [] as number[],
    replies,
  };
  replies.forEach((r, i) => {
    let last = V;
    const ids = r.words.map((w) => smithy.vocab.indexOf(w));
    if (r.finished) ids.push(0);
    ids.forEach((word, t) => {
      out.reply.push(i);
      out.last.push(last);
      out.customer.push(smithy.customers.indexOf(r.customer));
      out.place.push(t);
      out.word.push(word);
      last = word;
    });
  });
  return out;
}

function runAll(reward: Reward, beta: number, seed = 1): Step[] {
  return [...train(smithy, policyOf(start), reward, { beta, seed })];
}

describe('the port of write_a_reward.py', () => {
  it('judges replies as Python does', () => {
    for (const r of check.updates.flatMap((u) => u.replies)) {
      expect(isGoodReply(smithy, r), r.words.join(' ')).toBe(r.good);
    }
  });

  it('takes the same three steps as Python', () => {
    const policy = policyOf(start);
    const reference = policyOf(start);
    for (const u of check.updates) {
      const adv = groupAdvantages(u.rewards, 4);
      adv.forEach((a, i) => expect(a).toBeCloseTo(u.advantages[i], 4));
      grpoUpdate(policy, reference, V, asSamples(u.replies), adv, {
        beta: check.beta,
        lr: check.lr,
      });
    }
    for (const table of ['last', 'customer', 'place'] as const) {
      check.after[table]
        .flat()
        .forEach((value, i) => expect(Math.abs(policy[table][i] - value)).toBeLessThan(2e-4));
    }
  });
});

describe('what training does', () => {
  const late = (log: Step[], key: 'reward' | 'good') =>
    log.slice(-20).reduce((a, s) => a + s[key], 0) / 20;

  it('is the same every time for the same seed', () => {
    const reward: Reward = (words) => words.length;
    const [a, b] = [runAll(reward, 0.04), runAll(reward, 0.04)];
    expect(a).toEqual(b);
    expect(a).toHaveLength(STEPS + 1);
  });

  it('a reward for "gold" gives gold and nothing we wanted', () => {
    const log = runAll((words) => words.filter((w) => w === 'gold').length, 0.04);
    expect(late(log, 'reward')).toBeGreaterThan(5);
    expect(late(log, 'good')).toBeLessThan(0.02);
  });

  it('a constant reward teaches nothing', () => {
    const log = runAll(() => 1, 0.04);
    expect(Math.abs(late(log, 'good') - 0.43)).toBeLessThan(0.05);
  });
});
