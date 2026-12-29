// Runs the exercise in real Python, and measures what its texts claim.
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import { loadPyodide } from 'pyodide';
import { beforeAll, describe, expect, it } from 'vitest';
import type { DrawResult, RunRequest, RunResult } from '../python/python';
import { explainError, tellFrame } from '../teacher';
import { makeSample, SAMPLE, CATEGORIES } from './sample';
import { GIVEN, EXAMPLES, statement } from './statement';

const { steps } = statement;
let run: (request: RunRequest) => RunResult;
let draw: (request: unknown) => DrawResult;
beforeAll(async () => {
  const python = await loadPyodide();
  const harness = fileURLToPath(new URL('../python/harness.py', import.meta.url));
  python.runPython(fs.readFileSync(harness, 'utf8'));
  run = (r) => JSON.parse(python.globals.get('run')(JSON.stringify(r)));
  draw = (r) => JSON.parse(python.globals.get('draw')(JSON.stringify(r)));
}, 60_000);

function attempt(id: string, code: string) {
  const i = steps.findIndex((s) => s.id === id);
  const step = steps[i];
  const result = run({
    given: GIVEN,
    pieces: [...steps.slice(0, i).map((s) => [s.id, s.solution] as [string, string]), [id, code]],
    data: step.data,
    calls: step.calls,
    watch: step.watch,
    spy: step.spy,
  });
  const verdict = result.error
    ? { right: false, say: explainError(result.error, code, id) }
    : step.check(result, code);
  return { result, ...verdict };
}
const swap = (id: string, from: string, to: string) => {
  const { solution } = steps.find((s) => s.id === id)!;
  if (!solution.includes(from)) throw new Error(`step ${id} has no "${from}"`);
  return solution.replace(from, to);
};

describe('the exercise', () => {
  it('accepts every solution and no starter', () => {
    for (const s of steps) {
      expect(attempt(s.id, s.solution), s.id).toMatchObject({ right: true });
      expect(attempt(s.id, s.starter), s.id).toMatchObject({ right: false });
    }
  });

  it('accepts other ways to write the same thing', () => {
    const others: [string, string][] = [
      ['1', 'def words(text):\n    return [w for w in text.lower().split() if w.isalpha()]\n'],
      ['1', swap('1', 'word.isalpha()', 'not any(c in "0123456789" for c in word)')],
      [
        '2',
        swap(
          '2',
          'seen[word] = seen.get(word, 0) + 1',
          'if word not in seen:\n                seen[word] = 0\n            seen[word] += 1',
        ),
      ],
      ['3', swap('3', 'chance = chance * share', 'chance *= share')],
      ['4', swap('4', 'max(scores, key=scores.get)', 'max(scores, key=lambda c: scores[c])')],
      [
        '5',
        'def next_question(lines, counts):\n    return min(lines, key=lambda l: guess(l, counts)[1])\n',
      ],
    ];
    for (const [id, code] of others) expect(attempt(id, code), code).toMatchObject({ right: true });
  });

  const mistakes: [string, string, string, RegExp][] = [
    ['1', 'word.isalpha()', 'not word.isdigit()', /`3b` is still there/],
    ['2', 'seen.get(word, 0)', 'seen.get(word)', /gives `None`/],
    ['2', 'seen[word] =', 'counts[word] =', /belongs to one category/],
    ['3', ') / (', ') // (', /drops everything after the point/],
    [
      '3',
      '        chance = chance * share',
      '        if n > 0:\n            chance = chance * share',
      /never seen/,
    ],
    ['4', 'return best, sure', 'return sure, best', /swapped/],
    ['4', 'key=scores.get', 'key=scores', /Did you mean its `.get`/],
    ['5', 'return pick', 'return line', /give back `pick`/],
    ['5', '            lowest = sure', '        lowest = sure', /only with the one before/],
    ['5', 'best, sure = guess', 'sure = guess', /a list or a pair/],
    ['4', 'sum(scores.values())', 'sum(scores.values()) // 0.001 / 1000', /and yours gives/],
    [
      '4',
      'scores[best] / sum(scores.values())',
      'round(scores[best] / sum(scores.values()), 2)',
      /is rounded/,
    ],
    ['1', '.lower()', '', /count as two words/],
    ['1', '        if word.isalpha():\n            kept', '        kept', /4471/],
    ['1', '    return kept', '        return kept', /first turn/],
    ['1', '    return kept\n', '', /gives nothing back/],
    ['1', 'if word', 'if not word', /opposite/],
    ['1', '.isalpha()', '.isAlpha()', /no such part/],
    ['2', 'seen.get(word, 0) + 1', '1', /should be 2/],
    ['2', 'seen.get(word, 0) + 1', 'seen.get(word, 0)', /add 1/],
    ['2', 'seen[word] = seen.get(word, 0) + 1', 'seen[word] += 1', /nothing under/],
    ['2', 'seen[word] = seen.get(word, 0) + 1', 'seen[word]++', /`i \+= 1`/],
    ['2', '    return counts', '        return counts', /first line only/],
    ['2', '    return counts\n', '', /dictionary `counts` back|None/],
    ['3', ' + 1', '', /park/],
    ['3', '(n + 1) / (total + 30)', 'n / total', /plain share/],
    ['3', '(total + 30)', 'total', /top is right/],
    ['3', '(total + 30)', 'total + 30', /`total \+ 30` in brackets/],
    ['3', '(n + 1)', 'n + 1', /divides the 1 first/],
    ['3', '(n + 1) / (total + 30)', 'n + 1 / total + 30', /Both sums/],
    ['3', ' / (total + 30)', '', /multiply counts/],
    ['3', '    return chance', '        return chance', /first word/],
    ['3', '    return chance\n', '', /no number/],
    ['3', 'seen.get(word, 0)', 'seen[word]', /stops with an error at `park`/],
    ['4', ', key=scores.get', '', /alphabet/],
    ['4', 'max(scores, key=scores.get)', 'max(scores.values())', /highest score, a number|nothing/],
    ['4', 'max(', 'min(', /worst/],
    ['4', ' / sum(scores.values())', '', /bare score/],
    ['4', 'sum(scores.values())', 'len(scores)', /number of categories/],
    ['4', 'scores[best] / sum(scores.values())', '0', /still 0/],
    ['4', 'return best, sure', 'return best', /two things back/],
    ['5', 'sure < lowest', 'sure > lowest', /first line/],
    ['5', '            lowest = sure\n', '', /`lowest` never changes/],
    ['5', '\n    return pick', '\n        return pick', /first line/],
    ['5', '    return pick\n', '', /nothing back/],
    ['5', 'lowest = 1\n', 'lowest = 0\n', /first line/],
  ];
  it.each(mistakes)('step %s: "%s" → "%s"', (id, from, to, says) => {
    const { right, say } = attempt(id, swap(id, from, to));
    expect(say).toMatch(says);
    expect(right).toBe(false);
  });

  it('spots the most sure line in place of the least sure one', () => {
    const code = swap('5', 'sure < lowest', 'sure > lowest').replace('lowest = 1', 'lowest = 0');
    expect(attempt('5', code).say).toMatch(/most sure/);
  });

  it('tells each line with its values', () => {
    const told = attempt('2', steps[1].solution).result.frames.map(tellFrame);
    expect(told).toContain(
      "Takes the next one: `text` is 'CAFE LUNA' and `category` is 'Eating out'.",
    );
    expect(told).toContain("Takes the next one: `word` is 'cafe'.");
  });
});

describe('what the texts claim', () => {
  type Pair = [text: string, category: string];
  /** Right lines after each number of answers. A line the person answered counts as right. */
  function rightAfter(lines: Pair[], asks: boolean, answers: number[]) {
    const known = [lines[0]];
    const rest = lines.slice(1);
    const out: number[] = [];
    let sure = { above: 0, right: 0 };
    while (known.length <= Math.max(...answers)) {
      if (answers.includes(known.length)) {
        const got = draw({ ask: { s: ['sort_all', [[known, rest.map((l) => l[0])]]] } });
        const guesses = got.s[0] as [string, number][];
        out.push(known.length + guesses.filter(([c], i) => c === rest[i][1]).length);
        const above = guesses.filter(([, s]) => s >= 0.5);
        sure = {
          above: above.length,
          right: guesses.filter(([c, s], i) => s >= 0.5 && c === rest[i][1]).length,
        };
      }
      const pick = asks
        ? draw({ ask: { p: ['ask_next', [[known, rest.map((l) => l[0])]]] } }).p[0]
        : rest[0][0];
      known.push(
        ...rest.splice(
          rest.findIndex((l) => l[0] === pick),
          1,
        ),
      );
    }
    return { out, sure };
  }
  const mean = (all: number[]) => all.reduce((a, b) => a + b, 0) / all.length;

  it('asking beats sorting from the top after 25 answers, on ten made-up statements', () => {
    attempt('5', steps[4].solution);
    const asked: number[][] = [];
    const top: number[][] = [];
    const sure = { above: 0, right: 0 };
    for (let seed = 1; seed <= 10; seed++) {
      const lines = makeSample(seed).map((l): Pair => [l.text, l.category]);
      const a = rightAfter(lines, true, [10, 25]);
      asked.push(a.out);
      sure.above += a.sure.above;
      sure.right += a.sure.right;
      top.push(rightAfter(lines, false, [10, 25]).out);
    }
    expect(mean(asked.map((o) => o[1]))).toBeGreaterThan(mean(top.map((o) => o[1])) + 5);
    // Early on it is no better, and step 5 says so.
    expect(mean(asked.map((o) => o[0]))).toBeLessThan(mean(top.map((o) => o[0])) + 1);
    // Above 50% it is right far more often than half of the time, as step 4 says.
    expect(sure.right / sure.above).toBeGreaterThan(0.95);
  }, 120_000);

  it('tells what a line that fills a place in a dict did', () => {
    const told = attempt('2', steps[1].solution).result.frames.map(tellFrame);
    expect(told).not.toContain('This line did not finish.');
    expect(told.find((t) => t.includes('seen[word]'))).toMatch(/keeps 1 in `seen\[word\]`/);
  });

  it('answers before anything is written, which is how step 1 opens', () => {
    expect(run({ given: GIVEN, pieces: [], data: {} })).toMatchObject({ ok: true });
  });

  it('shows in "Watch it run" a call that the unfinished code gets wrong', () => {
    for (const step of steps) {
      const last = (code: string) => {
        const { result } = attempt(step.id, code);
        expect(result.cut, step.id).toBe(false);
        return result.frames.at(-1)!.result;
      };
      const right = last(step.solution);
      expect(last(step.starter), step.id).not.toBe(right);
      expect(step.watchNote, step.id).toBeTruthy();
    }
    const [, , score, guess, ask] = steps.map((s) => s.watchNote);
    expect(score).toContain('0.0052');
    expect(guess).toContain('“Eating out”, 84% sure');
    expect(ask).toContain('`MARKET CAFE`');
  });

  it('says whether an if was true', () => {
    const told = attempt('1', steps[0].solution).result.frames.map(tellFrame);
    expect(told).toContain('Asks whether `word.isalpha()`: yes.');
    expect(told).toContain('Asks whether `word.isalpha()`: no.');
  });

  it('is often sure and wrong after 5 answers, and not after 15', () => {
    attempt('5', steps[4].solution);
    const rate = (n: number) => {
      const sum = { above: 0, right: 0 };
      for (let seed = 1; seed <= 30; seed++) {
        const { sure } = rightAfter(
          makeSample(seed).map((l): Pair => [l.text, l.category]),
          true,
          [n],
        );
        sum.above += sure.above;
        sum.right += sure.right;
      }
      return sum.right / sum.above;
    };
    expect(rate(15)).toBe(1);
    expect(rate(5)).toBeGreaterThan(0.6);
    expect(rate(5)).toBeLessThan(0.66);
  }, 120_000);

  it('the statement on the page is sorted without a mistake after 26 answers', () => {
    attempt('5', steps[4].solution);
    const lines = SAMPLE.map((l): Pair => [l.text, l.category]);
    expect(rightAfter(lines, true, [26]).out).toEqual([lines.length]);
  }, 60_000);

  it('the examples hold a word that proves little and one that proves much', () => {
    const under = (word: string) =>
      new Set(EXAMPLES.filter(([t]) => t.toLowerCase().includes(word)).map(([, c]) => c)).size;
    expect(under('central')).toBeGreaterThan(1);
    expect(under('cafe')).toBe(1);
    expect(new Set(EXAMPLES.map(([, c]) => c)).size).toBe(CATEGORIES.length);
  });
});
