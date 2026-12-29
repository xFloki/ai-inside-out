import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { compare, editText, interval, runKey, score, type Evals } from './bench';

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

  it('compare two harnesses as Python does', () => {
    for (const [pair, [better, worse, p]] of Object.entries(data.compared)) {
      const [before, now] = pair.split('>');
      const c = compare(data, before, now, data.trials);
      expect([c.better, c.worse]).toEqual([better, worse]);
      expect(c.p).toBeCloseTo(p, 5);
    }
  });

  it('cannot say with 5 trials that instructions help the loop, and can with 40', () => {
    expect(compare(data, '010', '110', 5).p).toBeGreaterThan(0.05);
    expect(compare(data, '010', '110', 40).p).toBeLessThan(0.001);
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
