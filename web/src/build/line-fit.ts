/**
 * "Write gradient descent yourself": the exercise that goes with
 * m01_learning_from_data/l01_linear_regression. Five steps, from a line to a training loop
 * and to the learning rate that breaks it.
 *
 * line-fit.test.ts runs every starter, solution and known mistake in real Python.
 */
import {
  gradientDescent,
  gradients,
  mseLoss,
  stableLearningRateLimit,
  type Point,
} from '@lessons/m01_learning_from_data/l01_linear_regression/gd';
import { fmt, fmtAuto } from '@core/format';
import { near, num, pair, whichMistake, type BuildExercise, type BuildStep } from './exercise';
import { javaHabits } from './teacher';

export const THREE: Point[] = [
  [0, 1],
  [1, 3],
  [2, 2],
];
/** What a step tells LineStage.svelte. */
export interface LineStageSpec {
  points: readonly Point[];
  /** Which ranges of view.ts the plots use. */
  view: 'three' | 'twenty';
  /** The knobs when the step opens. */
  knobs: { w: number; b: number };
  map: boolean;
  squares: boolean;
}
const lists = (points: readonly Point[]) => ({
  xs: points.map((p) => p[0]),
  ys: points.map((p) => p[1]),
});

const START = { w: -2, b: 2 };
const STEPS = 40;
const n = (x: number) => fmt(x, 2);
const two = ([a, b]: readonly [number, number]) => `(${n(a)}, ${n(b)})`;

const LINES: [x: number, w: number, b: number][] = [
  [0, 1, 0],
  [1, 1, 0],
  [2, 2, 1],
  [3, 0, 4],
];

const predict: BuildStep<LineStageSpec> = {
  id: '1',
  short: 'Predict',
  title: 'Make the line',
  task: [
    'A model is a function with knobs. Yours is a straight line: it takes `x` and answers with a height.',
    'Change the `return` line. Multiply `x` by the knob `w`, then add the knob `b`.',
  ],
  starter: `def predict(x, w, b):
    # w: how steep, b: how high
    return 0
`,
  solution: `def predict(x, w, b):
    # w: how steep, b: how high
    return w * x + b
`,
  hints: [
    'You need all three names, `x`, `w` and `b`, and two operations.',
    'With `w = 2`, `b = 1` and `x = 2` the answer is 5: two times two, plus one.',
  ],
  questions: [
    {
      q: 'What are w and b?',
      a: 'Two numbers the program is allowed to change. `w` is how much the line climbs when `x` grows by 1, and `b` is its height at `x = 0`. Training means finding good values for them. A large language model has billions of such numbers.',
    },
    {
      q: 'What does return do?',
      a: 'It ends the function and hands a value back to whoever called it. Without it, a Python function gives back `None`, which means nothing.',
    },
  ],
  data: lists(THREE),
  calls: LINES.map((a) => `predict(${a.join(', ')})`),
  watch: 'predict(2, 2, 1)',
  watchNote:
    'It asks how high the line with `w = 2` and `b = 1` is at `x = 2`. The right answer is 5.',
  stage: { points: THREE, view: 'three', knobs: { w: 1, b: 0 }, map: false, squares: false },
  check(result, code) {
    const got = this.calls.map((c) => num(result, c));
    if (LINES.every(([x, w, b], i) => got[i] !== null && near(got[i]!, w * x + b)))
      return {
        right: true,
        say: 'That is a model. The green line is drawn by calling your function for 41 values of `x`. Drag `w` and `b` under the picture and see what each one does.',
      };
    if (got.every((g) => g === null))
      return {
        right: false,
        say: 'Your function ran and gave back nothing I can plot. It needs a `return` followed by a number.',
      };
    const known = whichMistake(got, LINES, [
      {
        gives: () => 0,
        say: 'It still answers 0 for every `x`, so your line lies flat on the axis. Replace the 0.',
      },
      {
        gives: ([x, w]) => w * x,
        say: 'The tilt is right. The line always passes through 0 at `x = 0`, though, because `b` is not in it yet.',
      },
      {
        gives: ([x, w, b]) => b * x + w,
        say: 'Nearly: the two knobs have swapped jobs. `w` is the one that multiplies `x`.',
      },
      {
        gives: ([x, w, b]) => w + x + b,
        say: 'You add all three. `w` should multiply `x`, so that it changes the tilt.',
      },
      {
        gives: ([x, w, b]) => w * (x + b),
        say: 'The brackets make `w` multiply `b` too. Multiply first, then add `b`.',
      },
      {
        gives: ([x, w, b]) => w * x - b,
        say: 'You subtract `b`, so raising it would push the line down. Add it.',
      },
      {
        gives: ([, , b]) => b,
        say: 'This is a flat line at height `b`. It ignores `x`, so it cannot tilt yet.',
      },
    ]);
    return {
      right: false,
      say:
        javaHabits(code) ??
        known ??
        `With \`x = 2\`, \`w = 2\` and \`b = 1\` I expected 5, and your function gives ${got[2] === null ? 'no number' : n(got[2])}. Work that one out by hand and compare.`,
    };
  },
};

const KNOBS: [w: number, b: number][] = [
  [1, 0],
  [0, 0],
  [0.5, 1.5],
];
const errors = (w: number, b: number) => THREE.map(([x, y]) => w * x + b - y);
const sum = (values: number[]) => values.reduce((a, v) => a + v, 0);

const loss: BuildStep<LineStageSpec> = {
  id: '2',
  short: 'Score',
  title: 'Say how wrong the line is',
  task: [
    'There are three points, in the lists `xs` and `ys`. The loop visits them one at a time. For each point you want the error, which is how far the line is above it.',
    'Three changes: work out `error` with your `predict`, add its square to `total`, and give back the average instead of the total.',
  ],
  starter: `def loss(w, b):
    total = 0
    for x, y in zip(xs, ys):
        error = 0
        total += error
    return total
`,
  solution: `def loss(w, b):
    total = 0
    for x, y in zip(xs, ys):
        error = predict(x, w, b) - y
        total += error ** 2
    return total / len(xs)
`,
  hints: [
    'The error is what the line says minus the real value: `predict(…)` minus `y`.',
    'A square is written `error ** 2`. `len(xs)` tells you how many points there are.',
    'At `w = 1`, `b = 0` the errors are −1, −2 and 0. Their squares add up to 5, and 5 divided by 3 points is 1.67.',
  ],
  questions: [
    {
      q: 'Why square the error?',
      a: 'So that a miss below counts the same as a miss above, and does not cancel it. It also makes one large miss cost more than several small ones.',
    },
    {
      q: 'What does zip do?',
      a: '`zip(xs, ys)` pairs the lists up: the first `x` with the first `y`, then the second with the second. The loop gets one pair on each turn.',
    },
    {
      q: 'Why divide by the number of points?',
      a: 'It makes the score comparable. A total grows just because you have more points; an average does not.',
    },
  ],
  data: lists(THREE),
  calls: KNOBS.map((k) => `loss(${k.join(', ')})`),
  watch: 'loss(1, 0)',
  watchNote:
    'It scores the line with `w = 1` and `b = 0`, one point on each turn of the loop. The right answer is 1.67.',
  stage: { points: THREE, view: 'three', knobs: { w: 1, b: 0 }, map: false, squares: true },
  check(result, code) {
    const got = this.calls.map((c) => num(result, c));
    if (KNOBS.every(([w, b], i) => got[i] !== null && near(got[i]!, mseLoss(THREE, w, b))))
      return {
        right: true,
        say: 'Now a line has a score. This one gets 1.67, and lower is better. Each square in the picture is one point’s squared error. Drag the knobs: the lowest loss any line can reach here is 0.50.',
      };
    if (got.every((g) => g === null))
      return {
        right: false,
        say: 'Your function gave back no number. Does it still end in a `return`?',
      };
    const known = whichMistake(got, KNOBS, [
      {
        gives: () => 0,
        say: 'The loss is 0 for every line, which would mean every line is perfect. `error` is still 0: work it out from `predict(x, w, b)` and `y`.',
      },
      {
        gives: ([w, b]) => sum(errors(w, b).map((e) => e * e)),
        say: 'The squares are right. You give back their total, 5 for this line. Divide it by the number of points, `len(xs)`.',
      },
      {
        gives: ([w, b]) => sum(errors(w, b)) / 3,
        say: 'You average the errors without squaring them, so a miss above can cancel a miss below. This line would score −1, better than a perfect 0. Square each error.',
      },
      {
        gives: ([w, b]) => sum(errors(w, b)),
        say: 'The errors are right, and adding them comes to −3 for this line. Now square each one before you add it, and divide by the number of points at the end.',
      },
      {
        gives: ([w, b]) => -sum(errors(w, b)),
        say: 'Two things to do: square each error before you add it, and divide by the number of points at the end.',
      },
      {
        gives: ([w, b]) => sum(errors(w, b).map(Math.abs)) / 3,
        say: 'You average the size of each error. That is a real loss too, called mean absolute error. This exercise uses squares, because their slope is simpler: use `error ** 2`.',
      },
      {
        gives: ([w, b]) => (sum(errors(w, b)) / 3) ** 2,
        say: 'You square at the end, after the misses have already canceled out. Square each error inside the loop.',
      },
      {
        gives: ([w, b]) => errors(w, b)[0] ** 2,
        say: 'Only the first point counts. The `return` is inside the loop, so the function ends on its first turn. Move it back to the left, in line with `for`.',
      },
      {
        gives: ([w, b]) => errors(w, b)[0] ** 2 / 3,
        say: 'Only the first point counts. The `return` is inside the loop, so the function ends on its first turn. Move it back to the left, in line with `for`.',
      },
      {
        gives: ([w, b]) => errors(w, b)[2] ** 2 / 3,
        say: 'Only the last point counts. `total = …` replaces the total on every turn. Use `total += …` to add to it.',
      },
      {
        gives: ([w, b]) => 2 * (sum(errors(w, b)) / 3),
        say: '`error * 2` doubles the error. A square is `error ** 2`, with two stars.',
      },
      {
        gives: ([w, b]) => 2 * sum(errors(w, b)),
        say: '`error * 2` doubles the error. A square is `error ** 2`, with two stars.',
      },
    ]);
    return {
      right: false,
      say:
        javaHabits(code) ??
        known ??
        `For \`w = 1\` and \`b = 0\` the loss should be 1.67, and yours is ${got[0] === null ? 'not a number' : n(got[0])}. Press “Watch it run” and compare each error with these: −1, −2 and 0.`,
    };
  },
};

const slope: BuildStep<LineStageSpec> = {
  id: '3',
  short: 'Find downhill',
  title: 'Find which way is downhill',
  task: [
    'Dragging knobs by hand works for two of them, not for a billion. The gradient tells you which way to turn each one: it is the slope of the loss along `w` and along `b`.',
    'Inside the loop, add each point’s share. For `b` it is `2 * error`. For `w` it is `2 * error * x`, because `w` moves the line more where `x` is large.',
  ],
  starter: `def gradient(w, b):
    grad_w = 0
    grad_b = 0
    for x, y in zip(xs, ys):
        error = predict(x, w, b) - y
        # add this point's share to grad_w and grad_b

    return grad_w / len(xs), grad_b / len(xs)
`,
  solution: `def gradient(w, b):
    grad_w = 0
    grad_b = 0
    for x, y in zip(xs, ys):
        error = predict(x, w, b) - y
        grad_w += 2 * error * x
        grad_b += 2 * error

    return grad_w / len(xs), grad_b / len(xs)
`,
  hints: [
    'You need two new lines inside the loop, under `error = …` and lined up with it. Each one uses `+=`, as `total` did.',
    'The line for `b` is `grad_b += 2 * error`. The one for `w` has one more factor.',
  ],
  questions: [
    {
      q: 'Where does the 2 come from?',
      a: 'From the square. When `error` grows a little, `error ** 2` grows by `2 * error` times as much. That is the only piece of calculus here.',
    },
    {
      q: 'What does a negative slope mean?',
      a: 'That raising the knob lowers the loss. At `w = 1`, `b = 0` both slopes are negative, so both knobs should go up.',
    },
    {
      q: 'Can I check a slope without calculus?',
      a: 'Yes. Raise `b` by 0.001 and see how much your `loss` changes: from 1.66667 to 1.66467. That is −0.002 for a push of 0.001, so the slope is −2. Every deep learning library is tested in this way.',
    },
  ],
  data: lists(THREE),
  calls: KNOBS.map((k) => `gradient(${k.join(', ')})`),
  watch: 'gradient(1, 0)',
  watchNote:
    'It looks for the two slopes at `w = 1` and `b = 0`, one point on each turn of the loop. The right answers are −1.33 for `w` and −2 for `b`.',
  stage: { points: THREE, view: 'three', knobs: { w: 1, b: 0 }, map: true, squares: true },
  check(result, code) {
    const got = this.calls.map((c) => pair(result, c));
    const want = KNOBS.map(([w, b]) => gradients(THREE, w, b));
    if (got.every((g, i) => g && near(g[0], want[i][0]) && near(g[1], want[i][1])))
      return {
        right: true,
        say: 'Your function found the way down. The map on the right was painted by calling your `loss` for 936 different lines, darker where it is lower. The arrow points against your gradient. Move the ball with the knobs: the arrow always leads downhill, and it disappears at the bottom.',
      };
    if (got.some((g) => !g))
      return {
        right: false,
        say: 'I need two numbers back, the slope for `w` and the slope for `b`, in that order. Keep the last line as it was.',
      };
    type Knobs = [number, number];
    const flat = (g: ([number, number] | null)[]) => g.flatMap((p) => p!);
    const inputs = KNOBS.flatMap((k) => [
      { k, i: 0 },
      { k, i: 1 },
    ]);
    const as = (f: (k: Knobs) => [number, number]) => (at: { k: Knobs; i: number }) =>
      f(at.k)[at.i];
    const real = ([w, b]: Knobs) => gradients(THREE, w, b);
    const known = whichMistake(flat(got), inputs, [
      {
        gives: as(() => [0, 0]),
        say: 'Both slopes are still 0, as if every line stood at the bottom. Add each point’s share inside the loop.',
      },
      {
        gives: as((k) => [0, real(k)[1]]),
        say: 'The slope for `b` is right. `grad_w` is still 0: it needs a line of its own.',
      },
      {
        gives: as((k) => [real(k)[0], 0]),
        say: 'The slope for `w` is right. `grad_b` is still 0: it needs a line of its own.',
      },
      {
        gives: as((k) => [real(k)[1], real(k)[1]]),
        say: 'The slope for `b` is right. The one for `w` is missing its `x`: a point far from 0 is moved more by `w`, so it counts more.',
      },
      {
        gives: as((k) => [real(k)[0], real(k)[0]]),
        say: 'The slope for `w` is right. For `b` leave out the `x`: raising `b` lifts the line by the same amount everywhere.',
      },
      {
        gives: as((k) => [real(k)[1], real(k)[0]]),
        say: 'The two slopes have swapped places. The `x` belongs to `grad_w`.',
      },
      {
        gives: as((k) => [real(k)[0] / 2, real(k)[1] / 2]),
        say: 'The direction is right and both slopes are half as steep as they should be. The square gives a factor of 2.',
      },
      {
        gives: as((k) => [-real(k)[0], -real(k)[1]]),
        say: 'The size is right and the sign is backwards, so your arrow leads uphill. Look for a minus too many.',
      },
      {
        gives: as(([w, b]) => {
          const e = errors(w, b)[2];
          return [(2 * e * 2) / 3, (2 * e) / 3];
        }),
        say: 'Only the last point counts. `=` replaces the value on every turn; `+=` adds to it.',
      },
      {
        gives: as(([w, b]) => {
          const e = errors(w, b)[2];
          return [2 * e * 2, 2 * e].map((v) => v / 3) as [number, number];
        }),
        say: 'Only the last point counts. `=` replaces the value on every turn; `+=` adds to it.',
      },
      {
        gives: as(([w, b]) => [0, (2 * errors(w, b)[0]) / 3]),
        say: 'Only the first point counts. The `return` is inside the loop, so the function ends on its first turn. Line it up with `for`.',
      },
      {
        gives: as((k) => [3 * real(k)[0], 3 * real(k)[1]]),
        say: 'These are totals. Divide each by `len(xs)` in the last line, as the loss does.',
      },
    ]);
    return {
      right: false,
      say:
        javaHabits(code) ??
        known ??
        `At \`w = 1\`, \`b = 0\` the slopes should be ${two(want[0])}, and yours are ${two(got[0]!)}. Press “Watch it run” to see what each point adds.`,
    };
  },
};

/** What a training loop with a known mistake would return. */
function wrongLoop(
  points: readonly Point[],
  steps: number,
  update: (w: number, b: number, g: [number, number], lr: number) => [number, number],
): [number, number] {
  let w = START.w;
  let b = START.b;
  for (let i = 0; i < steps; i++) [w, b] = update(w, b, gradients(points, w, b), 0.1);
  return [w, b];
}

export function lineFit(twenty: Point[]): BuildExercise<LineStageSpec> {
  const run = (lr: number, steps: number): [number, number] => {
    const h = gradientDescent(twenty, START, lr, steps);
    return [h.w[steps], h.b[steps]];
  };
  const startLoss = mseLoss(twenty, START.w, START.b);
  const limit = stableLearningRateLimit(twenty);

  const train: BuildStep<LineStageSpec> = {
    id: '4',
    short: 'Train',
    title: 'Let it find the line',
    task: [
      'Now `xs` and `ys` hold 20 new points, and nobody tells the program where the line goes. Your three functions still work as they are.',
      'Inside the loop, move `w` and `b` against their slope. How far? `lr` times the slope. `lr` is the learning rate, a small number such as 0.1.',
    ],
    starter: `def train(w, b, lr, steps):
    for step in range(steps):
        grad_w, grad_b = gradient(w, b)
        # move w and b a little way downhill

    return w, b
`,
    solution: `def train(w, b, lr, steps):
    for step in range(steps):
        grad_w, grad_b = gradient(w, b)
        w -= lr * grad_w
        b -= lr * grad_b

    return w, b
`,
    hints: [
      'The gradient points uphill. To go down, subtract it.',
      'The new `w` is the old `w` minus `lr * grad_w`. The same goes for `b`, with its own slope.',
    ],
    questions: [
      {
        q: 'Why not jump straight to the bottom?',
        a: 'The slope only says which way is down from here, not how far the bottom is. So you take a small step and ask again. For a straight line there is an exact formula, but not for a neural network.',
      },
      {
        q: 'Is this really how large models are trained?',
        a: 'The loop is the same: predict, score, find the slopes, take a small step. They have billions of knobs in place of two, look at a handful of examples per step, and use a refined version of the update.',
      },
    ],
    data: lists(twenty),
    calls: ['train(-2.0, 2.0, 0.1, 1)', `train(-2.0, 2.0, 0.1, ${STEPS})`],
    watch: `train(-2.0, 2.0, 0.1, ${STEPS})`,
    watchNote:
      'It starts at `w = −2` and `b = 2`. Each turn of the loop should move both a little.',
    spy: ['gradient'],
    stage: { points: twenty, view: 'twenty', knobs: START, map: true, squares: false },
    check(result, code) {
      const [one, all] = this.calls.map((c) => pair(result, c));
      if (!one || !all) {
        const got = result.calls[this.calls[1]];
        const grew =
          got &&
          'value' in got &&
          Array.isArray(got.value) &&
          got.value.some((v) => typeof v === 'string');
        return {
          right: false,
          say: grew
            ? 'The numbers grew without limit. Check the sign: you want to go against the slope. And multiply it by `lr`, so that the steps stay small.'
            : 'I need `w` and `b` back at the end. Keep `return w, b` as the last line.',
        };
      }
      const same = (a: readonly number[], b: readonly number[]) => a.every((v, i) => near(v, b[i]));
      const wantOne = run(0.1, 1);
      const want = run(0.1, STEPS);
      if (same(one, wantOne) && same(all, want))
        return {
          right: true,
          say: `You just trained a model. It started at \`w = −2\`, \`b = 2\` with a loss of ${n(startLoss)}, and after ${STEPS} steps your loop stopped at \`w = ${n(all[0])}\`, \`b = ${n(all[1])}\` with a loss of ${fmt(mseLoss(twenty, ...all), 3)}. Every dot on the map is one call to your \`gradient\`.`,
        };
      const known: [boolean, string][] = [
        [
          same(all, [START.w, START.b]),
          'Nothing moved: `w` and `b` end where they started. The loop works out the slopes and does not use them yet.',
        ],
        [
          same(all, wantOne) && same(one, wantOne),
          'It takes one step and stops. The `return` is inside the loop. Line it up with `for`.',
        ],
        [
          same(
            one,
            wrongLoop(twenty, 1, (w, b, g, lr) => [w + lr * g[0], b + lr * g[1]]),
          ),
          'You walk uphill: the line gets worse on every step. The gradient points up, so subtract it.',
        ],
        [
          same(
            one,
            wrongLoop(twenty, 1, (w, b, g) => [w - g[0], b - g[1]]),
          ),
          'The direction is right and the steps are far too large, because `lr` is not in them. Multiply each slope by `lr`.',
        ],
        [
          same(
            one,
            wrongLoop(twenty, 1, (w, b, g, lr) => [w - lr * g[0], b]),
          ),
          'Only `w` moves. Give `b` the same treatment, with its own slope.',
        ],
        [
          same(
            one,
            wrongLoop(twenty, 1, (w, b, g, lr) => [w, b - lr * g[1]]),
          ),
          'Only `b` moves. Give `w` the same treatment, with its own slope.',
        ],
        [
          same(
            one,
            wrongLoop(twenty, 1, (w, b, g, lr) => [w - lr * g[1], b - lr * g[0]]),
          ),
          'Each knob uses the other one’s slope. `w` goes with `grad_w`, `b` with `grad_b`.',
        ],
        [
          same(
            one,
            wrongLoop(twenty, 1, (w, b, g, lr) => [lr * g[0], lr * g[1]]),
          ) ||
            same(
              one,
              wrongLoop(twenty, 1, (w, b, g, lr) => [-lr * g[0], -lr * g[1]]),
            ),
          'Each step forgets where it was. The new `w` starts from the old one: `w = w - …`.',
        ],
      ];
      const spied = result.spied.length;
      if (spied === 2 * STEPS)
        return {
          right: false,
          say: 'You ask for the gradient twice per step, and the second time `w` has already moved. Work out both slopes first, then move both knobs.',
        };
      return {
        right: false,
        say:
          javaHabits(code) ??
          known.find(([hit]) => hit)?.[1] ??
          `After one step of 0.1 I expected ${two(wantOne)}, and yours gives ${two(one)}. Press “Watch it run” and check the first step by hand.`,
      };
    },
  };

  const breakIt: BuildStep<LineStageSpec> = {
    id: '5',
    short: 'Break it',
    title: 'Find the speed that breaks it',
    task: [
      'Larger steps should get there sooner. Do they? Change `lr`, run it, and look at the path on the map.',
      `Your goal is to make training fail: find a learning rate that ends with a higher loss than the ${n(startLoss)} it starts with.`,
    ],
    starter: `lr = 0.1
w, b = train(-2.0, 2.0, lr, ${STEPS})
print("w", w)
print("b", b)
print("loss", loss(w, b))
`,
    solution: `lr = 0.65
w, b = train(-2.0, 2.0, lr, ${STEPS})
print("w", w)
print("b", b)
print("loss", loss(w, b))
`,
    hints: [
      'Go up in small jumps: 0.3, then 0.5. Watch how the path starts to cross the valley from side to side.',
      'It still arrives at 0.55. The place where it breaks is not far above.',
    ],
    questions: [
      {
        q: 'Why does a large step make it worse?',
        a: 'The slope is only true where you stand. With a large step you fly over the bottom and land higher on the other side, where the slope is steeper, so the next jump is longer still.',
      },
      {
        q: 'How do people choose the learning rate?',
        a: 'Mostly by trying several, each some times larger than the last, and keeping a large one that still goes down steadily. Many training runs also make it smaller toward the end.',
      },
    ],
    data: lists(twenty),
    calls: ['lr', 'loss(w, b)'],
    watch: `train(-2.0, 2.0, lr, ${STEPS})`,
    watchNote:
      'Line 2 runs all 40 steps of your `train` at once, with the `lr` you chose. Look at the `w`, `b` and loss it ends with.',
    spy: ['gradient'],
    stage: { points: twenty, view: 'twenty', knobs: START, map: true, squares: false },
    check(result) {
      const lr = num(result, 'lr');
      const end = num(result, 'loss(w, b)');
      const blown = (() => {
        const got = result.calls['loss(w, b)'];
        return !got || 'error' in got || typeof got.value === 'string';
      })();
      if (lr === null) return { right: false, say: 'Keep the name `lr` and give it a number.' };
      if (lr <= 0)
        return {
          right: false,
          say:
            lr === 0
              ? 'With `lr = 0` every step has length 0, so nothing moves. Try a positive number.'
              : 'A negative rate walks uphill, so of course the loss grows. Now break it with a positive one.',
        };
      if (blown || end! > startLoss)
        return {
          right: true,
          say: `Broken. At \`lr = ${lr}\` ${blown ? 'the loss grew past anything Python can hold' : `the loss went from ${n(startLoss)} up to ${fmtAuto(end!)}`}. After the first steps, every jump lands higher than the last. For these points the limit is ${n(limit)}: just below it the path still settles, just above it never does.`,
        };
      const share = lr / limit;
      return {
        right: false,
        say:
          lr > limit
            ? `You are past the limit: the loss is ${fmtAuto(end!)} and rising. It has not overtaken its start in ${STEPS} steps, so go up a little more.`
            : share > 0.85
              ? `So close. It jumps across the valley on every step and still settles, at ${fmtAuto(end!)}. A little more.`
              : share > 0.5
                ? `The path now crosses the valley, and it still arrives: the loss ends at ${fmtAuto(end!)}. Go higher.`
                : `It works: the loss ends at ${fmtAuto(end!)}. You want it to fail, so make the steps larger.`,
      };
    },
    checkError: (type) =>
      type === 'OverflowError'
        ? {
            right: true,
            say: `Broken, and thoroughly: the numbers grew past anything Python can hold, so it stopped with an \`OverflowError\`. For these points the limit is ${n(limit)}. Try a value just above it to see it go wrong slowly.`,
          }
        : null,
  };

  return {
    id: 'line-fit',
    inks: {
      x: 'token',
      y: 'token',
      xs: 'token',
      ys: 'token',
      w: 'param',
      b: 'param',
      predict: 'prob',
      error: 'grad',
      total: 'grad',
      loss: 'grad',
      gradient: 'grad',
      grad_w: 'grad',
      grad_b: 'grad',
    },
    steps: [predict, loss, slope, train, breakIt],
    end: {
      title: 'You wrote a training loop',
      text: 'These are your five steps in one program. The loop inside it is the one that trains neural networks: predict, score, find the slopes, take a small step. Copied, it comes with the three points of the first steps.',
      setup: 'xs = [0, 1, 2]\nys = [1, 3, 2]',
    },
  };
}
