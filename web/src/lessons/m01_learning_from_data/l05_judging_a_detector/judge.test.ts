import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import {
  LESSON,
  STOPS,
  accuracy,
  cheapest,
  cost,
  histogram,
  judge,
  precision,
  recall,
  sweep,
  type ScoreData,
} from './judge';

const data: ScoreData = JSON.parse(readFileSync(`public/data/${LESSON}/scores.json`, 'utf8')).data;
const { val, test } = data.words;

describe('judge', () => {
  it('gives the numbers Python gives', () => {
    for (const row of data.reference) {
      const c = judge(test, row.z, row.share);
      expect(recall(c)).toBeCloseTo(row.recall, 4);
      expect(precision(c)).toBeCloseTo(row.precision, 4);
      expect(accuracy(c)).toBeCloseTo(row.accuracy, 4);
      expect(cost(c, 1, 10)).toBeCloseTo(row.cost, 2);
    }
  });
  it('has no precision without alarms', () => {
    expect(precision(judge(test, 99, 0.1))).toBeNaN();
  });
});

describe('histogram', () => {
  it('splits exactly where the threshold splits', () => {
    const bins = histogram(test.spam);
    expect(bins.reduce((a, b) => a + b)).toBe(test.spam.length);
    STOPS.slice(1, -1).forEach((stop, i) => {
      const above = bins.slice(i + 1).reduce((a, b) => a + b);
      expect(above).toBe(test.spam.filter((v) => v > stop).length);
    });
  });
});

describe('what the page says', () => {
  it('a perfect choice on one set can cost more than doing nothing on the next', () => {
    const z = cheapest(val, 0.001, 1, 10);
    expect(judge(val, z, 0.001).falseAlarms).toBe(0);
    expect(cost(judge(val, z, 0.001), 1, 10)).toBeLessThan(1);
    expect(cost(judge(test, z, 0.001), 1, 10)).toBeGreaterThan(5);
  });
  it('rarity bends precision and leaves the other two rates alone', () => {
    const [common, rare] = [sweep(test, 0.12), sweep(test, 0.001)];
    common.forEach((point, i) => {
      expect(rare[i].recall).toBeCloseTo(point.recall, 9);
      expect(rare[i].disturbed).toBeCloseTo(point.disturbed, 9);
      expect(rare[i].precision).toBeLessThanOrEqual(point.precision);
    });
  });
});
