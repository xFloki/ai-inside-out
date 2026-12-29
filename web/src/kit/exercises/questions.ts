/**
 * Questions for the test at the end of a module.
 *
 * Each lesson may add a file `web/src/lessons/<module>/<lesson>/questions.ts`:
 *
 *   import { defineQuestions } from '@kit/exercises/questions';
 *
 *   export default defineQuestions([
 *     {
 *       type: 'choice',
 *       id: 'halve-the-rate',
 *       question: 'You halve the learning rate. What happens to the size of each step?',
 *       options: ['It halves', 'It doubles', 'It stays the same'],
 *       answer: 0,
 *       explain: 'A step is `learning_rate * gradient`, so half the rate means half the step.',
 *     },
 *     { type: 'number', id: 'one-step', question: '…', answer: 1.13, tolerance: 0.01, explain: '…' },
 *     { type: 'order', id: 'training-loop', question: '…', items: ['Predict', 'Measure the loss', 'Compute the gradient', 'Update'], explain: '…' },
 *   ]);
 *
 * The module test page (`/<module>/test/`) gathers these files from every published lesson
 * of the module. Write two or three per lesson, and make them different from the quizzes
 * inside the lesson: the test checks that the idea transfers, not that the page was memorized.
 * `backticks` become inline code; nothing else is interpreted.
 */

interface QuestionBase {
  /** Unique inside the lesson. Lowercase letters, digits and dashes. */
  id: string;
  question: string;
  /** Shown after the test is checked: why the answer is what it is. */
  explain: string;
}

export interface ChoiceQuestion extends QuestionBase {
  type: 'choice';
  options: string[];
  /** Index of the right option, from 0. */
  answer: number;
}

export interface NumberQuestion extends QuestionBase {
  type: 'number';
  answer: number;
  /** Accepted distance from `answer`. Default 0 (exact, after rounding to 6 decimals). */
  tolerance?: number;
  /** Shown after the input, e.g. "tokens". */
  unit?: string;
}

export interface OrderQuestion extends QuestionBase {
  type: 'order';
  /** The steps in the correct order. The page shuffles them. */
  items: string[];
}

export type TestQuestion = ChoiceQuestion | NumberQuestion | OrderQuestion;

/** Validates at build time, so a broken question fails the build and not the learner. */
export function defineQuestions(questions: TestQuestion[]): TestQuestion[] {
  const seen = new Set<string>();
  for (const q of questions) {
    const where = `questions.ts, question "${q.id}"`;
    if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(q.id)) {
      throw new Error(`${where}: the id must be lowercase letters, digits and dashes.`);
    }
    if (seen.has(q.id)) throw new Error(`${where}: the id is used twice.`);
    seen.add(q.id);
    if (!q.question.trim() || !q.explain.trim()) {
      throw new Error(`${where}: "question" and "explain" are both required.`);
    }
    if (q.type === 'choice') {
      if (q.options.length < 2) throw new Error(`${where}: give at least two options.`);
      if (!Number.isInteger(q.answer) || q.answer < 0 || q.answer >= q.options.length) {
        throw new Error(`${where}: answer ${q.answer} is not an index of options.`);
      }
    } else if (q.type === 'number') {
      if (!Number.isFinite(q.answer)) throw new Error(`${where}: answer must be a number.`);
      if (q.tolerance !== undefined && !(q.tolerance >= 0)) {
        throw new Error(`${where}: tolerance must be zero or more.`);
      }
    } else if (q.type === 'order') {
      if (q.items.length < 3)
        throw new Error(`${where}: an order question needs three items or more.`);
      if (new Set(q.items).size !== q.items.length) {
        throw new Error(`${where}: two items have the same text.`);
      }
    } else {
      throw new Error(`${where}: unknown type.`);
    }
  }
  return questions;
}

/** Is `value` an accepted answer to a number question? */
export function numberMatches(
  q: Pick<NumberQuestion, 'answer' | 'tolerance'>,
  value: number,
): boolean {
  if (!Number.isFinite(value)) return false;
  return Math.abs(value - q.answer) <= (q.tolerance ?? 0) + 1e-6;
}

/** Reads what a learner typed as a number: accepts "0,5", " 1.2 ", "−3" and "1e-3". */
export function parseNumber(text: string): number {
  const cleaned = text
    .trim()
    .replace(/\u2212/g, '-')
    .replace(/\s+/g, '')
    .replace(',', '.');
  if (cleaned === '' || !/^[-+]?(\d+\.?\d*|\.\d+)(e[-+]?\d+)?$/i.test(cleaned)) return Number.NaN;
  return Number(cleaned);
}

/**
 * A fixed shuffle of 0…n-1 that depends only on `seed` and is never the identity,
 * so an order exercise looks the same on every visit and is never already solved.
 */
export function shuffledOrder(n: number, seed: string): number[] {
  let h = 2166136261;
  for (let i = 0; i < seed.length; i++) {
    h ^= seed.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  const next = () => {
    h = (h + 0x6d2b79f5) | 0;
    let t = Math.imul(h ^ (h >>> 15), 1 | h);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  const order = Array.from({ length: n }, (_, i) => i);
  for (let i = n - 1; i > 0; i--) {
    const j = Math.floor(next() * (i + 1));
    [order[i], order[j]] = [order[j], order[i]];
  }
  if (n > 1 && order.every((v, i) => v === i)) order.push(order.shift()!);
  return order;
}
