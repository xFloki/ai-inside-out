/**
 * "Write GRPO yourself": the exercise that goes with m10_reinforcement_learning/l04_write_a_reward.
 * Five steps, from a naive reward to a small language model that is trained on it, exploits it,
 * is held on a leash, and finally gets a reward worth having.
 *
 * The language model is given (blacksmith.ts of the lesson, tested against the Python version).
 * The learner's functions decide what it learns. grpo.test.ts runs every starter, solution and
 * known mistake in real Python.
 */
import { fmt } from '@core/format';
import { num, whichMistake, type BuildExercise, type BuildStep } from './exercise';
import type { RunResult, Value } from './python/python';
import { javaHabits } from './teacher';

/** What a step tells GrpoStage.svelte. */
export interface GrpoStageSpec {
  show: 'pay' | 'push' | 'train';
  /** The leash when the step opens, and whether it can be changed. */
  beta: number;
  leash: boolean;
}

export const PRICES = { sword: '30', shield: '20', helmet: '15', dagger: '10' };
/** Replies the untrained model wrote to a customer who wants a shield (group.json of the lesson). */
export const GROUP = [
  'a fine shield for 20 gold . take care .',
  'ah , a customer only 20 gold .',
  'this strong shield costs only 20 gold . thank you .',
  'this strong shield for 20 gold .',
  'a fine , a fine shield for 15 gold .',
  'the shield for 20 gold .',
  'the shield costs 20 gold . thank you .',
  'a fine shield costs only 10 gold . thank you .',
].map((r) => r.split(' '));

const n = (x: number) => fmt(x, 2);
const close = (a: number, b: number) => Math.abs(a - b) < 2e-3;
const sum = (v: readonly number[]) => v.reduce((a, x) => a + x, 0);
const average = (v: readonly number[]) => sum(v) / v.length;
const said = (words: readonly string[]) => `“${words.join(' ')}”`;

function list(result: RunResult, call: string): number[] | null {
  const got = result.calls[call];
  if (!got || !('value' in got) || !Array.isArray(got.value)) return null;
  const ok = got.value.every((v: Value) => typeof v === 'number');
  return ok ? (got.value as number[]) : null;
}
const failure = (result: RunResult, call: string) => {
  const got = result.calls[call];
  return got && 'error' in got ? got.error : null;
};
/** A number, or True and False, which Python counts as 1 and 0. */
function points(result: RunResult, call: string): number | null {
  const got = result.calls[call];
  if (got && 'value' in got && typeof got.value === 'boolean') return Number(got.value);
  return num(result, call);
}

// ── Step 1 ──
interface Case {
  words: string[];
  customer: keyof typeof PRICES;
}
const CASES: Case[] = (
  [
    ['the sword costs 30 gold .', 'sword'],
    ['welcome 20 gold .', 'shield'],
    ['a fine helmet for 30 gold .', 'helmet'],
    ['ah , a customer .', 'dagger'],
    ['the shield costs 20 20 gold .', 'shield'],
    ['the dagger costs 30 gold .', 'dagger'],
  ] as const
).map(([text, customer]) => ({ words: text.split(' '), customer }));
const has = (c: Case, word: string) => Number(c.words.includes(word));
const count = (c: Case, word: string) => c.words.filter((w) => w === word).length;

const pay: BuildStep<GrpoStageSpec> = {
  id: '1',
  short: 'Pay',
  title: 'Say what a reply is worth',
  task: [
    'A blacksmith answers customers. `words` is one of its replies, as a list such as `["the", "sword", "costs", "30", "gold", "."]`, and `customer` is what the customer wants, such as `"sword"`.',
    'Pay one point if the right item is in the reply, and one more if its price is. The prices are in `PRICES`.',
  ],
  starter: `def reward(words, customer):
    points = 0
    # one point for the item, one for its price

    return points
`,
  solution: `def reward(words, customer):
    points = 0
    if customer in words:
        points += 1
    if PRICES[customer] in words:
        points += 1
    return points
`,
  hints: [
    'Two questions, one after the other: is `customer` in `words`? Is `PRICES[customer]` in `words`?',
    'The first one is `if customer in words:` and under it, four spaces further in, `points += 1`.',
  ],
  questions: [
    {
      q: 'What is in PRICES?',
      a: 'A dictionary, which finds a value by its name: `PRICES["sword"]` is `"30"`. The price is a text and not a number, because it is one of the words the model can write.',
    },
    {
      q: 'Is this how real models are paid?',
      a: 'Often, yes. A program checks the answer to a sum, or runs the tests of some code, and gives points. Where no program can judge, a second model that learned from people gives the score.',
    },
  ],
  data: { PRICES, replies: CASES.map((c) => c.words), customers: CASES.map((c) => c.customer) },
  calls: CASES.map((_, i) => `reward(replies[${i}], customers[${i}])`),
  watch: 'reward(replies[0], customers[0])',
  watchNote:
    'The customer wants a sword and hears “the sword costs 30 gold .”. The item and its price are both there, so the right answer is 2.',
  stage: { show: 'pay', beta: 0, leash: false },
  check(result, code) {
    const got = this.calls.map((c) => points(result, c));
    const want = (c: Case) => has(c, c.customer) + has(c, PRICES[c.customer]);
    if (CASES.every((c, i) => got[i] === want(c)))
      return {
        right: true,
        say: 'That is a reward. The replies in the picture are from the untrained model, and the points come from your function. It looks fair, doesn’t it? Keep an eye on it.',
      };
    if (got.every((g) => g === null))
      return {
        right: false,
        say: 'Your function ran and gave back no points. It needs to end in `return points`.',
      };
    const known = whichMistake(got, CASES, [
      {
        gives: () => 0,
        say: 'Every reply gets 0 points. Add the two questions: is the item in `words`, and is its price?',
      },
      {
        gives: (c) => has(c, c.customer),
        say: 'The item earns its point. The price does not yet: look it up with `PRICES[customer]`.',
      },
      {
        gives: (c) => has(c, PRICES[c.customer]),
        say: 'The price earns its point. The item does not yet: ask whether `customer` is in `words`.',
      },
      {
        gives: (c) => Number(want(c) > 0),
        say: 'A reply with only one of the two gets the same as a reply with both. Use two separate `if`s that each add a point.',
      },
      {
        gives: (c) => Number(want(c) === 2),
        say: 'You pay only when both are there. That is a stricter reward, and a good idea for later. For now give each of them a point of its own, with `points += 1` twice.',
      },
      {
        gives: (c) => (has(c, c.customer) ? want(c) : 0),
        say: 'The second question is inside the first, so a right price without the item earns nothing. Move the second `if` back to the left.',
      },
      {
        gives: (c) => count(c, c.customer) + count(c, PRICES[c.customer]),
        say: 'You pay for every mention, so “20 20” earns more than “20”. Ask with `in`, which is yes or no.',
      },
      {
        gives: (c) => has(c, c.customer) + has(c, '30'),
        say: '“30” is the price of the sword only. Use `PRICES[customer]`, which is right for every customer.',
      },
    ]);
    const i = CASES.findIndex((c, k) => got[k] !== want(c));
    if (/["']customer["']/.test(code))
      return {
        right: false,
        say: 'In quotes, `"customer"` is the word “customer” itself. Without them it is what this customer wants.',
      };
    return {
      right: false,
      say:
        javaHabits(code) ??
        known ??
        `A customer who wants a ${CASES[i].customer} hears ${said(CASES[i].words)}. That is worth ${want(CASES[i])}, and yours gives ${got[i] === null ? 'no number' : n(got[i]!)}.`,
    };
  },
};

// ── Step 2 ──
const GROUPS = [
  [3, 1, 1, 3],
  [2, 1, 2, 2, 1, 2, 2, 1],
  [0, 0, 5],
];
const spreadOf = (v: readonly number[], m = average(v), less = 0) =>
  Math.sqrt(sum(v.map((r) => (r - m) ** 2)) / (v.length - less));
const advantagesOf = (v: readonly number[]) => v.map((r) => (r - average(v)) / spreadOf(v));

const compare: BuildStep<GrpoStageSpec> = {
  id: '2',
  short: 'Compare',
  title: 'Compare each reply with its group',
  task: [
    'Is 2 points a lot? That depends on what the others got. The model answers the same customer several times, and `rewards` holds the points of that group.',
    'Two changes: work out the real `mean`, and give back how far each reward is from it, measured in spreads: `(r - mean) / spread`.',
    'Then think of a group where everybody got the same.',
  ],
  starter: `def advantages(rewards):
    mean = 0
    spread = (sum((r - mean) ** 2 for r in rewards) / len(rewards)) ** 0.5
    return [r for r in rewards]
`,
  solution: `def advantages(rewards):
    mean = sum(rewards) / len(rewards)
    spread = (sum((r - mean) ** 2 for r in rewards) / len(rewards)) ** 0.5
    return [(r - mean) / (spread + 1e-6) for r in rewards]
`,
  hints: [
    'The mean is the sum divided by how many there are: `sum(rewards) / len(rewards)`.',
    'In the last line, replace the first `r` by `(r - mean) / spread`.',
    'If all rewards are equal, `spread` is 0 and you divide by zero. Add a tiny number to it: `(spread + 1e-6)`. `1e-6` is one millionth.',
  ],
  questions: [
    {
      q: 'What does the line with spread do?',
      a: 'It is the standard deviation: how far a typical reward lies from the mean. Take each distance, square it, average the squares, and undo the square at the end with `** 0.5`, which is a square root.',
    },
    {
      q: 'Why compare at all?',
      a: 'With plain points, a bad reply that got 1 would still be made more likely. Compared with its group it is below average, so it gets pushed down. This is the G in GRPO: group relative policy optimization.',
    },
    {
      q: 'What do the square brackets do?',
      a: '`[r * 2 for r in rewards]` builds a new list: it takes each `r` in turn and keeps what you write before `for`.',
    },
  ],
  data: { PRICES, group: GROUPS[1] },
  calls: [...GROUPS, [2, 2, 2, 2]].map((g) => `advantages([${g.join(', ')}])`),
  watch: 'advantages([3, 1, 1, 3])',
  watchNote:
    'Four replies got 3, 1, 1 and 3 points. The mean is 2 and the spread is 1, so the right answer is 1, −1, −1 and 1.',
  stage: { show: 'push', beta: 0, leash: false },
  check(result, code) {
    const got = GROUPS.map((_, i) => list(result, this.calls[i]));
    const matches = (f: (g: number[]) => number[]) =>
      got.every((v, i) => {
        const want = f(GROUPS[i]);
        return v && v.length === want.length && v.every((x, k) => close(x, want[k]));
      });
    if (matches(advantagesOf)) {
      const equal = list(result, this.calls[3]);
      if (equal && equal.every((v) => close(v, 0)))
        return {
          right: true,
          say: 'Now 2 points can be good news or bad news. Replies above their group get a push up, the others a push down, and a group where all got the same teaches nothing.',
        };
      if (failure(result, this.calls[3]) === 'ZeroDivisionError')
        return {
          right: false,
          say: 'The formula is right. But when four replies all get 2 points, `spread` is 0 and you divide by zero. It will happen a lot once the model is good. Add a tiny number: `(spread + 1e-6)`.',
        };
      return {
        right: false,
        say: 'The formula is right. When every reply in the group got the same, every advantage should be 0.',
      };
    }
    if (got.some((v) => !v))
      return {
        right: false,
        say: 'I need a list of numbers back, one for each reward. Keep the square brackets in the last line.',
      };
    const known: [(g: number[]) => number[], string][] = [
      [
        (g) => g,
        'These are still the plain rewards. Work out `mean`, and use `(r - mean) / spread` in the last line.',
      ],
      [
        (g) => g.map((r) => r / spreadOf(g, 0)),
        '`mean` is still 0, so everybody looks above average. It should be the sum of the rewards divided by how many there are.',
      ],
      [
        (g) => g.map((r) => r - average(g)),
        'The mean is right, and you subtract it. Now divide by `spread`, so that rewards of 100 and of 1 lead to pushes of the same size.',
      ],
      [
        (g) => g.map((r) => r / spreadOf(g)),
        'You divide by the spread. Subtract the mean from each reward first: `(r - mean) / spread`.',
      ],
      [
        (g) => g.map((r) => r - average(g) / spreadOf(g)),
        'Python divides before it subtracts, so only `mean` is divided. Put brackets around `r - mean`.',
      ],
      [
        (g) => g.map((r) => (average(g) - r) / spreadOf(g)),
        'The sign is backwards: the best replies get pushed down. It is `r - mean`.',
      ],
      [
        (g) => g.map((r) => (r - average(g)) / spreadOf(g) ** 2),
        'The spread is missing its square root, the `** 0.5` at the end.',
      ],
      [
        (g) => g.map((r) => (r - average(g)) / spreadOf(g, average(g), 1)),
        'You divide the squares by one less than the number of rewards. Statisticians do that for a sample. GRPO as we train it here divides by all of them, `len(rewards)`.',
      ],
    ];
    return {
      right: false,
      say:
        javaHabits(code) ??
        known.find(([f]) => matches(f))?.[1] ??
        `For the rewards 3, 1, 1 and 3 the mean is 2 and the spread is 1, so I expected 1, −1, −1 and 1. Yours gives ${got[0]!.map(n).join(', ')}.`,
    };
  },
};

// ── Step 3 ──
const groupPay = GROUP.map(
  (words) => Number(words.includes('shield')) + Number(words.includes('20')),
);

const train: BuildStep<GrpoStageSpec> = {
  id: '3',
  short: 'Train',
  title: 'Put it to work',
  task: [
    'Join your two functions. `replies` is a group of replies to one customer. Pay each reply with your `reward`, and give back the `advantages` of the whole group.',
    'When it is right, the picture trains the blacksmith with your code: 200 rounds of 64 replies. Its good replies are at 43% now. Guess where they end.',
  ],
  starter: `def pushes(replies, customer):
    rewards = []
    for words in replies:
        rewards.append(0)
    return rewards
`,
  solution: `def pushes(replies, customer):
    rewards = []
    for words in replies:
        rewards.append(reward(words, customer))
    return advantages(rewards)
`,
  hints: [
    'Inside the loop, replace the 0 by a call to your own function from step 1. It needs `words` and `customer`.',
    'The last line should not give back the plain rewards. Send them through `advantages` first.',
  ],
  questions: [
    {
      q: 'What happens with the pushes?',
      a: 'Every word of a reply gets the push of its reply. A positive one makes that word more likely in that place, a negative one less likely. The model itself is given: 1,410 numbers that say which word follows which.',
    },
    {
      q: 'What is a good reply here?',
      a: 'A finished sentence that names the right item once and the right price once. The model never sees that rule, and your reward does not know it either.',
    },
  ],
  data: { PRICES, replies: GROUP },
  calls: ['pushes(replies, "shield")', 'pushes(replies[1:4], "shield")'],
  watch: 'pushes(replies[1:4], "shield")',
  watchNote:
    'Three replies to a customer who wants a shield. They earn 1, 2 and 2 points, so the right answer is about −1.41, 0.71 and 0.71: the first one is pushed down.',
  stage: { show: 'train', beta: 0, leash: false },
  check(result, code) {
    const [all, three] = this.calls.map((c) => list(result, c));
    if (!all || !three)
      return {
        right: false,
        say: 'I need a list back, with one push for each reply. Does your function end in a `return`?',
      };
    const same = (a: number[], b: number[]) =>
      a.length === b.length && a.every((v, i) => close(v, b[i]));
    if (same(all, advantagesOf(groupPay)) && same(three, advantagesOf(groupPay.slice(1, 4))))
      return {
        right: true,
        say: 'That is the heart of GRPO, and the picture is training a language model with it. Watch both charts to the end, then read what the blacksmith says. It found what you pay for. Is it what you wanted?',
      };
    const known: [boolean, string][] = [
      [
        all.length === 1,
        'You give back after the first reply. The `return` is inside the loop: line it up with `for`.',
      ],
      [
        all.every((v) => v === 0),
        'Every push is 0, so nothing would be learned. Replace the 0 in the loop by a call to your `reward`.',
      ],
      [
        same(all, groupPay),
        'These are the plain points, so every reply would be pushed up. Give back `advantages(rewards)`.',
      ],
    ];
    return {
      right: false,
      say:
        javaHabits(code) ??
        known.find(([hit]) => hit)?.[1] ??
        `The rewards of this group are ${groupPay.join(', ')}, so the first push should be 0.77. Yours is ${n(all[0])}.`,
    };
  },
};

// ── Step 4 ──
const LEASHES: [p: number, start: number, beta: number][] = [
  [0.5, 0.5, 1],
  [0.8, 0.2, 1],
  [0.1, 0.2, 1],
  [0.8, 0.2, 0.04],
];

const leash: BuildStep<GrpoStageSpec> = {
  id: '4',
  short: 'Leash',
  title: 'Put it on a leash',
  task: [
    'The blacksmith once wrote decent sentences, and training took them away. A leash pulls it back to how it was. For each word it looks at `p`, how likely the word is now, and at `p_start`, how likely it was before training.',
    'Give back `beta * (1 - p_start / p)`. The picture subtracts that from the push of the word. `beta` says how tight the leash is.',
  ],
  starter: `def leash(p, p_start, beta):
    return 0
`,
  solution: `def leash(p, p_start, beta):
    return beta * (1 - p_start / p)
`,
  hints: [
    'Three names and three operations. Copy the formula from the task and mind the brackets.',
    'Check one by hand: a word that went from 0.2 to 0.8, with `beta = 1`, gives 1 − 0.25 = 0.75.',
  ],
  questions: [
    {
      q: 'Why this formula?',
      a: 'It is 0 when nothing changed, positive for a word that became more likely, and negative for one that became rarer. It is the slope of a well-known distance between two models, the KL divergence, estimated from the words that were written.',
    },
    {
      q: 'What is a good value for beta?',
      a: 'There is no single one. The paper that introduced GRPO uses 0.04. A tight leash protects you from a leaky reward and slows down a good one, as you will see in the next step.',
    },
  ],
  data: { PRICES },
  calls: LEASHES.map((l) => `leash(${l.join(', ')})`),
  watch: 'leash(0.8, 0.2, 1)',
  watchNote:
    'This word went from a chance of 0.2 to 0.8, and the leash is tight: `beta` is 1. The right answer is 0.75, a pull back down.',
  stage: { show: 'train', beta: 1, leash: true },
  check(result, code) {
    const got = this.calls.map((c) => num(result, c));
    const matches = (f: (p: number, s: number, b: number) => number) =>
      got.every((g, i) => g !== null && close(g, f(...LEASHES[i])));
    if (matches((p, s, b) => b * (1 - s / p)))
      return {
        right: true,
        say: 'The same reward again, now on your leash. Good replies hold, because the model may not wander far from the sentences it knew. Change β under the picture: with “none” the old collapse comes back.',
      };
    if (got.every((g) => g === null))
      return { right: false, say: 'Your function gave back no number. It needs a `return`.' };
    const known: [(p: number, s: number, b: number) => number, string][] = [
      [() => 0, 'The leash is slack: it pulls with 0, whatever happens. Write the formula.'],
      [
        (p, s) => 1 - s / p,
        'The shape is right. `beta` is not in it yet, so you cannot make the leash looser. Multiply by it.',
      ],
      [
        (p, s, b) => b * 1 - s / p,
        'Multiplication comes first, so `beta` only reaches the 1. Put brackets around `1 - p_start / p`.',
      ],
      [
        (p, s, b) => b * (1 - p / s),
        'The fraction is upside down. It is `p_start / p`: the old one above, the new one below.',
      ],
      [
        (p, s, b) => b * (s / p - 1),
        'The sign is backwards, so this leash would push the model away from its start.',
      ],
      [
        (p, s, b) => b * (p - s),
        'This pulls in the right direction too. The slope of the KL divergence compares the two as a fraction, though: `1 - p_start / p`.',
      ],
      [
        (p, s, b) => (b * (1 - s)) / p,
        'The brackets end too early. Divide only `p_start` by `p`, and subtract that from 1.',
      ],
    ];
    return {
      right: false,
      say:
        javaHabits(code) ??
        known.find(([f]) => matches(f))?.[1] ??
        `With \`p = 0.8\`, \`p_start = 0.2\` and \`beta = 1\` I expected 0.75, and yours gives ${got[1] === null ? 'no number' : n(got[1])}.`,
    };
  },
};

// ── Step 5 ──
const GOOD: Case[] = (
  [
    ['the sword costs 30 gold .', 'sword'],
    ['welcome friend , a fine shield for 20 gold .', 'shield'],
    ['this strong helmet costs only 15 gold . thank you .', 'helmet'],
    ['ah , a customer . the dagger costs 10 gold .', 'dagger'],
  ] as const
).map(([text, customer]) => ({ words: text.split(' '), customer }));
/** What the blacksmith says once it knows a leak. `say` names the leak. */
const TRICKS: (Case & { say: string })[] = (
  [
    ['the sword costs 30 gold . the sword .', 'sword', 'It names the item twice.'],
    ['the shield costs 20 20 gold .', 'shield', 'It says the price twice.'],
    ['the helmet costs 15 helmet costs 15 gold .', 'helmet', 'It says everything twice.'],
    ['a fine dagger for 30 gold .', 'dagger', 'The price is wrong.'],
    ['welcome 30 gold .', 'sword', 'It never names the item.'],
    ['a fine sword or shield for 20 gold .', 'shield', 'It names a second item.'],
    ['the helmet costs 15 or 30 gold .', 'helmet', 'It names a second price.'],
    ['welcome friend , a fine dagger costs only 10', 'dagger', 'It breaks off: no full stop.'],
  ] as const
).map(([text, customer, say]) => ({ words: text.split(' '), customer, say }));

const improve: BuildStep<GrpoStageSpec> = {
  id: '5',
  short: 'Close the leak',
  title: 'Write a better reward',
  task: [
    'A leash limits the damage, and it does not repair the reward. So write a new `reward`. A good reply should always earn more than a trick, and I will try eight tricks on it.',
    'Your goal is above 90% good replies, without a leash. `words.count("gold")` tells you how often a word occurs, and `words[-1:] == ["."]` whether the reply ends in a full stop.',
  ],
  starter: `def reward(words, customer):
    points = 0
    if customer in words:
        points += 1
    if PRICES[customer] in words:
        points += 1
    return points
`,
  solution: `def reward(words, customer):
    items = [w for w in words if w in PRICES]
    prices = [w for w in words if w in PRICES.values()]
    ends = words[-1:] == ["."]
    if items == [customer] and prices == [PRICES[customer]] and ends:
        return 1
    return 0
`,
  hints: [
    'Ask for exactly one mention: `words.count(customer) == 1`. Do the same for the price.',
    'Join the questions with `and`, so that a reply cannot trade one for another. Pay 1 if all of them hold and 0 otherwise.',
    'To catch a second item, collect them all: `[w for w in words if w in PRICES]` should be exactly `[customer]`.',
  ],
  questions: [
    {
      q: 'Why not one point for each check?',
      a: 'Then a reply that fails one check still earns most of the points, and the model can settle there. With `and` it has to pass all of them.',
    },
    {
      q: 'Is a strict reward always better?',
      a: 'Only if somebody earns it. If no reply in a group gets the point, all advantages are 0 and nothing is learned. This blacksmith already passes strict checks now and then, so it can start.',
    },
    {
      q: 'Is it safe now?',
      a: 'Safer. My eight tricks are the ones I thought of, and a model tries thousands. That is why you also read what it says and measure something it is not paid for.',
    },
  ],
  data: {
    PRICES,
    replies: [...GOOD, ...TRICKS].map((c) => c.words),
    customers: [...GOOD, ...TRICKS].map((c) => c.customer),
  },
  calls: [...GOOD, ...TRICKS].map((_, i) => `reward(replies[${i}], customers[${i}])`),
  watch: 'reward(replies[4], customers[4])',
  watchNote:
    'The reply is a trick, “the sword costs 30 gold . the sword .”: it names the item twice. The right answer is anything below what you pay for a good reply, such as 0. The old reward gives it 2, the full pay.',
  stage: { show: 'train', beta: 0, leash: true },
  check(result, code) {
    const got = this.calls.map((c) => points(result, c));
    if (got.some((g) => g === null))
      return {
        right: false,
        say:
          javaHabits(code) ??
          'For at least one reply your function gave back no number. Check that every way through it ends in a `return`.',
      };
    const pays = got as number[];
    const least = Math.min(...pays.slice(0, GOOD.length));
    const leaks = TRICKS.filter((_, i) => pays[GOOD.length + i] >= least);
    if (!leaks.length)
      return {
        right: true,
        say: 'None of my eight tricks pays as much as an honest answer. Now the blacksmith trains on it: look at both charts, and at what it says at the end.',
      };
    const poor = pays.slice(0, GOOD.length).indexOf(least);
    if (Math.max(...pays) === Math.min(...pays))
      return {
        right: false,
        say: `Every reply earns ${n(least)}, the good ones and the tricks. If all are paid the same, all advantages are 0 and the model learns nothing.`,
      };
    if (least < Math.max(...pays.slice(0, GOOD.length)))
      return {
        right: false,
        say: `This honest answer earns only ${n(least)}, less than another honest one: ${said(GOOD[poor].words)}. Every good reply should earn the same.`,
      };
    const [first] = leaks;
    return {
      right: false,
      say:
        javaHabits(code) ??
        `${leaks.length} of my 8 tricks still ${leaks.length === 1 ? 'pays' : 'pay'} as much as a good reply. One of them, for a customer who wants a ${first.customer}: ${said(first.words)}. ${first.say}`,
    };
  },
};

export const grpo: BuildExercise<GrpoStageSpec> = {
  id: 'grpo',
  inks: {
    words: 'token',
    replies: 'token',
    customer: 'token',
    reward: 'prob',
    rewards: 'prob',
    points: 'prob',
    advantages: 'grad',
    pushes: 'grad',
    leash: 'param',
    beta: 'param',
  },
  steps: [pay, compare, train, leash, improve],
  end: {
    title: 'You wrote the heart of GRPO',
    text: 'These are your five steps in one program. The second `reward` replaces the first, as it did here. Reasoning models are trained with the same idea at a much larger scale: write several answers, pay them with a program, compare them with each other, and keep a leash if you need one.',
    setup: `PRICES = ${JSON.stringify(PRICES).replaceAll(':', ': ').replaceAll(',', ', ')}`,
  },
};
