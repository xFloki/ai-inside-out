import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import {
  bootstrapInterval,
  choice,
  correctAnswers,
  drawExam,
  mean,
  reliabilityBins,
  type Results,
} from './evals';

const results = JSON.parse(
  readFileSync(
    new URL('../../../../public/data/m05_llms/l08_evaluation/results.json', import.meta.url),
    'utf8',
  ),
).data as Results;
const all = results.questions.map((_, i) => i);

describe('scoring', () => {
  it('picks the most probable option', () => {
    expect(choice([0.1, 0.6, 0.3])).toBe(1);
  });

  it('gives the accuracies Python computed', () => {
    for (const { key } of results.models)
      expect(mean(correctAnswers(results, key))).toBeCloseTo(results.summary[key].accuracy, 6);
  });
});

describe('statistics', () => {
  it('gives nearly the intervals Python computed (the random draws differ)', () => {
    for (const { key } of results.models) {
      const [low, high] = bootstrapInterval(correctAnswers(results, key));
      expect(Math.abs(low - results.summary[key].low)).toBeLessThan(0.02);
      expect(Math.abs(high - results.summary[key].high)).toBeLessThan(0.02);
    }
  });

  it('widens the interval when there are fewer questions', () => {
    const correct = correctAnswers(results, 'gpt2');
    const width = (n: number) => {
      const [low, high] = bootstrapInterval(drawExam(all, n, 3).map((i) => correct[i]));
      return high - low;
    };
    expect(width(20)).toBeGreaterThan(1.8 * width(200));
  });

  it('draws the same exam for the same seed, without repeats', () => {
    const exam = drawExam(all, 50, 4);
    expect(new Set(exam).size).toBe(50);
    expect(drawExam(all, 50, 4)).toEqual(exam);
    expect(drawExam(all, 50, 5)).not.toEqual(exam);
  });

  it('groups answers by confidence like Python does', () => {
    for (const { key } of results.models) {
      const confidence = results.probs[key].map((p) => Math.max(...p));
      const bins = reliabilityBins(confidence, correctAnswers(results, key));
      expect(bins.reduce((n, b) => n + b.count, 0)).toBe(200);
      bins.forEach((b, i) =>
        expect(Math.abs(b.count - results.summary[key].bins[i].count)).toBeLessThanOrEqual(1),
      );
    }
  });
});

describe('claims the page makes', () => {
  const lead = (n: number, seed: number) => {
    const exam = drawExam(all, n, seed);
    const score = (m: string) => mean(exam.map((i) => correctAnswers(results, m)[i]));
    return score('smollm2-135m') - score('gpt2');
  };

  it('a 20-question exam often puts SmolLM2 135M ahead of GPT-2', () => {
    const wins = Array.from({ length: 30 }, (_, s) => lead(20, s)).filter((d) => d > 0).length;
    expect(wins).toBeGreaterThanOrEqual(4);
  });

  it('starts from an exam that SmolLM2 does not win, so the goal is not met on arrival', () => {
    expect(lead(200, 0)).toBeCloseTo(-0.02, 6);
  });

  it('another scoring rule reverses the ranking', () => {
    expect(results.accuracy_per_token['gpt2'].all).toBeCloseTo(0.685, 6);
    expect(results.accuracy_per_token['smollm2-135m'].all).toBeCloseTo(0.775, 6);
  });

  it('GPT-2 loses only capitals under the per-token rule: 34 right become 11', () => {
    const { capitals, ...others } = results.accuracy_per_token['gpt2'];
    expect(Math.round(capitals * 40)).toBe(11);
    for (const task of ['antonyms', 'categories', 'agreement', 'arithmetic']) {
      const before = results.questions.flatMap((q, i) =>
        q.task === task ? [correctAnswers(results, 'gpt2')[i]] : [],
      );
      expect(others[task]).toBeCloseTo(mean(before), 6);
    }
  });

  it('every model is right about 99% of the time above 80% confidence', () => {
    for (const { bins } of Object.values(results.summary))
      expect(Math.round(bins[4].accuracy! * 100)).toBeGreaterThanOrEqual(99);
  });

  it('quotes the arithmetic interval and the 60 to 80% band correctly', () => {
    const arithmetic = results.questions.flatMap((q, i) => (q.task === 'arithmetic' ? [i] : []));
    expect(mean(arithmetic.map((i) => correctAnswers(results, 'gpt2')[i]))).toBe(0.275);
    const band = results.summary['qwen3-0.6b'].bins[3];
    expect([
      band.count,
      Math.round(band.accuracy! * 100),
      Math.round(band.confidence! * 100),
    ]).toEqual([11, 55, 72]);
  });
});
