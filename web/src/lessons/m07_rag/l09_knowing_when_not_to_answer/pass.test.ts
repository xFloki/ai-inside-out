import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { LESSON, bill, errorRate, showTop, surestFirst, type Item, type Results } from './pass';

const read = <T>(name: string) =>
  JSON.parse(readFileSync(`public/data/${LESSON}/${name}.json`, 'utf8')).data as T;
const { items } = read<{ items: Item[] }>('items');
const results = read<Results>('results');

describe('answer or pass', () => {
  it('counts the wrong answers as Python does', () => {
    for (const { score, n, wrong } of results.reference)
      expect(showTop(surestFirst(items, score), n, items.length).wrong, `${score} ${n}`).toBe(
        wrong,
      );
  });

  it('gives the bill of the system that always answers', () => {
    const ranked = surestFirst(items, 'check');
    const all = showTop(ranked, ranked.length, items.length);
    expect(errorRate(all)).toBeCloseTo(results.ways.must_answer.error_rate, 4);
    expect(bill(all, 10)).toBeCloseTo(results.ways.must_answer.bill, 2);
  });

  it('charges 100 for passing every question on, whatever a wrong answer costs', () => {
    expect(bill(showTop([], 0, 120), 30)).toBe(100);
  });

  it('lets only the second look reach the goal of the piece', () => {
    const best = (name: 'similarity' | 'token' | 'check') => {
      const ranked = surestFirst(items, name);
      return Math.max(
        ...ranked.map((_, i) => {
          const o = showTop(ranked, i + 1, items.length);
          return o.wrong <= 3 ? o.right : 0;
        }),
      );
    };
    expect(best('check')).toBeGreaterThanOrEqual(60);
    expect(Math.max(best('similarity'), best('token'))).toBeLessThan(45);
  });
});
