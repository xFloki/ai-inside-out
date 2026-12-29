/**
 * The logic of the module test (ModuleTest.svelte), kept free of the DOM so it can be unit-tested:
 * what an answer is, when it counts as given, when it is right, and what the score line says.
 */
import { TEST_PASS_SHARE } from './progress';
import { numberMatches, parseNumber, shuffledOrder, type TestQuestion } from './questions';

/** One question of a module test, with the lesson it comes from. Built by `getModuleQuestions`. */
export interface ModuleQuestion {
  /** Unique in the whole course: "<lessonId>#<question.id>". */
  key: string;
  lessonId: string;
  lessonTitle: string;
  /** Link to the lesson page, base path included. */
  lessonHref: string;
  question: TestQuestion;
}

export type Answer =
  /** The index of the picked option, or null. */
  | { type: 'choice'; picked: number | null }
  /** What the learner typed, as typed. */
  | { type: 'number'; text: string }
  /** `order[row]` is the index (in the question's `items`) of the step shown in that row. */
  | { type: 'order'; order: number[]; moved: boolean };

/** The untouched state of a question. An order question starts in its fixed shuffle. */
export function blankAnswer({ key, question }: ModuleQuestion): Answer {
  if (question.type === 'choice') return { type: 'choice', picked: null };
  if (question.type === 'number') return { type: 'number', text: '' };
  return { type: 'order', order: shuffledOrder(question.items.length, key), moved: false };
}

/**
 * Has the learner given an answer? A number must read as a number, and an order question
 * needs at least one move: its starting order is never the right one.
 */
export function isAnswered(answer: Answer): boolean {
  if (answer.type === 'choice') return answer.picked !== null;
  if (answer.type === 'number') return Number.isFinite(parseNumber(answer.text));
  return answer.moved;
}

/** True when a number field holds text that is not a number (the field then says so). */
export function isUnreadable(answer: Answer): boolean {
  return (
    answer.type === 'number' && answer.text.trim() !== '' && Number.isNaN(parseNumber(answer.text))
  );
}

export function isRight(question: TestQuestion, answer: Answer): boolean {
  if (question.type === 'choice') {
    return answer.type === 'choice' && answer.picked === question.answer;
  }
  if (question.type === 'number') {
    return answer.type === 'number' && numberMatches(question, parseNumber(answer.text));
  }
  return (
    answer.type === 'order' &&
    answer.order.length === question.items.length &&
    answer.order.every((item, row) => item === row)
  );
}

/** A copy of `order` with the entry at `from` moved to `to`. Out-of-range moves change nothing. */
export function moveItem(order: number[], from: number, to: number): number[] {
  const next = [...order];
  if (from === to || from < 0 || to < 0 || from >= next.length || to >= next.length) return next;
  const [item] = next.splice(from, 1);
  next.splice(to, 0, item);
  return next;
}

/** The smallest number of right answers that passes a test of `total` questions. */
export function passMark(total: number): number {
  for (let score = 0; score <= total; score++) {
    if (score / total >= TEST_PASS_SHARE) return score;
  }
  return total;
}

export function hasPassed(score: number, total: number): boolean {
  return total > 0 && score >= passMark(total);
}

/** "70%" */
export const PASS_SHARE_LABEL = `${Math.round(TEST_PASS_SHARE * 100)}%`;

/** The sentence under the score: "7 of 9 right. Passed." */
export function scoreLine(score: number, total: number): string {
  const count = `${score} of ${total} right.`;
  return hasPassed(score, total)
    ? `${count} Passed.`
    : `${count} ${PASS_SHARE_LABEL} passes: review the lessons below and try again.`;
}

/** "3 questions still to answer." */
export function unansweredLine(unanswered: number, total: number): string {
  if (unanswered <= 0) return total === 1 ? 'Answered.' : `All ${total} answered.`;
  return unanswered === 1
    ? '1 question still to answer.'
    : `${unanswered} questions still to answer.`;
}

/** A number as the learner would type it, with a real minus sign: -0.5 -> "−0.5". */
export function showNumber(value: number): string {
  return String(value).replace('-', '\u2212');
}
