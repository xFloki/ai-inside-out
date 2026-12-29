// Runs the exercise in real Python: the same Pyodide and harness the page uses.
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import { loadPyodide } from 'pyodide';
import { beforeAll, describe, expect, it } from 'vitest';
import type { RunRequest, RunResult } from './python/python';
import type { Point } from '@lessons/m01_learning_from_data/l01_linear_regression/gd';
import { lineFit, THREE } from './line-fit';
import { explainError, tellFrame } from './teacher';

const here = (p: string) => fileURLToPath(new URL(p, import.meta.url));
const twenty: Point[] = JSON.parse(
  fs.readFileSync(
    here('../../public/data/m01_learning_from_data/l01_linear_regression/run.json'),
    'utf8',
  ),
).data.points;
const { steps } = lineFit(twenty);

let run: (request: RunRequest) => RunResult;
let draw: (request: unknown) => Record<string, unknown[]>;
beforeAll(async () => {
  const python = await loadPyodide();
  python.runPython(fs.readFileSync(here('./python/harness.py'), 'utf8'));
  run = (r) => JSON.parse(python.globals.get('run')(JSON.stringify(r)));
  draw = (r) => JSON.parse(python.globals.get('draw')(JSON.stringify(r)));
}, 60_000);

/** Runs `code` as step `id`, on top of the solutions of the steps before it. */
function attempt(id: string, code: string) {
  const i = steps.findIndex((s) => s.id === id);
  const step = steps[i];
  const points = step.data === 'three' ? THREE : twenty;
  const result = run({
    pieces: [...steps.slice(0, i).map((s) => [s.id, s.solution] as [string, string]), [id, code]],
    data: { xs: points.map((p) => p[0]), ys: points.map((p) => p[1]) },
    calls: step.calls,
    watch: step.watch,
    spy: step.spy,
  });
  const verdict = result.error
    ? (step.checkError?.(result.error.type) ?? {
        right: false,
        say: explainError(result.error, code, id),
      })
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
      ['1', 'def predict(x, w, b):\n    height = b\n    height += x * w\n    return height\n'],
      ['1', 'predict = lambda x, w, b: b + w * x\n'],
      [
        '2',
        'def loss(w, b):\n    return sum((predict(x, w, b) - y) ** 2 for x, y in zip(xs, ys)) / len(xs)\n',
      ],
      [
        '2',
        'def loss(w, b):\n    t = 0\n    for i in range(len(xs)):\n        e = ys[i] - predict(xs[i], w, b)\n        t = t + e * e\n    return t / 3\n',
      ],
      [
        '4',
        swap(
          '4',
          'w -= lr * grad_w\n        b -= lr * grad_b',
          'w, b = w - lr * grad_w, b - grad_b * lr',
        ),
      ],
      ['5', steps[4].solution.replace('0.65', '1e9')],
      ['5', steps[4].solution.replace('0.65', '3')],
    ];
    for (const [id, code] of others) expect(attempt(id, code), code).toMatchObject({ right: true });
  });

  const mistakes: [string, string, string, RegExp][] = [
    ['1', 'w * x + b', 'w * x', /`b` is not in it/],
    ['1', 'w * x + b', 'b * x + w', /swapped jobs/],
    ['1', 'w * x + b', 'w + x + b', /add all three/],
    ['1', 'return w * x + b', 'w * x + b', /needs a `return`/],
    ['1', 'w * x + b', 'w x + b', /missing operator/],
    ['1', 'w * x + b', 'w * X + b', /Did you mean `x`/],
    ['1', 'b):', 'b)', /colon/],
    ['1', '    return', 'return', /four spaces/],
    ['1', 'w * x + b', '(w * x + b', /never closes/],
    ['1', 'w * x + b', 'w * x − b', /characters/],
    ['1', '(x, w, b)', '(x, w)', /takes 2 values, and it got 3/],
    ['1', 'def predict', 'def model', /called `predict`/],
    ['2', ' ** 2', '', /cancel a miss below/],
    ['2', ' / len(xs)', '', /Divide it by the number of points/],
    ['2', ' ** 2', ' ^ 2', /not a power/],
    ['2', ' ** 2', ' * 2', /two stars/],
    ['2', 'total += error ** 2', 'total += abs(error)', /mean absolute error/],
    ['2', 'total += error', 'total = error', /last point/],
    ['2', '    return total', '        return total', /first turn/],
    ['2', '    total = 0\n', '', /before it has a value/],
    ['2', 'predict(x, w, b)', 'predict(x, w)', /needs more numbers/],
    ['2', 'predict(x, w, b)', 'predict(xs, w, b)', /whole list|do not fit/],
    ['2', '    return total / len(xs)\n', '', /no number/],
    ['2', 'total += error ** 2', 'while True:\n            total += 1', /200,000 lines/],
    ['3', ' * error * x', ' * error', /missing its `x`/],
    ['3', 'grad_b += 2 * error', 'grad_b += 2 * error * x', /leave out the `x`/],
    [
      '3',
      'grad_w += 2 * error * x\n        grad_b += 2 * error',
      'grad_w += error * x\n        grad_b += error',
      /half as steep/,
    ],
    ['3', 'predict(x, w, b) - y', 'y - predict(x, w, b)', /uphill/],
    [
      '3',
      'grad_w += 2 * error * x\n        grad_b +=',
      'grad_w = 2 * error * x\n        grad_b =',
      /last point/,
    ],
    ['3', '\n    return', '\n        return', /first turn/],
    ['3', 'grad_w / len(xs), grad_b / len(xs)', 'grad_w, grad_b', /totals/],
    [
      '3',
      'grad_w / len(xs), grad_b / len(xs)',
      'grad_b / len(xs), grad_w / len(xs)',
      /swapped places/,
    ],
    ['4', 'w -= lr * grad_w\n        b -=', 'w += lr * grad_w\n        b +=', /uphill/],
    [
      '4',
      'w -= lr * grad_w\n        b -= lr * grad_b',
      'w -= grad_w\n        b -= grad_b',
      /`lr` is not in them/,
    ],
    ['4', '\n    return', '\n        return', /one step and stops/],
    ['4', '        b -= lr * grad_b\n', '', /Only `w` moves/],
    [
      '4',
      'w -= lr * grad_w\n        b -= lr * grad_b',
      'w -= lr * gradient(w, b)[0]\n        b -= lr * gradient(w, b)[1]',
      /twice per step|once|I expected/,
    ],
    ['5', '0.65', '0.3', /still arrives|larger|crosses/],
    ['5', '0.65', '0.55', /So close/],
    ['5', '0.65', '-1', /uphill/],
    ['5', '0.65', '0.603', /past the limit/],
  ];
  it.each(mistakes)('step %s: "%s" → "%s"', (id, from, to, says) => {
    const { right, say } = attempt(id, swap(id, from, to));
    expect(say).toMatch(says);
    expect(right).toBe(false);
  });

  it('names the step an old mistake is in', () => {
    const { result } = attempt('1', steps[0].solution);
    expect(result.ok).toBe(true);
    const broken = run({
      pieces: [
        ['1', 'def predict(x, w, b):\n    return w * z + b\n'],
        ['2', steps[1].solution],
      ],
      data: { xs: [0], ys: [1] },
      watch: 'loss(1, 0)',
    });
    expect(explainError(broken.error!, steps[1].solution, '2')).toMatch(/step 1, line 2/);
  });
});

describe('watching the code run', () => {
  it('tells each line with its values', () => {
    const told = attempt('2', steps[1].solution).result.frames.map(tellFrame);
    expect(told.slice(0, 4)).toEqual([
      '`total` is now 0.',
      'Takes the next one: `x` is 0 and `y` is 1.',
      'Works out `predict(0, 1, 0) - 1` and keeps −1 in `error`.',
      'Adds `(-1) ** 2` to `total`: `total` goes from 0 to 1.',
    ]);
    expect(told.at(-2)).toMatch(/loop ends/);
    expect(told.at(-1)).toBe('Works out `5 / len(xs)` and gives back 1.667.');
  });

  it('follows a statement that spans lines once', () => {
    const { result } = attempt(
      '1',
      'def predict(x, w, b):\n    return (\n        w * x\n        + b\n    )\n',
    );
    expect(result.frames.map((f) => f.line)).toEqual([2]);
  });

  it('records the path of training', () => {
    const { result } = attempt('4', steps[3].solution);
    expect(result.spied).toHaveLength(40);
    expect(result.spied[0]).toEqual(['gradient', -2, 2]);
  });
});

it('calls the learner’s functions for the picture', () => {
  attempt('2', steps[1].solution);
  const got = draw({
    ask: { p: ['predict', [[2, 1, 0]]], l: ['loss', [[1, 0]]], no: ['nope', [[]]] },
  });
  expect(got.p).toEqual([2]);
  expect(got.l[0]).toBeCloseTo(5 / 3);
  expect(got.no).toBeUndefined();
});
