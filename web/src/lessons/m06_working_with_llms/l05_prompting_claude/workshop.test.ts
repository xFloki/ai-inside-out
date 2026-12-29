import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import {
  allPassed,
  blocksOf,
  plainText,
  problemsLeft,
  REASONS,
  titleOf,
  whyFailed,
  type CheckData,
  type Workshop,
} from './workshop';

const load = <T>(name: string): T => {
  const file = JSON.parse(
    readFileSync(`public/data/m06_working_with_llms/l05_prompting_claude/${name}.json`, 'utf8'),
  );
  return (file.data ?? file) as T;
};
const workshop = load<Workshop>('workshop');
const checks = load<CheckData>('checks');

describe('workshop', () => {
  it('builds the same text as request.py', () => {
    for (const sample of workshop.samples) {
      expect(plainText(workshop, new Set(sample.fixes))).toBe(sample.text);
    }
  });

  it('counts the same problems as lint.py', () => {
    for (const sample of workshop.samples) {
      const left = problemsLeft(workshop, new Set(sample.fixes)).map((fix) => fix.id);
      expect(left).toEqual(sample.found);
    }
  });

  it('explains every repair, and shows each one in the request', () => {
    const spans = blocksOf(workshop, new Set(['examples'])).flatMap((b) => b.spans);
    for (const { id } of workshop.fixes) {
      expect(REASONS[id]).toBeTruthy();
      expect(titleOf(id)).not.toBe(id);
      expect(spans.some((span) => span.fix === id)).toBe(true);
    }
  });
});

describe('checks', () => {
  it('gives one reason for every failed check', () => {
    for (const c of checks.cases) {
      for (const graded of [c.before, c.after]) {
        const why = whyFailed(c, graded, checks.checks);
        expect(why).toHaveLength(graded.passed.filter((ok) => !ok).length);
        expect(why.length === 0).toBe(allPassed(graded));
      }
    }
  });
});
