import { describe, expect, it } from 'vitest';
import { check, start } from './exported';
import { CodeError, compileReward } from './reward-code';

const { prices } = start;
const replies = check.updates.flatMap((u) => u.replies).slice(0, 12);

describe('one line of Python', () => {
  it.each(check.lines)('$code gives what Python gives', ({ code, values }) => {
    const reward = compileReward(code, prices);
    replies.forEach((r, i) =>
      expect(reward(r.words, r.finished, r.customer)).toBeCloseTo(values[i], 5),
    );
  });

  it.each<[string, RegExp, string[]?]>([
    ['gold in words', /put it in quotes/],
    ['words.count("gold"', /expected \)/],
    ['len(words) = 3', /use ==/],
    ['words[0]', /does not exist/, []],
    ['customer', /gives a text/],
    ['words', /gives a list/],
    ['1 / 0', /zero/],
    ['', /too early/],
    ['fetch("x")', /no function fetch/],
    ['constructor("x")', /no function constructor/],
    ['words.constructor("x")', /no \.constructor/],
    ['PRICES["bow"]', /no "bow"/],
    ['"gold in words', /closing quote/],
    ['len(words) len(words)', /did not expect/],
    ['10 ** 999', /too large/],
    ['len()', /something inside/],
  ])('%s says what is wrong', (code, message, words = ['the', 'sword']) => {
    const run = () => compileReward(code, prices)(words, true, 'sword');
    expect(run).toThrow(CodeError);
    expect(run).toThrow(message);
  });

  it('accepts a leading return', () => {
    expect(compileReward('return len(words)', prices)(['a'], true, 'sword')).toBe(1);
  });
});
