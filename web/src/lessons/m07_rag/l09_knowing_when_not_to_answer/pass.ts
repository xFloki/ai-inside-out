/** The TypeScript twin of answer_or_pass.py. pass.test.ts checks it against numbers from Python. */

export const LESSON = 'm07_rag/l09_knowing_when_not_to_answer';

export type ScoreName = 'similarity' | 'token' | 'check';
export type Verdict = 'right' | 'wrong' | 'declined';

export interface Item {
  id: string;
  question: string;
  /** What the handbook says. Null when it does not say. */
  answer: string | null;
  /** The sentence with the answer is in the excerpts the model read. */
  found: boolean;
  said: string;
  verdict: Verdict;
  score: Record<ScoreName, number>;
}
export interface Way {
  right: number;
  wrong: number;
  passed: number;
  coverage: number;
  error_rate: number;
  bill: number;
}
export interface Results {
  ways: { must_answer: Way; may_decline: Way };
  scores: Record<ScoreName, { ranking: number; promised: number; paid: number }>;
  reference: { score: ScoreName; n: number; wrong: number }[];
}

export const SCORES: { value: ScoreName; label: string }[] = [
  { value: 'similarity', label: 'Search similarity' },
  { value: 'token', label: 'Word probability' },
  { value: 'check', label: 'Second look' },
];

/** The answers, surest first. Questions the model declined by itself are left out. */
export function surestFirst(items: Item[], name: ScoreName): Item[] {
  return items
    .filter((item) => item.verdict !== 'declined')
    .sort((a, b) => b.score[name] - a.score[name]);
}

export interface Outcome {
  right: number;
  wrong: number;
  passed: number;
}

/** Show the `n` surest answers and pass on the rest of the `total` questions. */
export function showTop(ranked: Item[], n: number, total: number): Outcome {
  const wrong = ranked.slice(0, n).filter((item) => item.verdict === 'wrong').length;
  return { right: n - wrong, wrong, passed: total - n };
}

export const coverage = (o: Outcome) => (o.right + o.wrong) / (o.right + o.wrong + o.passed);
/** NaN when nothing is answered. */
export const errorRate = (o: Outcome) => o.wrong / (o.right + o.wrong);

/** Per 100 questions. Passing a question on costs 1, so passing them all on costs 100. */
export const bill = (o: Outcome, priceWrong: number) =>
  (100 * (o.wrong * priceWrong + o.passed)) / (o.right + o.wrong + o.passed);
