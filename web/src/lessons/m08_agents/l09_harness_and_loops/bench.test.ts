import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { editText, interval, runKey, score, type Evals } from './bench';

const file = new URL(
  '../../../../public/data/m08_agents/l09_harness_and_loops/evals.json',
  import.meta.url,
);
const data = (JSON.parse(readFileSync(file, 'utf8')) as { data: Evals }).data;

describe('scores', () => {
  it('match the Python side with all trials', () => {
    for (const [key, expected] of Object.entries(data.summary)) {
      const s = score(data, key, data.trials);
      expect(s.passed).toBe(expected.passed);
      expect(s.low).toBeCloseTo(expected.interval[0], 5);
      expect(s.high).toBeCloseTo(expected.interval[1], 5);
      expect(s.calls).toBeCloseTo(expected.calls, 5);
    }
  });

  it('stay inside 0 and 1 at the extremes', () => {
    expect(interval(0, 6)[0]).toBeCloseTo(0, 9);
    expect(interval(6, 6)[1]).toBeCloseTo(1, 9);
  });

  it('cannot tell the loop alone from the full harness with 5 trials, and can with 40', () => {
    const overlap = (n: number) => score(data, '010', n).high > score(data, '111', n).low;
    expect(overlap(5)).toBe(true);
    expect(overlap(40)).toBe(false);
  });
});

describe('controls and text', () => {
  it('name an exported run for every combination', () => {
    for (const instructions of [true, false])
      for (const feedback of [true, false])
        for (const protect of [true, false])
          expect(data.runs[runKey({ instructions, feedback, protect })]).toBeDefined();
  });

  it('describe every edit in words', () => {
    for (const log of data.logs)
      for (const { edit } of log) expect(editText(edit).length).toBeGreaterThan(10);
  });
});
