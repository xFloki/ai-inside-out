/**
 * "Teach a ghost to drive like you": learning by imitation, in five steps. The learner drives a
 * lap, their Python trains a small model on it, and the model drives.
 *
 * ghost.test.ts runs every starter, solution and known mistake in real Python.
 */
import { fmt } from '@core/format';
import { near, num, type BuildExercise, type BuildStep } from '../exercise';
import type { RunResult } from '../python/python';
import { javaHabits } from '../teacher';
import type { Garage } from './garage.svelte';
import {
  PASSES,
  RATE,
  accuracy,
  chances,
  learn as learnOnce,
  pairOf,
  press as pressRight,
  scoresOf,
  shuffled,
  train as trainRight,
  type Pair,
  type Weights,
} from './learner';
import measured from './measured.json';
import type { Key } from './track';

/** What a step tells GhostStage.svelte. */
export interface GhostStageSpec {
  show: 'hand' | 'moment' | 'lap' | 'coach' | 'score';
}

/** Weights somebody typed in, for the first drive: turn to the side where the road goes on. */
export const HAND: Weights = [
  [1, 3, 0, -3, -1, 0, 0, 0, 0, 0],
  [0, 0, 1, 0, 0, 0, 0, 0, 0, 0],
  [-1, -3, 0, 3, 1, 0, 0, 0, 0, 0],
];
export const BLANK: Weights = [0, 1, 2].map(() => Array(10).fill(0));
/** A bend to the left, one to the right, and a straight. */
export const VIEWS: Pair[] = [
  [[0.3, 0.6, 0.4, 0.2, 0.15, 0, 0, 0, 0, 1], 0],
  [[0.15, 0.2, 0.4, 0.6, 0.3, 0, 0, 0, 0, 1], 2],
  [[0.2, 0.3, 1, 0.3, 0.2, 0, 0, 0, 0, 1], 1],
];
/** What a training call may cost, in lines of the learner's code. */
export const LINES = 1_500_000;

export const GIVEN = `import math

KEYS = ["left", "straight", "right"]
RATE = ${RATE}


def score(row, view):
    """How much one row of weights likes what the car sees: multiply in pairs, add up."""
    return sum(w * v for w, v in zip(row, view))


def chances(scores):
    """Turns three scores into three chances that add up to 1 (softmax)."""
    grown = [math.exp(s - max(scores)) for s in scores]
    return [g / sum(grown) for g in grown]


def nudge(row, view, amount):
    """Moves a row of weights so that its score for this view goes up (or down)."""
    return [w + amount * v for w, v in zip(row, view)]


def blank(moments):
    """Three rows of zeros, one weight for each number in a view."""
    return [[0.0] * len(moments[0][0]) for _ in KEYS]
`;

const py = (value: unknown) => JSON.stringify(value);
const n = (x: number) => fmt(x, 2);
const KEY_NAMES = ['left', 'straight', 'right'];

/** The rows of weights a call gave back, or null if it gave anything else. */
function rows(result: RunResult, call: string): Weights | null {
  const got = result.calls[call];
  if (!got || !('value' in got) || !Array.isArray(got.value) || got.value.length !== 3) return null;
  const ok = got.value.every(
    (r) => Array.isArray(r) && r.length > 0 && r.every((v) => typeof v === 'number'),
  );
  return ok ? (got.value as Weights) : null;
}
const same = (a: Weights | null, b: Weights) =>
  a !== null &&
  a.length === b.length &&
  a.every((row, i) => row.length === b[i].length && row.every((v, k) => near(v, b[i][k])));

const pressStep: BuildStep<GhostStageSpec> = {
  id: '1',
  short: 'Press',
  title: 'You drive, then your program drives',
  task: [
    'Drive first. Press ← or → on your keyboard, or “Drive the car” on the road. The yellow car is yours. Your ghost will learn from this lap later.',
    'Then let a program drive. Press Run, and this function takes a green car. Ten times a second it gets what the car sees, the `view`, and answers with a key: 0 is left, 1 is straight on, 2 is right.',
    'It is not finished. The last line always answers 0, so the green car keeps turning left and leaves the road. `scores` holds one number for each key, and the best key has the highest. Change the last line so that it gives back the position of the highest score.',
  ],
  starter: `def press(view, weights):
    # left, straight, right
    scores = [score(w, view) for w in weights]
    return 0
`,
  solution: `def press(view, weights):
    # left, straight, right
    scores = [score(w, view) for w in weights]
    return scores.index(max(scores))
`,
  hints: [
    '`max(scores)` is the highest score. You want to know where it is in the list, not how high it is.',
    '`scores.index(something)` gives the position of `something` in the list.',
  ],
  questions: [
    {
      q: 'What does the car see?',
      a: 'Ten numbers: how far the road goes in five directions, how close a sheep is in four directions, and a 1. There are no sheep yet, so those four are 0. `weights` has a row of ten numbers for each key, and `score` compares a row with the view.',
    },
    {
      q: 'Is this a neural network?',
      a: 'The smallest kind: one layer, 30 weights, no hidden layer. A network with more layers would do more work between the view and the scores, and end in the same way, with one score per answer. A language model also ends like this, with one score for each token it knows.',
    },
    {
      q: 'What is the 1 in the view for?',
      a: 'It is always there, so its weight counts in every situation. A key can be likely in general, whatever the car sees. In other lessons this is the bias.',
    },
    {
      q: 'Who chose these first weights?',
      a: 'We typed them in by hand: turn to the side where the road goes on. In step 3 your own driving replaces them.',
    },
  ],
  // A bend to the right, where the unfinished code is wrong. In one to the left, 0 would be right.
  data: { weights: HAND, view: VIEWS[1][0] },
  calls: VIEWS.map(([view]) => `press(${py(view)}, ${py(HAND)})`),
  watch: 'press(view, weights)',
  watchNote:
    'The car asks once, in a bend to the right. A good answer here is 2, the key for right.',
  stage: { show: 'hand' },
  pictureFirst: true,
  check(result, code) {
    const got = this.calls.map((c) => num(result, c));
    const want = VIEWS.map(([view]) => pressRight(view, HAND));
    if (want.every((k, i) => got[i] === k))
      return {
        right: true,
        say: 'It drives. The car asks your function ten times a second, and your answer is the key it holds down. We chose these weights by hand. Next you will let a program find them.',
      };
    if (got.every((g) => g === null))
      return {
        right: false,
        say: 'Your function gave back no single number. The car needs 0, 1 or 2: the position of the highest score, not the list of scores.',
      };
    const habit = javaHabits(code);
    if (habit) return { right: false, say: habit };
    if (got.every((g) => g === 0))
      return {
        right: false,
        say: 'It runs, but it is not finished: `return 0` means “press left”, whatever the car sees. That is why the green car turns left and leaves the road. Put the position of the highest score there.',
      };
    const scores = VIEWS.map(([view]) => scoresOf(view, HAND));
    if (got.every((g, i) => g !== null && near(g, Math.max(...scores[i]))))
      return {
        right: false,
        say: `That is the highest score itself, ${n(got[0]!)} for the first view. The car needs its position in the list: 0, 1 or 2.`,
      };
    if (got.every((g, i) => g === scores[i].indexOf(Math.min(...scores[i]))))
      return {
        right: false,
        say: 'It picks the key with the lowest score, so the car turns away from the road. You want `max`.',
      };
    return {
      right: false,
      say: `In a bend to the left the scores are ${scores[0].map(n).join(', ')}, so the answer should be 0. For the three views I tried I expected ${want.join(', ')} and got ${got.map((g) => (g === null ? 'nothing' : n(g))).join(', ')}.`,
    };
  },
};

const LEARN_CALLS: [Pair, Weights][] = [
  [VIEWS[0], BLANK],
  [VIEWS[1], HAND],
];
type Slip = (sure: number, wanted: number) => number;
const withSlip = ([[view, key], weights]: [Pair, Weights], slip: Slip): Weights => {
  const sure = chances(scoresOf(view, weights));
  return weights.map((row, k) =>
    row.map((w, i) => w + RATE * slip(sure[k], k === key ? 1 : 0) * view[i]),
  );
};
const SLIPS: { slip: Slip; say: string }[] = [
  {
    slip: () => 0,
    say: 'Nothing changed: `miss` is still 0 for every key. It is what you wanted minus what the model gave: `wanted - sure[k]`.',
  },
  {
    slip: (sure) => -sure,
    say: 'All three keys go down, also the one you pressed, because `wanted` is always 0. It should be 1 for the key you pressed: `1 if k == key else 0`.',
  },
  {
    slip: (sure, wanted) => sure - wanted,
    say: 'The sign is the wrong way round. The key you pressed becomes less likely, so this ghost learns to do anything except what you did. Use `wanted - sure[k]`.',
  },
  {
    slip: (_, wanted) => wanted,
    say: 'It pushes up the key you pressed and never pushes the others down. Take the chance the model already gave into account: `wanted - sure[k]`. A key it already knows then needs almost no push.',
  },
  {
    slip: (sure, wanted) => 1 - wanted - sure,
    say: '`wanted` is 1 for the two keys you did not press. Turn it around: `1 if k == key else 0`.',
  },
];
const learnStep: BuildStep<GhostStageSpec> = {
  id: '2',
  short: 'Learn',
  title: 'Learn from one key',
  task: [
    'Here is one moment of a lap: what the car saw, and the key a person pressed. The model gives each key a chance. You want the chance of that key to go up, and the other two to go down.',
    'Two lines to fix. `wanted` is 1 for the key that was pressed and 0 for the others. `miss` is what you wanted minus the chance the model gave, `sure[k]`. `nudge` does the rest.',
  ],
  starter: `def learn(view, key, weights):
    scores = [score(w, view) for w in weights]
    sure = chances(scores)
    for k in range(3):
        wanted = 0
        miss = 0
        push = RATE * miss
        weights[k] = nudge(weights[k], view, push)
    return weights
`,
  solution: `def learn(view, key, weights):
    scores = [score(w, view) for w in weights]
    sure = chances(scores)
    for k in range(3):
        wanted = 1 if k == key else 0
        miss = wanted - sure[k]
        push = RATE * miss
        weights[k] = nudge(weights[k], view, push)
    return weights
`,
  hints: [
    'Python writes a choice in one line as `a if test else b`.',
    '`wanted = 1 if k == key else 0`. If the model was 20% sure of a key you did press, the miss is 1 − 0.2 = 0.8.',
  ],
  questions: [
    {
      q: 'Is this gradient descent?',
      a: 'Yes. The loss is cross-entropy, how surprised the model is by the key you pressed. Its slope for one weight works out to be `sure - wanted` times the input, so a step downhill is `wanted - sure` times the input. That is your line.',
    },
    {
      q: 'What does this have to do with ChatGPT?',
      a: 'A language model starts its training with this same rule. It sees some text, gives every possible next token a chance, and the token a person really wrote is pushed up. Your three keys are a vocabulary of three.',
    },
  ],
  data: { view: VIEWS[0][0], key: 0, weights: BLANK },
  calls: LEARN_CALLS.map(([[view, key], w]) => `learn(${py(view)}, ${key}, ${py(w)})`),
  watch: 'learn(view, key, [row[:] for row in weights])',
  watchNote: 'One moment of a lap: the road bends to the left, and the person pressed left, key 0.',
  stage: { show: 'moment' },
  check(result, code) {
    const got = this.calls.map((c) => rows(result, c));
    if (LEARN_CALLS.every(([[view, key], w], i) => same(got[i], learnOnce(view, key, w))))
      return {
        right: true,
        say: 'That is learning: one small push toward what a person did. Pick a moment under the picture and press “Learn it once more” a few times. The model gets surer each time, and the pushes get smaller.',
      };
    const habit = javaHabits(code);
    if (habit) return { right: false, say: habit };
    if (got.some((g) => g === null))
      return {
        right: false,
        say: 'I expected the three rows of weights back. Keep `return weights` at the end, in line with `for`.',
      };
    const first = LEARN_CALLS.every(
      ([pair, w], i) =>
        got[i]![0].every((v, k) => near(v, learnOnce(...pair, w)[0][k])) &&
        same([got[i]![1], got[i]![2], []], [w[1], w[2], []]),
    );
    if (first)
      return {
        right: false,
        say: 'Only the first key learned something. The `return` is inside the loop, so it ends after one turn. Move it to the left, in line with `for`.',
      };
    const known = SLIPS.find(({ slip }) =>
      LEARN_CALLS.every((c, i) => same(got[i], withSlip(c, slip))),
    );
    return {
      right: false,
      say:
        known?.say ??
        'The weights moved, but not by the right amount. With a blank model every key has a chance of 0.33, so the miss should be 0.67 for the key that was pressed and −0.33 for the other two. Press “Watch it run” and compare.',
    };
  },
};

const FEW: Pair[] = [...VIEWS, [[0.4, 0.7, 0.3, 0.2, 0.1, 0, 0, 0, 0, 1], 0]];

function trainStep(garage: Garage): BuildStep<GhostStageSpec> {
  return {
    id: '3',
    short: 'Train',
    title: 'Train on your lap',
    task: [
      'Your ghost learns from a lap. If you drove one in step 1, it is here. If not, press ← or → to drive one now, about 23 seconds, or use the borrowed one. Every tenth of a second is one moment: a `view` and the `key` you held.',
      'Then write the line inside the loop: `learn` from each moment. The loop goes through the whole lap several times. After that, your ghost drives.',
    ],
    starter: `def train(moments, passes):
    weights = blank(moments)
    for p in range(passes):
        for view, key in moments:
            pass
    return weights
`,
    solution: `def train(moments, passes):
    weights = blank(moments)
    for p in range(passes):
        for view, key in moments:
            weights = learn(view, key, weights)
    return weights
`,
    hints: [
      'You wrote the function you need in step 2. Replace `pass`, which means “do nothing”.',
      'Call `learn` with `view`, `key` and `weights`, and keep what it gives back in `weights`.',
    ],
    questions: [
      {
        q: 'How much does it learn from?',
        a: `One lap is about ${measured.moments.lap} moments. The loop goes over them ${PASSES} times, in a shuffled order. Large models need so much more because their world is larger than this road.`,
      },
      {
        q: 'Does anyone really do this?',
        a: 'Yes. It is called imitation learning, or behavior cloning. Around 1990 a project named ALVINN taught a small network to steer a van by letting it watch a person drive. Robot arms learn from people who guide them. The Forza racing games have “Drivatars”, opponents that learn from how you and your friends drive.',
      },
      {
        q: 'Why shuffle the moments?',
        a: 'Neighboring moments look alike. In the order of the lap, the ghost would learn from one long bend and then from one long straight, and what it saw last would weigh the most.',
      },
    ],
    get data() {
      return { moments: shuffled(garage.lap.map(pairOf)) };
    },
    calls: [`train(${py(FEW)}, 1)`, `train(${py(FEW)}, 3)`, `train(${py(FEW.slice(0, 1))}, 1)`],
    watch: 'train(moments[:3], 1)',
    watchNote: 'A short training: three moments of the lap, one time each.',
    stage: { show: 'lap' },
    check(result, code) {
      const got = this.calls.map((c) => rows(result, c));
      const want = [trainRight(FEW, 1), trainRight(FEW, 3), trainRight(FEW.slice(0, 1), 1)];
      if (want.every((w, i) => same(got[i], w)))
        return {
          right: true,
          say: `Your ghost is on the road. It has 30 weights, and all it knows comes from ${garage.lap.length} moments of ${garage.ownLap ? 'your driving' : 'the borrowed lap. Drive one yourself and it will drive like you'}. We tried this with ${measured.drivers} simulated drivers: after one lap each, every ghost got round.`,
        };
      const habit = javaHabits(code);
      if (habit) return { right: false, say: habit };
      if (got.some((g) => g === null))
        return {
          right: false,
          say: 'I expected three rows of weights back. Is `return weights` still there, and does your line keep what `learn` gives back?',
        };
      if (got.every((g) => g!.every((row) => row.every((v) => v === 0))))
        return {
          right: false,
          say: 'All the weights are still 0, so all scores are equal and the ghost always presses the first key, left. `pass` does nothing: call `learn(view, key, weights)` there.',
        };
      if (same(got[1], want[0]))
        return {
          right: false,
          say: 'It learns from one pass only. The `return` is inside the outer loop. Move it to the left, in line with the first `for`.',
        };
      return {
        right: false,
        say: 'The ghost learned something, but not from each moment once per pass. The line should be `weights = learn(view, key, weights)`, inside both loops.',
      };
    },
  };
}

const SOME: Pair[] = FEW.slice(0, 2);
const FIXES: Pair[] = [
  [[0.3, 0.6, 0.4, 0.2, 0.15, 0.1, 0.6, 0.4, 0, 1], 2],
  [[0.2, 0.3, 1, 0.3, 0.2, 0, 0.3, 0.7, 0.2, 1], 0],
];
function coachStep(garage: Garage): BuildStep<GhostStageSpec> {
  const { sheep, moreLaps, coachedOnce, onlySheep } = measured.finishes;
  return {
    id: '4',
    short: 'Coach',
    title: 'Take the wheel',
    task: [
      'Now there are sheep on the road, and your ghost has never seen one. Watch what happens at the first.',
      'Then press “Coach it”. The ghost drives, and whenever you press a key, you have the wheel. Steer around the sheep and let go. Those moments are your `corrections`. In the code, train on both lists: the lap and the corrections. Two lists are joined with `+`.',
    ],
    starter: `def coach(moments, corrections, passes):
    return train(moments, passes)
`,
    solution: `def coach(moments, corrections, passes):
    return train(moments + corrections, passes)
`,
    hints: [
      '`[1, 2] + [3]` is `[1, 2, 3]`.',
      'The first thing you hand to `train` should be `moments + corrections`.',
    ],
    questions: [
      {
        q: 'Why did it not even try to turn?',
        a: 'Look at the four sheep columns in the table of weights: they are exactly 0. On your lap those inputs were always 0, and a weight moves by the miss times its input. So the ghost sees the sheep and gives it no importance.',
      },
      {
        q: 'Would a longer first lap have helped?',
        a: `Not without sheep on it. We gave ${measured.drivers} simulated drivers three more laps on the empty road, and ${moreLaps} of 100 ghosts got past the sheep. After one coached lap it was ${coachedOnce} of 100.`,
      },
      {
        q: 'Does this method have a name?',
        a: 'Yes, DAgger, short for dataset aggregation: let the learner act, let the expert correct it where it ends up, add that to the data, train again. It was published in 2011. Taking the wheel only when needed is a later version of it.',
      },
    ],
    get data() {
      return {
        moments: shuffled(garage.lap.map(pairOf)),
        corrections: shuffled(garage.fixes.map(pairOf)),
      };
    },
    calls: [`coach(${py(SOME)}, ${py(FIXES)}, 2)`],
    watch: 'coach(moments[:2], corrections[:1], 1)',
    watchNote: 'A short one: two moments of the lap and one correction.',
    stage: { show: 'coach' },
    check(result, code) {
      const got = rows(result, this.calls[0]);
      const either = [
        [...SOME, ...FIXES],
        [...FIXES, ...SOME],
      ];
      if (either.some((all) => same(got, trainRight(all, 2))))
        return {
          right: true,
          say: `Now the sheep columns have weights. ${garage.ownFixes ? `You took the wheel for ${garage.ownFixes.length} moments` : 'These are borrowed corrections; coach it yourself and yours take their place'}. Watch the ghost. If it still meets a sheep, coach it again: each round adds to what it knows. With our simulated drivers, ${sheep} of 100 ghosts passed the sheep before coaching and ${coachedOnce} of 100 after one lap of it.`,
        };
      const habit = javaHabits(code);
      if (habit) return { right: false, say: habit };
      if (got === null)
        return {
          right: false,
          say: 'I expected three rows of weights back. Hand both lists to `train` and return what it gives you.',
        };
      if (same(got, trainRight(SOME, 2)))
        return {
          right: false,
          say: 'It trains on the first lap only, where there was no sheep, so the sheep weights stay at 0 and the ghost drives into the first one again. Add `corrections`.',
        };
      if (same(got, trainRight(FIXES, 2)))
        return {
          right: false,
          say: `It trains on the corrections only and throws your first lap away. Sometimes that is enough: ${onlySheep} of 100 simulated ghosts got round this way, against ${coachedOnce} with both lists. Keep both.`,
        };
      return {
        right: false,
        say: 'Join the two lists with `+` and train once on the result, with the same number of `passes`.',
      };
    },
  };
}

const ASKED: Pair[] = [...VIEWS, [VIEWS[0][0], 1], [VIEWS[1][0], 0]];
function scoreStep(garage: Garage): BuildStep<GhostStageSpec> {
  const { coachedOnce, lastSheep } = measured.finishes;
  return {
    id: '5',
    short: 'Score',
    title: 'Trust the score, or the road?',
    task: [
      'So far you judged the ghost by watching it. Now give it a score: the share of moments in which it presses the same key as you. Count the hits in `right`.',
      'Then use the score to choose. The picture trains a second ghost with the same code and one more thing in its view: the key that was down a moment before. Which one would you let drive?',
    ],
    starter: `def accuracy(moments, weights):
    right = 0
    for view, key in moments:
        guess = press(view, weights)
        right += 0
    return right / len(moments)
`,
    solution: `def accuracy(moments, weights):
    right = 0
    for view, key in moments:
        guess = press(view, weights)
        if guess == key:
            right += 1
    return right / len(moments)
`,
    hints: [
      'Add 1 only when `guess` and `key` are the same.',
      'A comparison in Python has two equals signs: `if guess == key:`.',
    ],
    questions: [
      {
        q: 'Why does knowing the last key hurt?',
        a: `You hold a key for a while, so the last key is usually the next one too. Copying it scores well without looking at the road. But when the ghost drives, the last key is its own, not yours, so it copies itself. In our simulation people repeated their last key ${measured.repeats.people}% of the time and this ghost ${measured.repeats.last}%. It changes its mind too late.`,
      },
      {
        q: 'Is it always worse?',
        a: `No, and that is why you test it. With the last key, ${lastSheep} of 100 simulated ghosts got past the sheep, against ${coachedOnce} without it. Yours may be one of the lucky ones. On average the score went up, from ${measured.accuracy.plainNew}% to ${measured.accuracy.lastNew}% on laps they had never seen.`,
      },
      {
        q: 'How would I choose, then?',
        a: 'Measure what you care about. Here that is finishing a lap, so let each ghost drive and count. The same goes for a chatbot or an agent: a good score on single answers does not tell you how a whole task ends.',
      },
    ],
    get data() {
      return { moments: shuffled([...garage.lap, ...garage.fixes].map(pairOf)), weights: HAND };
    },
    calls: [`accuracy(${py(ASKED)}, ${py(HAND)})`, `accuracy(${py(VIEWS)}, ${py(HAND)})`],
    watch: 'accuracy(moments[:4], weights)',
    watchNote: 'Four moments: how often does the ghost press the same key as you?',
    stage: { show: 'score' },
    check(result, code) {
      const got = this.calls.map((c) => num(result, c));
      const want = [accuracy(ASKED, HAND), accuracy(VIEWS, HAND)];
      if (want.every((w, i) => got[i] !== null && near(got[i]!, w)))
        return {
          right: true,
          say: 'Now both ghosts have a score under the picture. Guess which one drives better, and then let them race.',
        };
      const habit = javaHabits(code);
      if (habit) return { right: false, say: habit };
      if (got.some((g) => g === null))
        return { right: false, say: 'I expected one number between 0 and 1.' };
      const [a, b] = got as number[];
      if (a === 0 && b === 0)
        return {
          right: false,
          say: 'The score is 0, because nothing is ever added to `right`. Add 1 when `guess == key`.',
        };
      if (a === 1 && b === 1)
        return {
          right: false,
          say: 'Every moment counts as a hit, whatever the ghost pressed. Add 1 only if `guess == key`.',
        };
      if (near(a, 1 - want[0]) && near(b, 1 - want[1]))
        return {
          right: false,
          say: 'You count the misses. Count the moments in which the two keys are equal, with `==`.',
        };
      if (near(a, 1 / 5) && near(b, 1 / 3))
        return {
          right: false,
          say: 'It stops after the first moment. Move the `return` to the left, in line with `for`.',
        };
      if (near(a, 5 * want[0]) && near(b, 3 * want[1]))
        return {
          right: false,
          say: 'That is the number of hits. Divide it by the number of moments.',
        };
      return {
        right: false,
        say: `Of these five moments the ghost gets ${Math.round(want[0] * 5)} right, so the score should be ${n(want[0])}. Yours is ${n(a)}.`,
      };
    },
  };
}

export function ghostDriver(garage: Garage): BuildExercise<GhostStageSpec> {
  return {
    id: 'ghost-driver',
    inks: {
      view: 'token',
      key: 'token',
      moments: 'token',
      corrections: 'token',
      weights: 'param',
      row: 'param',
      scores: 'prob',
      sure: 'prob',
      guess: 'prob',
      press: 'prob',
      miss: 'grad',
      learn: 'grad',
    },
    given: GIVEN,
    steps: [pressStep, learnStep, trainStep(garage), coachStep(garage), scoreStep(garage)],
    end: {
      title: 'You taught a car by showing it',
      text: 'Nobody wrote a rule for bends or for sheep. The ghost knows what you showed it, it is lost where you showed it nothing, and it gets better where you correct it. Copied, the program comes with the ready-made functions and with your moments, so it runs on your computer too.',
      get setup() {
        const list = (name: string, pairs: Pair[]) => `${name} = ${py(pairs)}`;
        return [
          GIVEN,
          '# Each moment: ([five beams, four sheep sectors, 1], key). 0 is left, 1 straight, 2 right.',
          list('moments', shuffled(garage.lap.map(pairOf))),
          list('corrections', shuffled(garage.fixes.map(pairOf))),
        ].join('\n');
      },
    },
  };
}
export { KEY_NAMES };
export type { Key };
