import { describe, expect, it } from 'vitest';
import {
  defineQuestions,
  numberMatches,
  parseNumber,
  shuffledOrder,
  type TestQuestion,
} from './questions';

const choice: TestQuestion = {
  type: 'choice',
  id: 'sign',
  question: 'Which way does `w` move?',
  options: ['Up', 'Down'],
  answer: 1,
  explain: 'The update subtracts the gradient.',
};
const number: TestQuestion = {
  type: 'number',
  id: 'one-step',
  question: 'What is `b` after one step?',
  answer: 0.5,
  tolerance: 0.01,
  explain: 'b = 0 - 0.25 * -2.',
};
const order: TestQuestion = {
  type: 'order',
  id: 'loop',
  question: 'Put the steps in order.',
  items: ['Predict', 'Measure', 'Update'],
  explain: 'Each step needs the one before it.',
};

describe('defineQuestions', () => {
  it('returns valid questions unchanged', () => {
    const questions = [choice, number, order];
    expect(defineQuestions(questions)).toBe(questions);
    expect(defineQuestions([])).toEqual([]);
  });

  it('rejects an id that is not lowercase letters, digits and dashes', () => {
    for (const id of ['Sign', 'one_step', 'a b', '', '-a', 'a-', 'a--b', 'é']) {
      expect(() => defineQuestions([{ ...choice, id }]), id).toThrow(/id must be lowercase/);
    }
  });

  it('rejects an id used twice, and names the question', () => {
    expect(() => defineQuestions([choice, { ...number, id: 'sign' }])).toThrow(
      /question "sign": the id is used twice/,
    );
  });

  it('rejects an empty question or explanation', () => {
    expect(() => defineQuestions([{ ...choice, question: '  ' }])).toThrow(/required/);
    expect(() => defineQuestions([{ ...order, explain: '' }])).toThrow(/required/);
  });

  it('rejects a choice with fewer than two options or an answer that is not an index', () => {
    expect(() => defineQuestions([{ ...choice, options: ['Only'], answer: 0 }])).toThrow(
      /at least two options/,
    );
    for (const answer of [-1, 2, 0.5, Number.NaN]) {
      expect(() => defineQuestions([{ ...choice, answer }]), String(answer)).toThrow(
        /not an index of options/,
      );
    }
  });

  it('rejects a number question without a finite answer or with a bad tolerance', () => {
    for (const answer of [Number.NaN, Number.POSITIVE_INFINITY]) {
      expect(() => defineQuestions([{ ...number, answer }])).toThrow(/answer must be a number/);
    }
    for (const tolerance of [-0.1, Number.NaN]) {
      expect(() => defineQuestions([{ ...number, tolerance }])).toThrow(/tolerance must be zero/);
    }
    expect(() => defineQuestions([{ ...number, tolerance: 0 }])).not.toThrow();
  });

  it('rejects an order question with fewer than three items or a repeated item', () => {
    expect(() => defineQuestions([{ ...order, items: ['a', 'b'] }])).toThrow(/three items/);
    expect(() => defineQuestions([{ ...order, items: ['a', 'b', 'a'] }])).toThrow(/same text/);
  });

  it('rejects a type it does not know', () => {
    const odd = { ...choice, type: 'essay' } as unknown as TestQuestion;
    expect(() => defineQuestions([odd])).toThrow(/unknown type/);
  });
});

describe('numberMatches', () => {
  it('is exact, up to float noise, without a tolerance', () => {
    expect(numberMatches({ answer: 0.3 }, 0.1 + 0.2)).toBe(true);
    expect(numberMatches({ answer: 2 }, 2)).toBe(true);
    expect(numberMatches({ answer: 2 }, 2.0000004)).toBe(true);
    expect(numberMatches({ answer: 2 }, 2.001)).toBe(false);
    expect(numberMatches({ answer: 0.5 }, -0.5)).toBe(false);
  });

  it('accepts values up to the tolerance away, on both sides', () => {
    const q = { answer: 1.13, tolerance: 0.01 };
    expect(numberMatches(q, 1.13)).toBe(true);
    expect(numberMatches(q, 1.1333)).toBe(true);
    expect(numberMatches(q, 1.14)).toBe(true);
    expect(numberMatches(q, 1.12)).toBe(true);
    expect(numberMatches(q, 1.15)).toBe(false);
    expect(numberMatches(q, 1.11)).toBe(false);
  });

  it('never accepts something that is not a finite number', () => {
    expect(numberMatches({ answer: 0, tolerance: 1 }, Number.NaN)).toBe(false);
    expect(numberMatches({ answer: 0, tolerance: 1 }, Number.POSITIVE_INFINITY)).toBe(false);
  });
});

describe('parseNumber', () => {
  it('reads what learners type', () => {
    expect(parseNumber('0.5')).toBe(0.5);
    expect(parseNumber('0,5')).toBe(0.5);
    expect(parseNumber(' 1.2 ')).toBe(1.2);
    expect(parseNumber('\u22123')).toBe(-3);
    expect(parseNumber('-3')).toBe(-3);
    expect(parseNumber('+4')).toBe(4);
    expect(parseNumber('1e-3')).toBe(0.001);
    expect(parseNumber('2E3')).toBe(2000);
    expect(parseNumber('.5')).toBe(0.5);
    expect(parseNumber('5.')).toBe(5);
    expect(parseNumber('1 000')).toBe(1000);
    expect(parseNumber('- 2')).toBe(-2);
  });

  it('returns NaN for anything that is not one plain number', () => {
    for (const text of [
      '',
      '   ',
      'abc',
      '1.2.3',
      '1,2,3',
      '.',
      '-',
      '1/3',
      '0x10',
      'Infinity',
      'NaN',
      '12%',
      '5 tokens',
      '1e',
    ]) {
      expect(parseNumber(text), JSON.stringify(text)).toBeNaN();
    }
  });
});

describe('shuffledOrder', () => {
  const seeds = ['a', 'b', 'm01_learning_from_data/l01_linear_regression#loop', '', 'x'.repeat(40)];

  it('is a permutation of 0…n-1', () => {
    for (const seed of seeds) {
      for (let n = 0; n <= 9; n++) {
        const order = shuffledOrder(n, seed);
        expect([...order].sort((a, b) => a - b)).toEqual(Array.from({ length: n }, (_, i) => i));
      }
    }
  });

  it('gives the same order for the same seed', () => {
    for (const seed of seeds) {
      expect(shuffledOrder(6, seed)).toEqual(shuffledOrder(6, seed));
    }
  });

  it('is never the identity when there is more than one item', () => {
    for (let s = 0; s < 500; s++) {
      for (let n = 2; n <= 5; n++) {
        const order = shuffledOrder(n, `seed-${s}`);
        expect(
          order.some((v, i) => v !== i),
          `n=${n}, seed-${s}`,
        ).toBe(true);
      }
    }
  });

  it('handles the trivial sizes', () => {
    expect(shuffledOrder(0, 'a')).toEqual([]);
    expect(shuffledOrder(1, 'a')).toEqual([0]);
    expect(shuffledOrder(2, 'a')).toEqual([1, 0]);
  });

  it('depends on the seed', () => {
    const orders = new Set(
      Array.from({ length: 50 }, (_, s) => shuffledOrder(5, `seed-${s}`).join('')),
    );
    expect(orders.size).toBeGreaterThan(10);
  });
});
