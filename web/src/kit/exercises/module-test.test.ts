import { describe, expect, it } from 'vitest';
import {
  blankAnswer,
  hasPassed,
  isAnswered,
  isRight,
  isUnreadable,
  moveItem,
  passMark,
  scoreLine,
  showNumber,
  unansweredLine,
  type Answer,
  type ModuleQuestion,
} from './module-test';
import { testPassed } from './progress';
import type { TestQuestion } from './questions';

const lesson = { lessonId: 'm01_x/l01_y', lessonTitle: 'Y', lessonHref: '/x/y/' };
const choice: TestQuestion = {
  type: 'choice',
  id: 'c',
  question: 'q',
  options: ['a', 'b', 'c'],
  answer: 2,
  explain: 'e',
};
const number: TestQuestion = {
  type: 'number',
  id: 'n',
  question: 'q',
  answer: 0.5,
  tolerance: 0.01,
  explain: 'e',
};
const order: TestQuestion = {
  type: 'order',
  id: 'o',
  question: 'q',
  items: ['one', 'two', 'three', 'four'],
  explain: 'e',
};
const wrap = (question: TestQuestion): ModuleQuestion => ({
  ...lesson,
  key: `${lesson.lessonId}#${question.id}`,
  question,
});

describe('blankAnswer', () => {
  it('starts every type unanswered and wrong', () => {
    for (const question of [choice, number, order]) {
      const answer = blankAnswer(wrap(question));
      expect(answer.type).toBe(question.type);
      expect(isAnswered(answer)).toBe(false);
      expect(isRight(question, answer)).toBe(false);
    }
  });

  it('shuffles an order question the same way every time', () => {
    const a = blankAnswer(wrap(order));
    const b = blankAnswer(wrap(order));
    expect(a).toEqual(b);
    expect(a.type === 'order' && [...a.order].sort()).toEqual([0, 1, 2, 3]);
  });
});

describe('isAnswered and isRight', () => {
  it('choice: answered once an option is picked, right when it is the answer', () => {
    expect(isAnswered({ type: 'choice', picked: 0 })).toBe(true);
    expect(isRight(choice, { type: 'choice', picked: 0 })).toBe(false);
    expect(isRight(choice, { type: 'choice', picked: 2 })).toBe(true);
  });

  it('number: answered once the text reads as a number, right inside the tolerance', () => {
    const typed = (text: string): Answer => ({ type: 'number', text });
    expect(isAnswered(typed(''))).toBe(false);
    expect(isAnswered(typed('  '))).toBe(false);
    expect(isAnswered(typed('half'))).toBe(false);
    expect(isAnswered(typed('0,5'))).toBe(true);
    expect(isRight(number, typed('0,5'))).toBe(true);
    expect(isRight(number, typed(' 0.505 '))).toBe(true);
    expect(isRight(number, typed('\u22120.5'))).toBe(false);
    expect(isRight(number, typed('half'))).toBe(false);
  });

  it('number: says when the text cannot be read', () => {
    expect(isUnreadable({ type: 'number', text: '' })).toBe(false);
    expect(isUnreadable({ type: 'number', text: ' ' })).toBe(false);
    expect(isUnreadable({ type: 'number', text: '0.5' })).toBe(false);
    expect(isUnreadable({ type: 'number', text: 'half' })).toBe(true);
    expect(isUnreadable({ type: 'choice', picked: null })).toBe(false);
  });

  it('order: answered after a move, right when every step is in its place', () => {
    expect(isAnswered({ type: 'order', order: [1, 0, 2, 3], moved: false })).toBe(false);
    expect(isAnswered({ type: 'order', order: [1, 0, 2, 3], moved: true })).toBe(true);
    expect(isRight(order, { type: 'order', order: [1, 0, 2, 3], moved: true })).toBe(false);
    expect(isRight(order, { type: 'order', order: [0, 1, 2, 3], moved: true })).toBe(true);
    expect(isRight(order, { type: 'order', order: [0, 1, 2], moved: true })).toBe(false);
  });

  it('never accepts an answer of another type', () => {
    expect(isRight(choice, { type: 'number', text: '2' })).toBe(false);
    expect(isRight(number, { type: 'choice', picked: 0 })).toBe(false);
    expect(isRight(order, { type: 'choice', picked: 0 })).toBe(false);
  });
});

describe('moveItem', () => {
  it('moves one entry and keeps the rest in order', () => {
    expect(moveItem([3, 1, 0, 2], 0, 1)).toEqual([1, 3, 0, 2]);
    expect(moveItem([3, 1, 0, 2], 3, 2)).toEqual([3, 1, 2, 0]);
    expect(moveItem([3, 1, 0, 2], 0, 3)).toEqual([1, 0, 2, 3]);
  });

  it('returns a copy and ignores moves off the list', () => {
    const before = [2, 0, 1];
    expect(moveItem(before, 0, -1)).toEqual(before);
    expect(moveItem(before, 2, 3)).toEqual(before);
    expect(moveItem(before, 1, 1)).toEqual(before);
    expect(moveItem(before, 0, 1)).not.toBe(before);
    expect(before).toEqual([2, 0, 1]);
  });
});

describe('passing', () => {
  it('passMark is the smallest score at 70% or more', () => {
    expect(passMark(1)).toBe(1);
    expect(passMark(3)).toBe(3);
    expect(passMark(4)).toBe(3);
    expect(passMark(9)).toBe(7);
    expect(passMark(10)).toBe(7);
    expect(passMark(20)).toBe(14);
  });

  it('agrees with the saved-progress rule for every score', () => {
    for (let total = 1; total <= 40; total++) {
      for (let score = 0; score <= total; score++) {
        expect(hasPassed(score, total), `${score}/${total}`).toBe(
          testPassed({ best: score, total, at: '' }),
        );
      }
    }
    expect(hasPassed(0, 0)).toBe(false);
  });
});

describe('the words', () => {
  it('scoreLine', () => {
    expect(scoreLine(7, 9)).toBe('7 of 9 right. Passed.');
    expect(scoreLine(5, 9)).toBe(
      '5 of 9 right. 70% passes: review the lessons below and try again.',
    );
  });

  it('unansweredLine', () => {
    expect(unansweredLine(3, 9)).toBe('3 questions still to answer.');
    expect(unansweredLine(1, 9)).toBe('1 question still to answer.');
    expect(unansweredLine(0, 9)).toBe('All 9 answered.');
    expect(unansweredLine(0, 1)).toBe('Answered.');
  });

  it('showNumber prints a real minus sign', () => {
    expect(showNumber(0.5)).toBe('0.5');
    expect(showNumber(-2)).toBe('\u22122');
  });
});
