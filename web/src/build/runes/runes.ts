/**
 * "Draw a rune, cast a spell": a neural network from nothing, in five steps. The learner writes a
 * neuron, a loss, backpropagation, the training loop and data augmentation, and their network
 * reads the runes they draw in a small dungeon.
 *
 * runes.test.ts runs every starter, solution and known mistake in real Python.
 */
import { fmt } from '@core/format';
import { near, num, whichMistake, type BuildExercise, type BuildStep } from '../exercise';
import type { RunResult } from '../python/python';
import { javaHabits } from '../teacher';
import measured from './measured.json';
import {
  DICE,
  MORE,
  PASSES,
  RATE,
  blame as blameRight,
  fresh,
  learn as learnRight,
  neuron as neuronRight,
  shuffled,
  train as trainRight,
  type Net,
} from './network';
import type { Notebook } from './notebook.svelte';
import readyMade from './ready.json';
import { NIB, SIDE, type Drawing, type Example } from './rune';

/** What a step tells RuneStage.svelte. */
export interface RuneStageSpec {
  show: 'neuron' | 'surprise' | 'blame' | 'train' | 'vary';
}

/** The network of step 1. It learned from 400 made-up hands: see measure.ts. */
export const READY = readyMade as Net;

export const GIVEN = `import math
import random

RUNES = ["fire", "water", "bolt", "open"]
RATE = ${RATE}
SIDE = ${SIDE}  # the network sees the glass as 12 x 12 squares
random.seed(7)


def chances(scores):
    """Turns four scores into four chances that add up to 1 (softmax)."""
    grown = [math.exp(s - max(scores)) for s in scores]
    return [g / sum(grown) for g in grown]


def nudge(row, inputs, amount):
    """Moves a row of weights so that its total for these inputs goes up (or down)."""
    return [w + amount * x for w, x in zip(row, inputs)]


def pixels(drawing):
    """The ink in each square of the glass, 0 to 1, row by row, and a 1 at the end."""
    ink = [0.0] * (SIDE * SIDE)
    for x, y in drawing:
        col, row = (x + 1) / 2 * SIDE - 0.5, (y + 1) / 2 * SIDE - 0.5
        c0, r0 = math.floor(col + 0.5), math.floor(row + 0.5)
        for r in range(max(0, r0 - 1), min(SIDE - 1, r0 + 1) + 1):
            for c in range(max(0, c0 - 1), min(SIDE - 1, c0 + 1) + 1):
                near = 1 - math.hypot(r - row, c - col) / ${NIB}
                if near > ink[r * SIDE + c]:
                    ink[r * SIDE + c] = near
    return ink + [1]


def readings(net, drawings):
    """The four chances for each drawing."""
    return [look(net, pixels(d))[1] for d in drawings]


def dice():
    """A random size, and how far to move right and down."""
    shift = ${DICE.shift}
    return random.uniform(${DICE.small}, ${DICE.large}), random.uniform(-shift, shift), random.uniform(-shift, shift)
`;

const py = (value: unknown) => JSON.stringify(value);
const n = (x: number) => fmt(x, 2);

/** The network a call gave back, or null if it gave anything else. */
function netOf(result: RunResult, call: string): Net | null {
  const got = result.calls[call];
  if (!got || !('value' in got) || !Array.isArray(got.value) || got.value.length !== 2) return null;
  const rows = got.value.every(
    (layer) =>
      Array.isArray(layer) &&
      layer.every((r) => Array.isArray(r) && r.every((v) => typeof v === 'number')),
  );
  return rows ? (got.value as Net) : null;
}
const same = (a: Net | null, b: Net) => {
  const [x, y] = [a?.flat(2) ?? [], b.flat(2)];
  return x.length === y.length && x.every((v, i) => near(v, y[i]));
};

// ── 1. A neuron ──
const SUMS: [number[], number[]][] = [
  [
    [2, -1, 3],
    [1, 4, 1],
  ],
  [
    [0.5, 0.25],
    [2, 8],
  ],
  [[-3], [2]],
];
const neuronStep: BuildStep<RuneStageSpec> = {
  id: '1',
  short: 'Neuron',
  title: 'Draw, then build the thing that reads',
  task: [
    'Play first. A goblin is coming down the corridor. Draw the rune that stops him on the glass, in one stroke. A ready-made neural network reads your drawing, and then you cast the spell.',
    'Then press Run, and your own code does the reading. It is not finished: the neuron adds 0 for every input, so all four runes look equally likely and every drawing comes out as fire.',
    'A neuron multiplies each input by its own weight and adds everything up. Change the line inside the loop. `look` below it is ready: 16 neurons look at the drawing, and 4 more, one for each rune, look at those 16.',
  ],
  starter: `def neuron(weights, inputs):
    total = 0
    for w, x in zip(weights, inputs):
        total += 0
    return total


def look(net, picture):
    hidden, out = net
    seen = [max(0, neuron(w, picture)) for w in hidden] + [1]
    sure = chances([neuron(w, seen) for w in out])
    return seen, sure
`,
  solution: `def neuron(weights, inputs):
    total = 0
    for w, x in zip(weights, inputs):
        total += w * x
    return total


def look(net, picture):
    hidden, out = net
    seen = [max(0, neuron(w, picture)) for w in hidden] + [1]
    sure = chances([neuron(w, seen) for w in out])
    return seen, sure
`,
  hints: [
    '`w` is one weight and `x` is the input that belongs to it. `zip` walks through both lists side by side.',
    'Add their product: `total += w * x`.',
  ],
  questions: [
    {
      q: 'What does the network see?',
      a: `Not your line. The glass is cut into ${SIDE} by ${SIDE} squares, and each square becomes one number: 0 without ink, up to 1 with a lot of it. That makes 144 inputs, and a 1 at the end that is always there (the bias). You see those squares for a moment when you lift the pen.`,
    },
    {
      q: 'What is a weight?',
      a: 'How much a neuron cares about one square. A positive weight says “ink here counts in favor”, a negative one says “ink here counts against”. Under the picture you can see all 16 neurons as small pictures of their weights.',
    },
    {
      q: 'What is max(0, …) for?',
      a: 'It is called ReLU: a neuron that finds more against than in favor stays silent instead of saying a negative number. Without something like it, two layers of adding and multiplying could always be rewritten as one, and the hidden layer would add nothing.',
    },
    {
      q: 'Who chose these weights?',
      a: `We trained them on drawings from 400 made-up hands, so they read most people. On hands that were not among those, they got ${measured.ready} of 100 right. In step 4 you replace them with a network of your own.`,
    },
  ],
  data: { weights: SUMS[0][0], inputs: SUMS[0][1] },
  calls: SUMS.map(([w, x]) => `neuron(${py(w)}, ${py(x)})`),
  watch: 'neuron(weights, inputs)',
  watchNote: 'A tiny neuron with three weights: 2, −1 and 3. Its inputs are 1, 4 and 1.',
  stage: { show: 'neuron' },
  pictureFirst: true,
  check(result, code) {
    const got = this.calls.map((c) => num(result, c));
    const want = SUMS.map(([w, x]) => neuronRight(w, x));
    if (want.every((v, i) => got[i] !== null && near(got[i]!, v)))
      return {
        right: true,
        say: 'That is a neuron, and 20 of them now read your runes. The spells you cast from here on go through your loop. Draw one of each.',
      };
    const habit = javaHabits(code);
    if (habit) return { right: false, say: habit };
    if (got.some((g) => g === null))
      return {
        right: false,
        say: 'I expected one number back. Keep `return total` at the end, in line with `for`.',
      };
    const sum = (list: number[]) => list.reduce((a, b) => a + b, 0);
    const known = whichMistake(got, SUMS, [
      {
        gives: () => 0,
        say: 'It runs, but it is not finished: `total` is always 0. All four runes then get the same chance, and the first one wins the tie, so every drawing is read as fire. Add `w * x` in the loop.',
      },
      {
        gives: ([w, x]) => sum(w) + sum(x),
        say: 'You add the weight to the input. Multiply them: an empty square, 0, must count for nothing, however large its weight is.',
      },
      {
        gives: ([w]) => sum(w),
        say: 'You add up the weights and never look at the drawing. Multiply each weight by its input `x`.',
      },
      {
        gives: ([, x]) => sum(x),
        say: 'You add up the ink and never use the weights, so all neurons say the same. Multiply each input by its weight `w`.',
      },
      {
        gives: ([w, x]) => w[0] * x[0],
        say: 'Only the first pair counts. The `return` is inside the loop, so it ends after one turn. Move it to the left, in line with `for`.',
      },
      {
        gives: ([w, x]) => w.at(-1)! * x.at(-1)!,
        say: 'Only the last pair counts, because `=` replaces the total each time. Use `+=` to add to it.',
      },
      {
        gives: ([w, x]) => -neuronRight(w, x),
        say: 'The sign is turned around: you subtract each product. Use `+=`.',
      },
    ]);
    return {
      right: false,
      say:
        known ??
        `With weights 2, −1, 3 and inputs 1, 4, 1 the total should be 2 × 1 − 1 × 4 + 3 × 1 = 1. Yours is ${n(got[0]!)}.`,
    };
  },
};

// ── 2. The loss ──
const ASKED: [number[], number][] = [
  [[0.7, 0.1, 0.15, 0.05], 0],
  [[0.7, 0.1, 0.15, 0.05], 3],
  [[0.25, 0.25, 0.25, 0.25], 2],
];
const surpriseStep: BuildStep<RuneStageSpec> = {
  id: '2',
  short: 'Loss',
  title: 'Measure how wrong it is',
  task: [
    'The network does not only answer, it says how sure it is. To learn, it needs one number for how bad an answer was. That number is the loss, and here it is surprise: small if the network gave the right rune a high chance, large if it gave it a low one.',
    'Return minus the logarithm of the chance that the right rune got. `sure` holds the four chances, `rune` is the position of the right one, and `math.log` is the logarithm.',
  ],
  starter: `def surprise(sure, rune):
    return 0
`,
  solution: `def surprise(sure, rune):
    return -math.log(sure[rune])
`,
  hints: [
    'The chance of the right rune is `sure[rune]`.',
    'The logarithm of a number below 1 is negative, so put a minus in front: `-math.log(sure[rune])`.',
  ],
  questions: [
    {
      q: 'Why a logarithm, and not simply 1 minus the chance?',
      a: 'Because being sure and wrong should cost a lot. With a chance of 0.5 the surprise is 0.69, with 0.01 it is 4.6, and it keeps growing without a limit as the chance goes to 0. With 1 minus the chance, the worst possible answer would cost 1.',
    },
    {
      q: 'Does this have another name?',
      a: 'Cross-entropy. It is the loss of most networks that choose between answers, and also of language models: there, the right answer is the token that really came next.',
    },
    {
      q: 'What about the other three chances?',
      a: 'They count too, without being named. All four add up to 1, so the only way to give the right rune more is to take it from the others.',
    },
  ],
  data: { sure: ASKED[1][0], rune: ASKED[1][1] },
  calls: ASKED.map(([sure, rune]) => `surprise(${py(sure)}, ${rune})`),
  watch: 'surprise(sure, rune)',
  watchNote: 'The network is 70% sure of fire, but the drawing was “open”, rune 3, which got 5%.',
  stage: { show: 'surprise' },
  check(result, code) {
    const got = this.calls.map((c) => num(result, c));
    if (ASKED.every(([sure, r], i) => got[i] !== null && near(got[i]!, -Math.log(sure[r]))))
      return {
        right: true,
        say: 'Now a mistake has a size. The curve under the glass is your function. Draw something badly on purpose and see how far up the dot goes.',
      };
    const habit = javaHabits(code);
    if (habit) return { right: false, say: habit };
    if (got.some((g) => g === null))
      return {
        right: false,
        say: 'I expected one number. `math.log` takes one chance, not the whole list: pick it with `sure[rune]`.',
      };
    const known = whichMistake(got, ASKED, [
      {
        gives: () => 0,
        say: 'The surprise is always 0, as if every answer were perfect. A network with this loss would have nothing to learn.',
      },
      {
        gives: ([s, r]) => Math.log(s[r]),
        say: 'Nearly: this is the logarithm, and it is negative. Put a minus in front, so that a worse answer gives a larger number.',
      },
      {
        gives: ([s, r]) => 1 - s[r],
        say: 'That grows when the answer is worse, but it stops at 1. Being sure and wrong should cost much more, and the logarithm does that.',
      },
      {
        gives: ([s, r]) => s[r],
        say: 'That is the chance itself: high when the answer is good. You want the opposite.',
      },
      {
        gives: ([s]) => -Math.log(Math.max(...s)),
        say: 'You take the highest chance, whether that rune was right or not. The loss is about the right rune: `sure[rune]`.',
      },
      {
        gives: ([s, r]) => -Math.log2(s[r]),
        say: 'That works too, in bits. The rest of the lab expects the natural logarithm, `math.log`.',
      },
      {
        gives: ([s, r]) => -Math.log10(s[r]),
        say: 'The idea is right, with base 10. The rest of the lab expects the natural logarithm, `math.log`.',
      },
    ]);
    return {
      right: false,
      say:
        known ??
        `When the right rune gets a chance of 0.7 the surprise should be 0.36, and with 0.05 it should be 3.00. Yours gives ${n(got[0]!)} and ${n(got[1]!)}.`,
    };
  },
};

// ── 3. Backpropagation ──
/** Two hidden neurons and the 1, for four runes. */
const OUT = [
  [1, -2, 0],
  [0.5, 1, 0],
  [-1, 3, 0],
  [2, 0.5, 0],
];
const MISS = [0.8, -0.3, -0.4, -0.1];
const BLAMED: [number, number[], number[][]][] = [
  [0, MISS, OUT],
  [1, MISS, OUT],
  [1, [-0.2, 0.7, -0.25, -0.25], OUT],
];
const blameStep: BuildStep<RuneStageSpec> = {
  id: '3',
  short: 'Backprop',
  title: 'Send the mistake back',
  task: [
    'Here is a new network with random weights. It knows nothing. Draw a rune and make it learn from that one drawing: `learn` compares the four chances with what they should have been, which gives four numbers, `miss`.',
    'The last four neurons can use `miss` directly. The 16 hidden ones cannot: nobody told them what they should have said. Each must ask the four neurons it speaks to. If a rune missed by a lot, and this neuron has a large weight in it, the neuron has a large share in the mistake.',
    'So for each rune `k`, add its `miss[k]` times the weight `out[k][j]` that connects it to hidden neuron `j`. It is the neuron from step 1, walked backward.',
  ],
  starter: `def blame(j, miss, out):
    total = 0
    for k in range(4):
        total += 0
    return total


def learn(net, picture, rune):
    hidden, out = net
    seen, sure = look(net, picture)
    miss = [(k == rune) - sure[k] for k in range(4)]
    for j in range(len(hidden)):
        if seen[j] > 0:
            push = RATE * blame(j, miss, out)
            hidden[j] = nudge(hidden[j], picture, push)
    for k in range(4):
        out[k] = nudge(out[k], seen, RATE * miss[k])
    return net
`,
  solution: `def blame(j, miss, out):
    total = 0
    for k in range(4):
        total += miss[k] * out[k][j]
    return total


def learn(net, picture, rune):
    hidden, out = net
    seen, sure = look(net, picture)
    miss = [(k == rune) - sure[k] for k in range(4)]
    for j in range(len(hidden)):
        if seen[j] > 0:
            push = RATE * blame(j, miss, out)
            hidden[j] = nudge(hidden[j], picture, push)
    for k in range(4):
        out[k] = nudge(out[k], seen, RATE * miss[k])
    return net
`,
  hints: [
    '`out[k]` is the row of weights of rune `k`. `out[k][j]` is the one weight that listens to hidden neuron `j`.',
    'Multiply the two and add: `total += miss[k] * out[k][j]`.',
  ],
  questions: [
    {
      q: 'Is this backpropagation?',
      a: 'Yes. Going forward, numbers pass through the weights from the drawing to the answer. Going backward, the mistake passes through the same weights from the answer toward the drawing. With more layers you would repeat your loop once for each layer. PyTorch does exactly that when you call `loss.backward()`.',
    },
    {
      q: 'What does it have to do with the surprise from step 2?',
      a: 'It makes it smaller. `miss` is how fast the surprise falls when a score goes up, and `blame` is how fast it falls when a hidden neuron speaks louder. Moving each weight a little in that direction is gradient descent.',
    },
    {
      q: 'Why does it skip neurons that said 0?',
      a: 'ReLU had silenced them. If you change their weights a tiny bit they still say 0, so for this drawing they had no part in the answer and there is nothing to correct.',
    },
    {
      q: 'What if blame stayed at 0?',
      a: `The hidden neurons would keep their random weights forever and only the last four would learn. That goes surprisingly far. With ${measured.people} made-up hands, such networks still learned all their own drawings, but read ${measured.lastOnlyWild} of 100 new ones in a hurry, against ${measured.plainWild} with backpropagation.`,
    },
  ],
  data: { j: 1, miss: MISS, out: OUT },
  calls: [
    ...BLAMED.map(([j, miss, out]) => `blame(${j}, ${py(miss)}, ${py(out)})`),
    `learn([[[1, 0, 0], [0, -1, 0]], ${py(OUT)}], [1, 1, 1], 2)`,
  ],
  watch: 'blame(j, miss, out)',
  watchNote:
    'Hidden neuron 1. The first rune should have had more (miss 0.8), and the other three less.',
  stage: { show: 'blame' },
  check(result, code) {
    const got = BLAMED.map((_, i) => num(result, this.calls[i]));
    const learned = netOf(result, this.calls[3]);
    const wanted = learnRight(
      [
        [
          [1, 0, 0],
          [0, -1, 0],
        ],
        OUT,
      ],
      [1, 1, 1],
      2,
    );
    const right = BLAMED.every((b, i) => got[i] !== null && near(got[i]!, blameRight(...b)));
    if (right && same(learned, wanted))
      return {
        right: true,
        say: 'That is backpropagation. Press “Learn it once more” and watch the small pictures: now the hidden neurons change too, and each change has the shape of your rune. The dark ones stayed silent, so they learn nothing from this drawing.',
      };
    const habit = javaHabits(code);
    if (habit) return { right: false, say: habit };
    if (got.some((g) => g === null))
      return {
        right: false,
        say: 'I expected one number from `blame`. `out[k]` is a whole row of weights: pick one with `out[k][j]`.',
      };
    if (right)
      return {
        right: false,
        say: '`blame` is right, but `learn` no longer gives the network it should. Did something change there? “Start over” brings the original back, and then only the line in `blame` needs your code.',
      };
    const all = got.every((g) => near(g! + 1, 1));
    if (all && /\+=\s*miss\[k\]\s*$/m.test(code))
      return {
        right: false,
        say: 'You add up the four misses, and they always cancel out: what one rune should gain, the others should lose. Multiply each by the weight `out[k][j]` first.',
      };
    const add = (f: (m: number, w: number) => number) => (b: (typeof BLAMED)[number]) =>
      b[1].reduce((sum, m, k) => sum + f(m, b[2][k][b[0]]), 0);
    const known = whichMistake(got, BLAMED, [
      {
        gives: () => 0,
        say: 'No hidden neuron takes any blame, so their small pictures never change. Only the last four neurons learn. Add `miss[k] * out[k][j]`.',
      },
      {
        gives: add((_, w) => w),
        say: 'This is only the sum of the weights: how wrong each rune was makes no difference. Multiply by `miss[k]`, so that a rune that was right (miss 0) sends back nothing.',
      },
      {
        gives: add((m, w) => -m * w),
        say: 'The sign is turned around, so the hidden neurons learn to make the mistake larger. Use `+=`.',
      },
      {
        gives: ([j, m, o]) => m[0] * o[0][j],
        say: 'Only the first rune counts. Move the `return` to the left, in line with `for`.',
      },
      {
        gives: ([j, m, o]) => m[3] * o[3][j],
        say: 'Only the last rune counts, because `=` replaces the total. Use `+=`.',
      },
    ]);
    return {
      right: false,
      say:
        known ??
        `For hidden neuron 1 I expected 0.8 × −2 − 0.3 × 1 − 0.4 × 3 − 0.1 × 0.5 = ${n(blameRight(...BLAMED[1]))}, and got ${n(got[1]!)}.`,
    };
  },
};

// ── 4. Training ──
const DOTS: Example[] = [
  [
    [
      [-0.5, -0.5],
      [0.5, -0.5],
    ],
    0,
  ],
  [
    [
      [0, 0.5],
      [0.5, 0],
    ],
    2,
  ],
];
/** A network small enough to write into a call: 2 hidden neurons that look at the whole glass. */
const SMALL: Net = [
  [Array(SIDE * SIDE + 1).fill(0.01), Array(SIDE * SIDE + 1).fill(0.02)],
  OUT.map((r) => r.map((w) => w / 10)),
];
const small = `[[[0.01] * ${SIDE * SIDE + 1}, [0.02] * ${SIDE * SIDE + 1}], ${py(SMALL[1])}]`;

const trainStep = (notebook: Notebook): BuildStep<RuneStageSpec> => ({
  id: '4',
  short: 'Train',
  title: 'Train it on your hand',
  task: [
    'Now the network learns from your drawings. Fill in the practice page: five of each rune, large and in the middle of the glass. It takes about a minute. If you skip it, you train on a borrowed page.',
    'Then write the line inside the loops: for each drawing, turn it into numbers with `pixels(drawing)` and let the network `learn` from it.',
    'When it has learned, play with it. Then draw a rune small, in a corner, and see what happens.',
  ],
  starter: `def train(net, drawings, passes):
    for p in range(passes):
        for drawing, rune in drawings:
            pass
    return net
`,
  solution: `def train(net, drawings, passes):
    for p in range(passes):
        for drawing, rune in drawings:
            net = learn(net, pixels(drawing), rune)
    return net
`,
  hints: [
    'You wrote `learn` in step 3. It takes the network, the picture and the right rune.',
    'The picture is `pixels(drawing)`. Keep what `learn` gives back: `net = learn(net, pixels(drawing), rune)`.',
  ],
  questions: [
    {
      q: 'How much does it learn from?',
      a: `Twenty drawings, ${PASSES} times each, for ${measured.weights.toLocaleString('en-US')} weights. That is over a hundred weights for every drawing, so it has more than enough room to learn your page by heart.`,
    },
    {
      q: 'Why does it read my page perfectly and then fail in the game?',
      a: `It learned which squares have ink on your practice page. A small rune in a corner puts ink in other squares, whose weights have never seen that rune. This is overfitting: perfect on what it studied, lost on the rest. Our ${measured.people} made-up hands got ${measured.plainOwn} of 100 on their own page and ${measured.plainWild} of 100 in the game.`,
    },
    {
      q: 'Would more training help?',
      a: `No. We let the same networks go on for ${MORE} passes instead of ${PASSES}, and in the game they still read ${measured.longerWild} of 100. They already know the page. Going over it again teaches nothing about corners.`,
    },
    {
      q: 'And more drawings?',
      a: `Not if they look like the first ones. With fifteen of each rune instead of five, all large and in the middle, it was ${measured.moreDrawingsWild} of 100. What is missing is variety. That is step 5.`,
    },
  ],
  get data() {
    return { net: fresh(), drawings: shuffled(notebook.page) };
  },
  calls: [
    `train(${small}, ${py(DOTS)}, 1)`,
    `train(${small}, ${py(DOTS)}, 3)`,
    `train(${small}, ${py(DOTS.slice(0, 1))}, 1)`,
  ],
  watch: 'train(net, drawings[:3], 1)',
  watchNote: 'A short training: three drawings, one time each.',
  stage: { show: 'train' },
  check(result, code) {
    const got = this.calls.map((c) => netOf(result, c));
    const want = [
      trainRight(SMALL, DOTS, 1),
      trainRight(SMALL, DOTS, 3),
      trainRight(SMALL, DOTS.slice(0, 1), 1),
    ];
    if (want.every((w, i) => same(got[i], w)))
      return {
        right: true,
        say: `Your network is learning ${notebook.own ? 'your hand' : 'the borrowed hand. Fill in the practice page and it will learn yours'}. Watch the two lines under the glass: one is the page it studies, the other is drawings it never sees. When it is done, play.`,
      };
    const habit = javaHabits(code);
    if (habit) return { right: false, say: habit };
    if (got.some((g) => g === null))
      return {
        right: false,
        say: 'I expected the network back. Is `return net` still there, and does your line keep what `learn` gives you in `net`?',
      };
    if (got.every((g) => same(g, SMALL)))
      return {
        right: false,
        say: 'The network is the same as before: `pass` does nothing. Call `learn` with the network, the picture and the right rune.',
      };
    if (same(got[1], want[0]))
      return {
        right: false,
        say: 'It makes one pass only. The `return` is inside the outer loop. Move it to the left, in line with the first `for`.',
      };
    if (got.every((g) => same(g, want[2])))
      return {
        right: false,
        say: 'It learns from the first drawing and stops. Move the `return` to the left, in line with the first `for`.',
      };
    return {
      right: false,
      say: 'The network learned something, but not each drawing with its own rune, once per pass. The line should be `net = learn(net, pixels(drawing), rune)`, inside both loops.',
    };
  },
});

// ── 5. Variety ──
const LINE: Drawing = [
  [-0.6, 0.2],
  [0.4, -0.8],
  [0.5, 0.3],
];
const MOVES: [size: number, right: number, down: number][] = [
  [0.5, 0.3, -0.2],
  [1, 0.25, 0.4],
  [0.8, 0, 0],
];
/** The points a call gave back, or null. */
function pointsOf(result: RunResult, call: string): Drawing | null {
  const got = result.calls[call];
  if (!got || !('value' in got) || !Array.isArray(got.value) || got.value.length !== LINE.length)
    return null;
  const ok = got.value.every(
    (p) => Array.isArray(p) && p.length === 2 && p.every((v) => typeof v === 'number'),
  );
  return ok ? (got.value as Drawing) : null;
}
type Move = (p: number, size: number, by: number) => number;
const SLIPS: { x: Move; y: Move; say: string }[] = [
  {
    x: (p) => p,
    y: (p) => p,
    say: 'Every version is the same as the original, so the network still studies the same 20 drawings. Multiply `x` and `y` by `size`, and add `right` and `down`.',
  },
  {
    x: (p, s) => p * s,
    y: (p, s) => p * s,
    say: 'The size changes, but the rune stays in the middle. Add `right` to the x and `down` to the y.',
  },
  {
    x: (p, _, by) => p + by,
    y: (p, _, by) => p + by,
    say: 'The rune moves, but it is always the same size. Multiply by `size` before you add.',
  },
  {
    x: (p, s, by) => (p + by) * s,
    y: (p, s, by) => (p + by) * s,
    say: 'You move first and shrink afterward, so a small rune moves less and hardly reaches the corners. Multiply first: `x * size + right`.',
  },
  {
    x: (p, s, by) => p * s + by,
    y: (p) => p,
    say: 'The x is right. The y needs the same: `y * size + down`.',
  },
  {
    x: (p) => p,
    y: (p, s, by) => p * s + by,
    say: 'The y is right. The x needs the same: `x * size + right`.',
  },
];
const varyStep = (notebook: Notebook): BuildStep<RuneStageSpec> => ({
  id: '5',
  short: 'Vary',
  title: 'Make twenty drawings into thousands',
  task: [
    'Your network needs to see runes in all sizes and places. You could draw for an hour, or let the code do it: a triangle that is smaller and further to the left is still fire.',
    'Every point of a drawing is a pair, `x` and `y`, and the middle of the glass is 0, 0. Multiply both by `size` to shrink the rune. Then add `right` to the x and `down` to the y to move it. `train_varied` is ready: in each pass it rolls the dice again, so the network never sees the same drawing twice.',
  ],
  starter: `def vary(drawing, size, right, down):
    return [(x, y) for x, y in drawing]


def train_varied(net, drawings, passes):
    for p in range(passes):
        new = [(vary(d, *dice()), rune) for d, rune in drawings]
        net = train(net, new, 1)
    return net
`,
  solution: `def vary(drawing, size, right, down):
    return [(x * size + right, y * size + down) for x, y in drawing]


def train_varied(net, drawings, passes):
    for p in range(passes):
        new = [(vary(d, *dice()), rune) for d, rune in drawings]
        net = train(net, new, 1)
    return net
`,
  hints: [
    'Change only the pair at the start of the line, `(x, y)`. The rest goes through all the points for you.',
    'The new x is `x * size + right`. The new y is built in the same way.',
  ],
  questions: [
    {
      q: 'Is that not cheating?',
      a: 'No, it is telling the network something you know and it does not: size and place do not change what a rune means. It is called data augmentation, and nearly everyone who trains networks on photos does it.',
    },
    {
      q: 'How much does it help?',
      a: `For our ${measured.people} made-up hands, from ${measured.plainWild} to ${measured.variedWild} of 100 in the game, with the same twenty drawings. Runes drawn by somebody else went from ${measured.plainOthers} to ${measured.variedOthers}: a stranger bends lines in ways your page never showed.`,
    },
    {
      q: 'Could I turn or flip them as well?',
      a: 'Turn them a little, yes. But only use changes that keep the meaning. If you turned fire upside down, would it still be fire? For photos of cats a mirror is fine. For the letters b and d it would teach the network nonsense.',
    },
    {
      q: 'Do larger models have this problem?',
      a: 'Yes. A model can do very well on examples like its training data and fail on something a little different. That is why you test on drawings, or texts, that it has never seen, and why they should look like the real use.',
    },
  ],
  get data() {
    return { net: fresh(), drawings: shuffled(notebook.page), drawing: LINE };
  },
  calls: MOVES.map((m) => `vary(${py(LINE)}, ${m.join(', ')})`),
  watch: 'vary(drawing, 0.5, 0.3, -0.2)',
  watchNote: 'A drawing of three points becomes half as large and moves right and up.',
  stage: { show: 'vary' },
  check(result, code) {
    const got = this.calls.map((c) => pointsOf(result, c));
    const by = (x: Move, y: Move) =>
      MOVES.every(([size, right, down], i) =>
        LINE.every(
          ([px, py], k) =>
            near(got[i]![k][0], x(px, size, right)) && near(got[i]![k][1], y(py, size, down)),
        ),
      );
    if (got.some((g) => g === null))
      return {
        right: false,
        say:
          javaHabits(code) ??
          'I expected a list with as many points as the drawing, each a pair of numbers. Keep the brackets: `[(…, …) for x, y in drawing]`.',
      };
    const right: Move = (p, s, d) => p * s + d;
    if (by(right, right))
      return {
        right: true,
        say: `One line, and twenty drawings become ${(20 * MORE).toLocaleString('en-US')}. The page is harder to learn now, so its line jumps around for a while, but watch the drawings it never sees. Then go back to the corridor and draw as small and as crooked as you like.`,
      };
    const habit = javaHabits(code);
    if (habit) return { right: false, say: habit };
    const crossed = MOVES.every(([size, r, d], i) =>
      LINE.every(
        ([px, py], k) => near(got[i]![k][0], px * size + d) && near(got[i]![k][1], py * size + r),
      ),
    );
    if (crossed)
      return {
        right: false,
        say: 'The two moves are swapped: `right` belongs to the x and `down` to the y.',
      };
    return {
      right: false,
      say:
        SLIPS.find((s) => by(s.x, s.y))?.say ??
        `With size 0.5, right 0.3 and down −0.2, the point (−0.6, 0.2) should land on (0, −0.1). Yours landed on (${got[0]![0].map(n).join(', ')}).`,
    };
  },
});

export function runeSpells(notebook: Notebook): BuildExercise<RuneStageSpec> {
  return {
    id: 'rune-spells',
    inks: {
      drawing: 'token',
      drawings: 'token',
      picture: 'token',
      inputs: 'token',
      rune: 'token',
      weights: 'param',
      net: 'param',
      hidden: 'param',
      out: 'param',
      seen: 'vector',
      sure: 'prob',
      surprise: 'grad',
      miss: 'grad',
      blame: 'grad',
    },
    given: GIVEN,
    steps: [neuronStep, surpriseStep, blameStep, trainStep(notebook), varyStep(notebook)],
    end: {
      title: 'You built a neural network from nothing',
      text: 'A neuron, a loss, backpropagation, a training loop and data augmentation: no library did any of it. The networks behind photo search or handwriting input have more layers and more data, and learn in the same way. Copied, the program comes with the ready-made functions and with your drawings, so it runs on your computer too.',
      get setup() {
        const page = shuffled(notebook.page).map(([d, rune]) => [
          d.map((p) => p.map((v) => Math.round(v * 1000) / 1000)),
          rune,
        ]);
        return [
          GIVEN,
          '# Each drawing: ([points on the glass, from -1 to 1], rune). 0 fire, 1 water, 2 bolt, 3 open.',
          `drawings = ${py(page)}`,
          '',
          '',
          'def new_net(size=16):',
          '    """Small random weights: a network that knows nothing."""',
          '    row = lambda n, by: [random.uniform(-by, by) for _ in range(n)] + [0]',
          '    return [[row(SIDE * SIDE, 0.2) for _ in range(size)], [row(size, 0.3) for _ in RUNES]]',
          '',
          '',
          `# After the functions below: net = train_varied(new_net(), drawings, ${MORE})`,
        ].join('\n');
      },
    },
  };
}
