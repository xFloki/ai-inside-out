import { describe, expect, it } from 'vitest';
import { findLesson } from '@/data/curriculum';
import { defineQuestions, numberMatches, type NumberQuestion } from '@kit/exercises/questions';
import { fundamentals } from './fundamentals';
import { finalTests } from './list';
import runs from './runs.json';
import { think } from './think';
import { MIN_WORDS, canCompare, parseThink } from './think-store';
import { training } from './training';
import type { FinalQuestion } from './types';

const tests: Record<string, FinalQuestion[]> = { fundamentals, training };

describe.each(Object.entries(tests))('%s', (name, questions) => {
  it('is valid, and every question names a real lesson', () => {
    expect(defineQuestions(questions)).toHaveLength(questions.length);
    for (const q of questions) expect(findLesson(q.lesson), q.id).toBeDefined();
  });

  it('is announced with the right number of questions', () => {
    const entry = finalTests.find((test) => test.id === `final/${name}`);
    expect(entry?.note).toMatch(new RegExp(`^${questions.length} questions`));
  });

  it('spreads the right option over A to D, and not always as the longest text', () => {
    const choices = questions.filter((q) => q.type === 'choice');
    for (const letter of [0, 1, 2, 3]) {
      expect(choices.filter((q) => q.answer === letter).length).toBeGreaterThanOrEqual(2);
    }
    const longest = choices.filter((q) =>
      q.options.every((o, i) => i === q.answer || o.length < q.options[q.answer].length),
    );
    expect(longest.length / choices.length).toBeLessThan(0.65);
  });
});

describe('the numbers', () => {
  const accepts = (questions: FinalQuestion[], id: string, value: number) =>
    numberMatches(questions.find((q) => q.id === id) as NumberQuestion, value);

  it.each([
    [fundamentals, 'ten-times-longer', (1 * 10 + 2 * 20) / (Math.hypot(1, 2) * Math.hypot(10, 20))],
    [fundamentals, 'mix-the-values', 0.7 * 10 + 0.2 * 0 + 0.1 * -10],
    [fundamentals, 'embedding-table', (50_000 * 512) / 1e6],
    [fundamentals, 'fewer-adapters', 6 * 9 - (6 + 9)],
    [training, 'how-many-epochs', (10_000 * 64 * 256) / 40e6],
    [training, 'how-many-epochs', 4],
    [training, 'adam-memory', (1e9 * 4 * 4) / 1e9],
    [training, 'two-tokenizers', 3.2 / 4],
  ])('%#: %s', (questions, id, value) => {
    expect(accepts(questions, id, value)).toBe(true);
  });

  it('of the cheater detector', () => {
    const caught = 0.9 * 1_000;
    const innocent = 0.02 * 99_000;
    expect(caught + innocent).toBeCloseTo(2_880);
    expect(caught / (caught + innocent)).toBeCloseTo(0.31, 2);
    expect((caught + 99_000 - innocent) / 100_000).toBeCloseTo(0.98, 2);
    expect(0.005 * 99_000).toBeCloseTo(495);
  });

  it('of the two prompts', () => {
    expect((1_000_000 * (30 / 1_000)) / 60).toBe(500);
  });

  it('of the laptop', () => {
    const perToken = 32 * 2_048 * 2;
    expect(perToken).toBe(131_072);
    expect((8_000 * perToken) / 1e9).toBeCloseTo(1.05, 2);
    expect(2e9 / perToken).toBeCloseTo(15_259, 0);
    expect(100 / ((8e9 * 0.5) / 1e9)).toBe(25);
  });
});

describe('the runs', () => {
  it('each shown run exists, and the healthy one is not a question', () => {
    const shown = training.flatMap((q) => (q.run ? [q.run] : []));
    expect(new Set(shown).size).toBe(6);
    for (const name of [...shown, 'healthy' as const])
      expect(runs.runs[name].step).toHaveLength(61);
    expect(shown).not.toContain('healthy');
  });
});

describe('think', () => {
  it('has unique ids, real lessons, three hints and enough to compare with', () => {
    expect(new Set(think.map((p) => p.id)).size).toBe(think.length);
    expect(finalTests.at(-1)?.note).toMatch(new RegExp(`^${think.length} problems`));
    for (const p of think) {
      expect(p.id).toMatch(/^[a-z0-9]+(-[a-z0-9]+)*$/);
      expect(p.hints).toHaveLength(3);
      expect(p.points.length).toBeGreaterThanOrEqual(5);
      for (const id of p.lessons) expect(findLesson(id), id).toBeDefined();
    }
  });

  it('opens the worked answer after an honest try, or after every hint', () => {
    expect(canCompare('', 2, 3)).toBe(false);
    expect(canCompare('', 3, 3)).toBe(true);
    expect(canCompare('word '.repeat(MIN_WORDS - 1), 0, 3)).toBe(false);
    expect(canCompare('word '.repeat(MIN_WORDS), 0, 3)).toBe(true);
  });

  it('survives anything in storage', () => {
    for (const raw of [null, '', '{', '[]', '3', '{"text":[],"done":{},"ticks":{"a":3}}']) {
      expect(parseThink(raw)).toEqual({ text: {}, ticks: {}, hints: {}, done: [] });
    }
    expect(
      parseThink(
        '{"text":{"a":"hi","b":2},"ticks":{"a":[0,0,-1,"x"]},"hints":{"a":2},"done":["a",1]}',
      ),
    ).toEqual({ text: { a: 'hi' }, ticks: { a: [0] }, hints: { a: 2 }, done: ['a'] });
  });
});
