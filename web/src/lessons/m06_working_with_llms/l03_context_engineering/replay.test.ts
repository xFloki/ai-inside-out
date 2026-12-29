import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { unwrapData } from '@core/data';
import { callCost, layout, runningCost, runningTokens, type Replay } from './replay';

const file = fileURLToPath(
  new URL(
    '../../../../public/data/m06_working_with_llms/l03_context_engineering/replay.json',
    import.meta.url,
  ),
);
const replay = unwrapData<Replay>(JSON.parse(readFileSync(file, 'utf8'))).data;
const prices = replay.prices['Claude Sonnet 5.6'];

describe('the bill', () => {
  it('matches the totals computed in Python for every strategy', () => {
    for (const strategy of Object.values(replay.strategies)) {
      const plain = runningCost(strategy.calls, prices, false).at(-1)!;
      const cached = runningCost(strategy.calls, prices, true).at(-1)!;
      expect(plain).toBeCloseTo(strategy.totals.dollars, 6);
      expect(cached).toBeCloseTo(strategy.totals.dollars_cached, 6);
      // Python counts the prompts; the page also counts what the summary calls sent.
      const summaries = strategy.calls.reduce((n, c) => n + (c.summary?.[0] ?? 0), 0);
      expect(runningTokens(strategy.calls).at(-1)).toBe(strategy.totals.prompt_tokens + summaries);
    }
  });

  it('prices one call by hand', () => {
    const call = { prompt: 1000, cached: 800, output: 100, summary: null } as never;
    const list = { input: 2, output: 10, cache_write: 2.5, cache_read: 0.1 };
    expect(callCost(call, list, false)).toBeCloseTo(3000e-6, 9);
    expect(callCost(call, list, true)).toBeCloseTo(1580e-6, 9);
  });

  it('bills rejected calls only when asked to', () => {
    const calls = replay.strategies.keep_everything.calls;
    expect(calls.some((call) => !call.fits)).toBe(true);
    const billed = runningCost(calls, prices, false).at(-1)!;
    const all = runningCost(calls, prices, false, true).at(-1)!;
    expect(all).toBeGreaterThan(billed);
  });
});

describe('layout', () => {
  const a: [string, number] = ['a', 100];
  const b: [string, number] = ['b', 300];
  const c: [string, number] = ['c', 50];
  const s: [string, number] = ['s', 40];

  it('puts the blocks of a call back to back', () => {
    const segments = layout([a, b], [a, b, c], 1);
    expect(segments.map((x) => [x.id, x.start, x.tokens])).toEqual([
      ['a', 0, 100],
      ['b', 100, 300],
      ['c', 400, 50],
    ]);
    expect(segments.map((x) => x.change)).toEqual(['same', 'same', 'entering']);
  });

  it('grows new blocks from nothing and shrinks removed ones where they stood', () => {
    // b is replaced by a summary s, and c is appended.
    const half = layout([a, b], [a, s, c], 0.5);
    expect(half.map((x) => x.id)).toEqual(['a', 'b', 's', 'c']);
    expect(half.map((x) => x.tokens)).toEqual([100, 150, 20, 25]);
    expect(half.map((x) => x.change)).toEqual(['same', 'leaving', 'entering', 'entering']);
    const done = layout([a, b], [a, s, c], 1);
    expect(done.filter((x) => x.tokens > 0).map((x) => x.id)).toEqual(['a', 's', 'c']);
  });

  it('slides a cleared tool result between its two sizes', () => {
    const [, cleared] = layout([a, b], [a, ['b', 20]], 0.5, { b: { tokens: 300 } });
    expect(cleared.tokens).toBe(160);
    expect(cleared.change).toBe('resized');
    expect(layout([a, ['b', 20]], [a, ['b', 20]], 1, { b: { tokens: 300 } })[1].cleared).toBe(true);
  });

  it('always ends at the prompt size the export reports', () => {
    for (const strategy of Object.values(replay.strategies)) {
      strategy.calls.forEach((call, i) => {
        const previous = i > 0 ? strategy.calls[i - 1].blocks : [];
        const end = layout(previous, call.blocks, 1, replay.blocks).at(-1)!;
        expect(end.start + end.tokens).toBe(call.prompt);
      });
    }
  });
});
