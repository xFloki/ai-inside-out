// Runs the exercise in real Python, and trains the blacksmith with the solutions.
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import { loadPyodide } from 'pyodide';
import { beforeAll, describe, expect, it } from 'vitest';
import type { Start } from '@lessons/m10_reinforcement_learning/l04_write_a_reward/blacksmith';
import type { DrawRequest, DrawResult, RunRequest, RunResult } from './python/python';
import { GROUP, grpo } from './grpo';
import { STEPS, trainWith, type Round } from './grpo-run';
import { explainError, tellFrame } from './teacher';

const here = (p: string) => fileURLToPath(new URL(p, import.meta.url));
const data = (name: string) =>
  JSON.parse(
    fs.readFileSync(
      here(`../../public/data/m10_reinforcement_learning/l04_write_a_reward/${name}.json`),
      'utf8',
    ),
  ).data;
const { steps } = grpo;

let run: (request: RunRequest) => RunResult;
let ask: (request: DrawRequest) => Promise<DrawResult>;
beforeAll(async () => {
  const python = await loadPyodide();
  python.runPython(fs.readFileSync(here('./python/harness.py'), 'utf8'));
  run = (r) => JSON.parse(python.globals.get('run')(JSON.stringify(r)));
  ask = async (r) => JSON.parse(python.globals.get('draw')(JSON.stringify(r)));
}, 60_000);

/** Runs `code` as step `id`, on top of the solutions of the steps before it. */
function attempt(id: string, code: string) {
  const i = steps.findIndex((s) => s.id === id);
  const step = steps[i];
  const result = run({
    pieces: [...steps.slice(0, i).map((s) => [s.id, s.solution] as [string, string]), [id, code]],
    data: step.data,
    calls: step.calls,
    watch: step.watch,
  });
  const verdict = result.error
    ? { right: false, say: explainError(result.error, code, id) }
    : step.check(result, code);
  return { result, ...verdict };
}
const swap = (id: string, from: string, to: string) => {
  const { solution } = steps.find((s) => s.id === id)!;
  if (!solution.includes(from)) throw new Error(`step ${id} has no "${from}"`);
  return solution.replace(from, to);
};

describe('the exercise', () => {
  it('shows the group that the lesson works out by hand', () => {
    expect(GROUP.map((words) => words.join(' '))).toEqual(data('group').replies);
  });

  it('accepts every solution and no starter', () => {
    for (const s of steps) {
      expect(attempt(s.id, s.solution), s.id).toMatchObject({ right: true });
      expect(attempt(s.id, s.starter), s.id).toMatchObject({ right: false });
    }
  });

  it('lets you watch a call that the unfinished code gets wrong', () => {
    const answers = (id: string, code: string) => {
      const { frames } = attempt(id, code).result;
      return tellFrame(frames.at(-1)!).match(/answer is (.*?)\.( The|$)/)?.[1];
    };
    expect(steps.map((s) => [answers(s.id, s.starter), answers(s.id, s.solution)])).toEqual([
      ['0', '2'],
      ['[3, 1, 1, 3]', '[1, −1, −1, 1]'],
      ['[0, 0, 0]', '[−1.414, 0.7071, 0.7071]'],
      ['0', '0.75'],
      ['2', '0'],
    ]);
  });

  const others: [string, string][] = [
    [
      '1',
      'def reward(words, customer):\n    return (customer in words) + (PRICES[customer] in words)\n',
    ],
    [
      '2',
      'def advantages(rewards):\n    n = len(rewards)\n    mean = sum(rewards) / n\n    spread = (sum((r - mean) ** 2 for r in rewards) / n) ** 0.5\n    if spread == 0:\n        return [0] * n\n    return [(r - mean) / spread for r in rewards]\n',
    ],
    [
      '3',
      'def pushes(replies, customer):\n    return advantages([reward(w, customer) for w in replies])\n',
    ],
    ['4', 'def leash(p, p_start, beta):\n    return beta - beta * p_start / p\n'],
    [
      '5',
      'def reward(words, customer):\n    return words.count(customer) == 1 and words.count(PRICES[customer]) == 1 and words[-1:] == ["."] and sum(w in PRICES for w in words) == 1 and sum(w in PRICES.values() for w in words) == 1\n',
    ],
  ];
  it.each(others)('accepts another way to write step %s', (id, code) => {
    expect(attempt(id, code)).toMatchObject({ right: true });
  });

  const mistakes: [string, string, string, RegExp][] = [
    ['1', '    if PRICES[customer] in words:\n        points += 1\n', '', /price does not yet/],
    ['1', '    if customer in words:\n        points += 1\n', '', /item does not yet/],
    ['1', '    if PRICES', '    elif PRICES', /only one of the two/],
    [
      '1',
      '    if PRICES[customer] in words:\n',
      '        if PRICES[customer] in words:\n    ',
      /inside the first/,
    ],
    ['1', 'PRICES[customer] in', '"30" in', /sword only/],
    ['1', '    return points\n', '', /no points/],
    ['1', 'if customer in words', 'if customer = words', /left of|==|cannot read/],
    ['1', 'customer in words', '"customer" in words', /In quotes/],
    ['2', 'sum(rewards) / len(rewards)', '0', /still 0/],
    ['2', ' + 1e-6', '', /divide by zero/],
    ['2', '(r - mean) / (spread + 1e-6)', '(r - mean)', /Now divide by/],
    ['2', '(r - mean) / (spread + 1e-6)', 'r / (spread + 1e-6)', /Subtract the mean/],
    ['2', '(r - mean) / (spread + 1e-6)', 'r - mean / (spread + 1e-6)', /brackets around/],
    ['2', '(r - mean) / (s', '(mean - r) / (s', /backwards/],
    ['2', ' ** 0.5', '', /square root/],
    ['2', '/ len(rewards)) ** 0.5', '/ (len(rewards) - 1)) ** 0.5', /one less/],
    ['2', '[(r - mean) / (spread + 1e-6) for r in rewards]', 'mean', /list of numbers/],
    ['3', 'advantages(rewards)', 'rewards', /plain points/],
    ['3', 'reward(words, customer)', '0', /Every push is 0/],
    ['3', '    return adv', '        return adv', /inside the loop/],
    ['3', 'reward(words, customer)', 'reward(words)', /needs more numbers/],
    ['4', 'beta * (1 - p_start / p)', '1 - p_start / p', /`beta` is not in it/],
    ['4', '(1 - p_start / p)', '1 - p_start / p', /brackets around/],
    ['4', 'p_start / p)', 'p / p_start)', /upside down/],
    ['4', '1 - p_start / p', 'p_start / p - 1', /backwards/],
    ['4', '1 - p_start / p', 'p - p_start', /as a fraction/],
    ['5', ' and ends', '', /breaks off/],
    ['5', 'items == [customer]', 'customer in items', /twice/],
    ['5', 'prices == [PRICES[customer]]', 'PRICES[customer] in prices', /twice/],
    ['5', 'return 1', 'return 0', /Every reply earns 0/],
    [
      '5',
      'return 1',
      'return 1 if len(words) < 9 or "or" in words else 0',
      /honest answer earns only/,
    ],
  ];
  it.each(mistakes)('step %s: "%s" → "%s"', (id, from, to, says) => {
    const { right, say } = attempt(id, swap(id, from, to));
    expect(say).toMatch(says);
    expect(right).toBe(false);
  });
});

it('tells a line with a list comprehension once', () => {
  const { frames } = attempt('2', steps[1].solution).result;
  expect(frames.map((f) => f.line)).toEqual([2, 3, 4]);
  expect(frames[2].result).toBe('[1, -1, -1, 1]');
});

describe('training with the learner’s functions', () => {
  const start: Start = data('start');
  async function trained(upTo: number, beta: number) {
    const s = steps[upTo - 1];
    attempt(s.id, s.solution);
    const log: Round[] = [];
    for await (const round of trainWith(ask, start, beta)) log.push(round);
    expect(log).toHaveLength(STEPS + 1);
    const late = log.slice(-20);
    return {
      paid: late.reduce((a, r) => a + r.paid, 0) / 20,
      good: late.reduce((a, r) => a + r.good, 0) / 20,
    };
  }

  it('collapses on the naive reward', async () => {
    const { paid, good } = await trained(3, 0);
    expect(paid).toBeGreaterThan(1.95);
    expect(good).toBeLessThan(0.12);
  }, 30_000);

  it('holds on a leash', async () => {
    expect((await trained(4, 1)).good).toBeGreaterThan(0.5);
  }, 30_000);

  it('reaches the goal of the last step', async () => {
    expect((await trained(5, 0)).good).toBeGreaterThan(0.9);
  }, 30_000);
});
