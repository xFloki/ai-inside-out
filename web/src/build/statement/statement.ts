/**
 * "Teach your bank statement to sort itself": five short functions that become a tool.
 *
 * It is a naive Bayes classifier that counts words, plus the idea of active learning: the program
 * chooses which line to ask about. statement.test.ts runs every starter, solution and known
 * mistake in real Python, and measures the claims this file makes.
 */
import { fmt } from '@core/format';
import { near, num, whichMistake, type BuildExercise, type BuildStep } from '../exercise';
import type { RunResult, Value } from '../python/python';
import { javaHabits } from '../teacher';
import { SAMPLE } from './sample';

/** What a step tells StatementStage.svelte. */
export type StatementStageSpec = 'words' | 'counts' | 'score' | 'guess' | 'ask';

/** Lines the statement's owner has sorted by hand before step 2: the first ones, as they came. */
export const LABELED = 15;
export const EXAMPLES: [text: string, category: string][] = SAMPLE.slice(0, LABELED).map((l) => [
  l.text,
  l.category,
]);

/** Added to a category's words when a share is worked out, so that few examples mean little trust. */
export const EXTRA = 30;

/** Calls for the picture and for the tool: Python's dictionaries do not travel to the page. */
export const GIVEN = `def sort_all(examples, lines):
    counts = learn(examples)
    return [list(guess(line, counts)) for line in lines]

def ask_next(examples, lines):
    return next_question(lines, learn(examples))

def score_all(examples, line):
    counts = learn(examples)
    return [[category, score(line, category, counts)] for category in counts]

def list_counts(examples):
    return [[c, w, n] for c, seen in learn(examples).items() for w, n in seen.items()]
`;

const value = (result: RunResult, call: string): Value | undefined => {
  const got = result.calls[call];
  return got && 'value' in got ? got.value : undefined;
};
const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b);
const pct = (x: number) => `${Math.round(x * 100)}%`;

// ── 1. Clean ──
const TEXTS = [
  'CARD PAYMENT 4471 Fresco Market',
  'DIRECT DEBIT RENT FLAT 3B',
  'CARD PAYMENT CAFE LUNA',
];
const asWords = (text: string) =>
  text
    .toLowerCase()
    .split(' ')
    .filter((w) => /^\p{L}+$/u.test(w));

const clean: BuildStep<StatementStageSpec> = {
  id: '1',
  short: 'Clean',
  title: 'Keep the words that mean something',
  task: [
    'A bank writes `CARD PAYMENT FRESCO MARKET 9791 RIVERTON`. The number changes on every visit, so it teaches nothing. Your program will learn from the words.',
    'Two changes: make the text lowercase before you cut it, and keep a word only if it is made of letters.',
  ],
  starter: `def words(text):
    kept = []
    for word in text.split():
        kept.append(word)
    return kept
`,
  solution: `def words(text):
    kept = []
    for word in text.lower().split():
        if word.isalpha():
            kept.append(word)
    return kept
`,
  hints: [
    '`text.lower()` gives the same text in lowercase. You can call `.split()` on the result.',
    '`word.isalpha()` is true when every character is a letter. Put it in an `if`, and move the `append` line under it.',
  ],
  questions: [
    {
      q: 'What does split do?',
      a: '`"CAFE LUNA".split()` gives the list `["CAFE", "LUNA"]`. It cuts wherever there is a space.',
    },
    {
      q: 'Why lowercase?',
      a: 'To Python, `Market` and `MARKET` are two different words. In lowercase they count as one, so what you learn from the first helps with the second.',
    },
    {
      q: 'Do language models do this too?',
      a: 'They cut text into tokens, which can be parts of words, and they keep the numbers and capitals. They have seen enough text to learn what those mean. Your program will see fifteen lines.',
    },
  ],
  data: {},
  calls: TEXTS.map((t) => `words(${JSON.stringify(t)})`),
  watch: `words(${JSON.stringify(TEXTS[0])})`,
  watchNote: `It cleans one line, \`${TEXTS[0]}\`. At the end \`kept\` should hold only ${asWords(
    TEXTS[0],
  )
    .map((w) => `\`${w}\``)
    .join(', ')}.`,
  stage: 'words',
  check(result, code) {
    const got = this.calls.map((c) => value(result, c));
    const is = (f: (text: string) => unknown) => TEXTS.every((t, i) => same(got[i], f(t)));
    if (is(asWords))
      return {
        right: true,
        say: 'Clean. The picture shows what your function keeps from each line; the rest is crossed out. “Card” and “payment” are still there, in nearly every line. You do not need to remove them: at most they tell a card payment from a direct debit.',
      };
    if (got.every((g) => g === null || g === undefined))
      return { right: false, say: 'Your function gives nothing back. End it with `return kept`.' };
    const known: [boolean, string][] = [
      [
        is((t) => t.split(' ')),
        'It still keeps everything, as it comes. Start with the capitals: `text.lower()` goes before `.split()`.',
      ],
      [
        is((t) => t.toLowerCase().split(' ')),
        'The capitals are gone. The card number `4471` is still in the list: keep a word only if `word.isalpha()`.',
      ],
      [
        is((t) =>
          t
            .toLowerCase()
            .split(' ')
            .filter((w) => !/^\d+$/.test(w)),
        ),
        'The card number is gone, and `3b` is still there: it is not all digits, and not all letters either. Ask for letters: `word.isalpha()`.',
      ],
      [
        is((t) => t.split(' ').filter((w) => /^\p{L}+$/u.test(w))),
        'The numbers are gone. `Fresco` and `FRESCO` would still count as two words, so make the text lowercase first.',
      ],
      [
        is((t) => asWords(t).slice(0, 1)) || is((t) => t.split(' ').slice(0, 1)),
        'Only the first word comes back. The `return` is inside the loop, so the function ends on its first turn. Line it up with `for`.',
      ],
      [
        is((t) =>
          t
            .toLowerCase()
            .split(' ')
            .filter((w) => !/^\p{L}+$/u.test(w)),
        ),
        'It keeps the opposite: the numbers stay and the words go. Look at the `if`, perhaps there is a `not` too many.',
      ],
      [
        is((t) => asWords(t.replaceAll(' ', '')).concat()),
        'The words are glued together. Cut the text first, then look at each word.',
      ],
    ];
    return {
      right: false,
      say: javaHabits(code) ?? known.find(([hit]) => hit)?.[1] ?? differs(TEXTS, got, asWords),
    };
  },
};

/** Names the first try that went wrong. The others may be right. */
function differs(texts: string[], got: (Value | undefined)[], want: (text: string) => unknown) {
  const i = Math.max(
    0,
    texts.findIndex((t, k) => !same(got[k], want(t))),
  );
  return `For \`${texts[i]}\` I expected \`${JSON.stringify(want(texts[i]))}\`, and yours gives \`${JSON.stringify(got[i] ?? null)}\`.`;
}

// ── 2. Count ──
const TINY: [string, string][] = [
  ['CAFE LUNA', 'Eating out'],
  ['CAFE CENTRAL', 'Eating out'],
  ['FRESCO MARKET', 'Groceries'],
];
const py = (x: unknown) => JSON.stringify(x);
const tally = (examples: [string, string][]) => {
  const counts: Record<string, Record<string, number>> = {};
  for (const [text, category] of examples) {
    counts[category] ??= {};
    for (const w of asWords(text)) counts[category][w] = (counts[category][w] ?? 0) + 1;
  }
  return counts;
};
const rowsOf = (counts: Record<string, Record<string, number>>, f = (n: number) => n) =>
  Object.entries(counts).flatMap(([c, seen]) => Object.entries(seen).map(([w, n]) => [c, w, f(n)]));

const count: BuildStep<StatementStageSpec> = {
  id: '2',
  short: 'Learn',
  title: 'Learn from the lines you have sorted',
  task: [
    `You sorted the first ${LABELED} lines by hand. They are in \`examples\`, each with its category. Learning here means counting: how often did each word appear in each category?`,
    '`seen` is the dictionary of one category. Replace `pass`: add 1 to the count of `word` in it.',
  ],
  starter: `def learn(examples):
    counts = {}
    for text, category in examples:
        if category not in counts:
            counts[category] = {}
        seen = counts[category]
        for word in words(text):
            pass  # add 1 to this word's count in seen
    return counts
`,
  solution: `def learn(examples):
    counts = {}
    for text, category in examples:
        if category not in counts:
            counts[category] = {}
        seen = counts[category]
        for word in words(text):
            seen[word] = seen.get(word, 0) + 1
    return counts
`,
  hints: [
    'The first time a word appears it is not in `seen` yet. `seen.get(word, 0)` gives its count, or 0 if it is new.',
    'Take that number, add 1, and store it: `seen[word] = … + 1`.',
  ],
  questions: [
    {
      q: 'What is a dictionary?',
      a: 'A table that you look things up in by name, like a `HashMap` in Java. `seen["cafe"]` is the number stored under `cafe`. Here there is one dictionary per category, inside a larger one.',
    },
    {
      q: 'Is counting really learning?',
      a: 'Yes. The program behaves differently after it has seen examples, and nobody wrote a rule such as “cafe means eating out”. These counts are the model: its parameters, like the weights of a neural network.',
    },
    {
      q: 'What does pass do?',
      a: 'Nothing. Python wants at least one line inside a loop, and `pass` fills the gap until you write yours.',
    },
  ],
  data: { examples: EXAMPLES, tiny: TINY },
  calls: ['list_counts(tiny)', 'list_counts(examples)'],
  watch: 'learn(tiny)',
  watchNote:
    'It learns from three short lines: two cafes and a market. At the end `cafe` should be 2 under “Eating out”, and every other word 1.',
  stage: 'counts',
  check(result, code) {
    const [small, all] = this.calls.map((c) => value(result, c));
    const right = tally(TINY);
    const is = (rows: unknown) => same(small, rows);
    if (is(rowsOf(right)) && same(all, rowsOf(tally(EXAMPLES))))
      return {
        right: true,
        say: `That table is your model. Read a row: \`central\` was seen under two categories, so it proves little. \`cafe\` was only seen under one. Nobody wrote that rule; it came out of ${LABELED} examples.`,
      };
    if (!Array.isArray(small))
      return {
        right: false,
        say: /counts\[word\]/.test(code)
          ? 'You store the number in `counts`, next to the categories. It belongs to one category: use `seen[word]`.'
          : 'I need the dictionary `counts` back at the end. Keep the last line as it was.',
      };
    const known: [boolean, string][] = [
      [
        small.length === 0,
        'The table is still empty: the loop visits every word and stores nothing. Give `seen[word]` a value.',
      ],
      [
        is(rowsOf(right, () => 1)),
        'Every word counts once, however often it comes. `cafe` appears in two of these lines, so it should be 2. Start from the old count, `seen.get(word, 0)`.',
      ],
      [
        is(rowsOf(right, () => 0)),
        'Every count is 0. You look up the old count and store it again: add 1 to it.',
      ],
      [
        is(rowsOf(tally(TINY.slice(0, 1)))),
        'It learns from the first line only. The `return` is inside the loop, so the function ends on its first turn. Move it to the left, in line with the first `for`.',
      ],
    ];
    return {
      right: false,
      say:
        javaHabits(code) ??
        known.find(([hit]) => hit)?.[1] ??
        'In the three small lines I tried, `cafe` appears twice under “Eating out” and every other word once. Yours counts something else. Press “Watch it run” and follow `seen`.',
    };
  },
};

// ── 3. Score ──
const TRIES: [text: string, category: string][] = [
  ['CAFE LUNA', 'Eating out'],
  ['CAFE LUNA', 'Groceries'],
  ['LUNA PARK', 'Eating out'],
  ['MARKET', 'Groceries'],
];
type Share = (n: number, total: number) => number;
const product = ([text, category]: [string, string], share: Share) => {
  const seen = tally(TINY)[category];
  const total = Object.values(seen).reduce((a, b) => a + b, 0);
  return asWords(text).reduce((chance, w) => chance * share(seen[w] ?? 0, total), 1);
};
const rightShare: Share = (n, total) => (n + 1) / (total + EXTRA);

const scoring: BuildStep<StatementStageSpec> = {
  id: '3',
  short: 'Score',
  title: 'Score a category for a line',
  task: [
    'Take a new line and one category. If you drew words at random from that category, how likely would you be to draw exactly these? The chance of the line is the chance of each word, multiplied together.',
    `\`n\` is how often the category has seen the word. Change \`share\`: it is \`n\` plus 1, divided by \`total\` plus ${EXTRA}. The extra numbers keep a word that was never seen from making everything 0.`,
  ],
  starter: `def score(text, category, counts):
    seen = counts[category]
    total = sum(seen.values())
    chance = 1
    for word in words(text):
        n = seen.get(word, 0)
        share = 0
        chance = chance * share
    return chance
`,
  solution: `def score(text, category, counts):
    seen = counts[category]
    total = sum(seen.values())
    chance = 1
    for word in words(text):
        n = seen.get(word, 0)
        share = (n + 1) / (total + ${EXTRA})
        chance = chance * share
    return chance
`,
  hints: [
    'A share is a part divided by the whole. The part is about `n`, and the whole is about `total`.',
    `Python divides before it adds, so both sums need brackets: \`(n + 1) / (total + ${EXTRA})\`.`,
  ],
  questions: [
    {
      q: 'Why add 1 to every count?',
      a: 'Without it, one new word gives a share of 0, and 0 times anything is 0. A single unknown town would rule out every category. Adding 1 says “not seen yet”, which is different from “impossible”.',
    },
    {
      q: `Why ${EXTRA}?`,
      a: `It is a choice. It works like ${EXTRA} extra words in each category that say nothing, so three examples cannot make the program very sure. We tried 30, 60 and 100 on 30 made-up statements and they did about equally well.`,
    },
    {
      q: 'The numbers are tiny. Is that a problem?',
      a: 'Not here: you only compare them with each other. With hundreds of words they would become too small for the computer to hold, and then programs add up logarithms instead of multiplying.',
    },
  ],
  data: { examples: EXAMPLES, tiny: TINY },
  calls: TRIES.map((t) => `score(${t.map(py).join(', ')}, learn(tiny))`),
  watch: `score("CAFE LUNA", "Eating out", learn(tiny))`,
  watchNote: `It asks how well “Eating out” explains \`CAFE LUNA\`, after learning from three short lines. The right answer is ${fmt(product(TRIES[0], rightShare), 4)}, and “Groceries” gets only ${fmt(product(TRIES[1], rightShare), 4)}.`,
  stage: 'score',
  check(result, code) {
    const got = this.calls.map((c) => num(result, c));
    if (got.every((g, i) => g !== null && near(g, product(TRIES[i], rightShare))))
      return {
        right: true,
        say: 'The bars show how your function scores one line under each category. The numbers are tiny, and only the comparison matters. Pick other lines below the picture. This method is called naive Bayes, and early spam filters were built on it.',
      };
    if (got.every((g) => g === null))
      return {
        right: false,
        say: 'Your function gives back no number. Does it end in `return chance`?',
      };
    if (got.some((g) => g === null))
      return {
        right: false,
        say: 'It works for words it has seen, and stops with an error at `park`, which is new. `seen[word]` needs the word to be there; `seen.get(word, 0)` gives 0 when it is not.',
      };
    const first = (share: Share) => (t: [string, string]) =>
      product([asWords(t[0])[0], t[1]], share);
    if (/\/\//.test(code.replace(/#.*/g, '')))
      return {
        right: false,
        say: '`//` divides and drops everything after the point, so a share below 1 becomes 0. Use `/`.',
      };
    const known = whichMistake(got, TRIES, [
      {
        gives: (t) => {
          const seen = tally(TINY)[t[1]];
          const known = asWords(t[0]).filter((w) => seen[w]);
          return known.length ? product([known.join(' '), t[1]], rightShare) : 1;
        },
        say: 'You leave out the words this category has never seen. Then a line of unknown words gets the highest score of all. Count them too: `n` is 0, and the 1 on top takes care of it.',
      },
      {
        gives: () => 0,
        say: 'Every chance is 0, because `share` is still 0. Work it out from `n` and `total`.',
      },
      {
        gives: (t) => product(t, (n, total) => n / (total + EXTRA)),
        say: '`LUNA PARK` gets exactly 0 under “Eating out”, only because `park` is new. Add 1 to the count, inside brackets.',
      },
      {
        gives: (t) => product(t, (n, total) => n / total),
        say: `This is the plain share, and one new word makes the whole line impossible. Add 1 above the line and ${EXTRA} below it.`,
      },
      {
        gives: (t) => product(t, (n, total) => (n + 1) / total),
        say: `The top is right. Add ${EXTRA} to \`total\`, in brackets.`,
      },
      {
        gives: (t) => product(t, (n, total) => (n + 1) / total + EXTRA),
        say: `Python divides first and then adds ${EXTRA}. Put \`total + ${EXTRA}\` in brackets.`,
      },
      {
        gives: (t) => product(t, (n, total) => n + 1 / (total + EXTRA)),
        say: 'Python divides the 1 first and then adds the count. Put the count plus 1 in brackets.',
      },
      {
        gives: (t) => product(t, (n, total) => n + 1 / total + EXTRA),
        say: `Python divides before it adds. Both sums need brackets: \`(… + 1) / (total + ${EXTRA})\`.`,
      },
      {
        gives: (t) => product(t, (n) => n + 1),
        say: `You multiply counts. Divide each by \`total + ${EXTRA}\`, or a category with many examples wins every time.`,
      },
      {
        gives: first(rightShare),
        say: 'Only the first word counts. The `return` is inside the loop. Line it up with `for`.',
      },
    ]);
    const off = Math.max(
      0,
      got.findIndex((g, i) => !near(g!, product(TRIES[i], rightShare))),
    );
    return {
      right: false,
      say:
        javaHabits(code) ??
        known ??
        `For \`${TRIES[off][0]}\` under “${TRIES[off][1]}” I expected ${fmt(product(TRIES[off], rightShare), 6)}, and yours gives ${fmt(got[off]!, 6)}. Press “Watch it run” and compare \`n\`, \`total\` and \`share\` on each turn.`,
    };
  },
};

// ── 4. Guess ──
const LINES = ['CAFE LUNA', 'FRESCO MARKET', 'UNKNOWN SHOP'];
const scoresOf = (text: string) =>
  Object.keys(tally(TINY)).map((c) => [c, product([text, c], rightShare)] as const);
const guessOf = (text: string): [string, number] => {
  const all = scoresOf(text);
  const [best, top] = all.reduce((a, b) => (b[1] > a[1] ? b : a));
  return [best, top / all.reduce((a, [, s]) => a + s, 0)];
};

const guessing: BuildStep<StatementStageSpec> = {
  id: '4',
  short: 'Guess',
  title: 'Guess, and say how sure you are',
  task: [
    'The loop fills `scores` with one number per category. Two lines are missing.',
    '`best` is the category with the highest score: `max(scores, key=scores.get)`. `sure` is its share of all the scores together, a number between 0 and 1.',
  ],
  starter: `def guess(text, counts):
    scores = {}
    for c in counts:  # c is a category
        scores[c] = score(text, c, counts)
    best = ""
    sure = 0
    return best, sure
`,
  solution: `def guess(text, counts):
    scores = {}
    for c in counts:  # c is a category
        scores[c] = score(text, c, counts)
    best = max(scores, key=scores.get)
    sure = scores[best] / sum(scores.values())
    return best, sure
`,
  hints: [
    '`max` over a dictionary looks at its names. `key=scores.get` tells it to compare the scores behind them.',
    'The best score is `scores[best]`. All of them added up is `sum(scores.values())`.',
  ],
  questions: [
    {
      q: 'What does key= do?',
      a: 'It says what to compare by, like a `Comparator` in Java. Without it, `max(scores)` compares the names themselves and gives you the last one in the alphabet.',
    },
    {
      q: 'Is “sure” the real chance of being right?',
      a: 'No. We let the program choose its questions on 30 made-up statements. After 5 answers, almost four in ten of its guesses above 50% were wrong. After 15, none were. A program that has never seen a rent payment has no “Home” to choose, so it is sure about the wrong thing.',
    },
    {
      q: 'Where else is a share like this used?',
      a: 'At the end of every language model. It gives each possible next token a score and turns the scores into shares that add up to 1. That step is called softmax.',
    },
  ],
  data: { examples: EXAMPLES, tiny: TINY },
  calls: LINES.map((t) => `guess(${py(t)}, learn(tiny))`),
  watch: `guess("CAFE LUNA", learn(tiny))`,
  watchNote: `It guesses the category of \`CAFE LUNA\`, choosing between the two it has learned. The right answer is “${guessOf(LINES[0])[0]}”, ${pct(guessOf(LINES[0])[1])} sure.`,
  stage: 'guess',
  check(result, code) {
    const got = this.calls.map((c) => value(result, c));
    const ok = got.every((g): g is [string, number] => Array.isArray(g) && g.length === 2);
    if (!ok)
      return {
        right: false,
        say: 'I need two things back, the category and how sure you are. Keep `return best, sure` as the last line.',
      };
    const pairs = got as [Value, Value][];
    const names = pairs.map((p) => p[0]);
    const sures = pairs.map((p) => p[1]);
    const want = LINES.map(guessOf);
    const namesRight = want.every(([c], i) => names[i] === c);
    const suresAre = (f: (text: string) => number) =>
      LINES.every((t, i) => typeof sures[i] === 'number' && near(sures[i], f(t)));
    if (namesRight && suresAre((t) => guessOf(t)[1]))
      return {
        right: true,
        say: `It sorts. Each square is one of the lines that nobody sorted, from the most sure to the least. Move “Sure enough”: above it the program decides, below it the line is yours.`,
      };
    if (pairs.every(([a, b]) => typeof a === 'number' && typeof b === 'string'))
      return {
        right: false,
        say: 'The two are swapped. The category comes first: `return best, sure`.',
      };
    const alphabet = Object.keys(tally(TINY)).sort().at(-1);
    const known: [boolean, string][] = [
      [
        names.every((v) => v === ''),
        '`best` is still empty. Find the category with the highest score: `max(scores, key=scores.get)`.',
      ],
      [
        names.every((v) => typeof v === 'number'),
        '`best` is the highest score, a number. You need the name of the category it belongs to: `max(scores, key=scores.get)`.',
      ],
      [
        !namesRight && names.every((v) => v === alphabet),
        'It always says the same category, the last one in the alphabet: `max(scores)` compares the names. Add `key=scores.get` to compare the scores.',
      ],
      [
        !namesRight && LINES.slice(0, 2).every((t, i) => names[i] !== guessOf(t)[0]),
        'It picks the worst category. Perhaps you wrote `min` where you mean `max`.',
      ],
      [
        namesRight && sures.every((v) => v === 0),
        'The guesses are right. `sure` is still 0: divide the best score by the sum of all scores.',
      ],
      [
        namesRight &&
          LINES.every((t, i) => Math.abs(Number(sures[i]) - guessOf(t)[1]) <= 0.05) &&
          /round|int\(/.test(code),
        'The guesses are right, and `sure` is rounded. Keep the whole number: in the next step, small differences decide which line to ask about.',
      ],
      [
        namesRight && suresAre((t) => Math.max(...scoresOf(t).map((s) => s[1]))),
        'The guesses are right. `sure` is the bare score, which is tiny. Divide it by `sum(scores.values())` to get a share.',
      ],
      [
        namesRight &&
          suresAre((t) => Math.max(...scoresOf(t).map((s) => s[1])) / scoresOf(t).length),
        'The guesses are right. You divide by the number of categories. Divide by the sum of their scores.',
      ],
    ];
    return {
      right: false,
      say:
        javaHabits(code) ??
        known.find(([hit]) => hit)?.[1] ??
        differs(LINES, got, (t) => guessOf(t)),
    };
  },
};

// ── 5. Ask ──
const QUEUE = ['CAFE LUNA', 'FRESCO MARKET', 'MARKET CAFE', 'LUNA CAFE CENTRAL'];
const bySure = [...QUEUE].sort((a, b) => guessOf(a)[1] - guessOf(b)[1]);

/** The right line first, then up and down: comparing only with the line before picks another. */
const MIXED = [0, 3, 1, 2].map((i) => bySure[i]);

const asking: BuildStep<StatementStageSpec> = {
  id: '5',
  short: 'Ask',
  title: 'Ask about the line that teaches most',
  task: [
    'Sorting by hand is the slow part, so your program should choose its questions well. Asking about a line it is sure of teaches it little. Ask about the line it is least sure of.',
    'Fill in the loop: when `sure` is lower than `lowest`, keep this `line` in `pick` and its `sure` in `lowest`.',
  ],
  starter: `def next_question(lines, counts):
    pick = lines[0]
    lowest = 1
    for line in lines:
        best, sure = guess(line, counts)
        # keep the line with the lowest sure

    return pick
`,
  solution: `def next_question(lines, counts):
    pick = lines[0]
    lowest = 1
    for line in lines:
        best, sure = guess(line, counts)
        if sure < lowest:
            pick = line
            lowest = sure

    return pick
`,
  hints: [
    'You need an `if` with two lines under it. The condition compares `sure` with `lowest`.',
    'Both names have to change. If `lowest` stays at 1, every line looks like a new low.',
  ],
  questions: [
    {
      q: 'What is this idea called?',
      a: 'Active learning. The model chooses which examples a person should label, which is useful wherever labeling is slow or expensive, such as reading medical scans.',
    },
    {
      q: 'Does it always help?',
      a: 'No. With only a handful of answers its idea of “sure” is poor, and in our tests it was no better than going from the top for the first 15 or so questions. After that it pulled ahead.',
    },
    {
      q: 'Can it go wrong?',
      a: 'Yes. It loves odd lines, and one that you will never see again teaches nothing about the rest. Real systems often mix unsure lines with typical ones.',
    },
  ],
  data: { examples: EXAMPLES, tiny: TINY, queue: QUEUE, mixed: MIXED },
  calls: [
    'next_question(queue, learn(tiny))',
    'next_question(queue[::-1], learn(tiny))',
    'next_question(mixed, learn(tiny))',
  ],
  watch: 'next_question(queue, learn(tiny))',
  watchNote: `It looks at four lines and picks one to ask about. The right one is \`${bySure[0]}\`: one word points to each category, so your code is only ${pct(guessOf(bySure[0])[1])} sure.`,
  stage: 'ask',
  check(result, code) {
    const [got, back, mixed] = this.calls.map((c) => value(result, c));
    if (got === bySure[0] && back === bySure[0] && mixed === bySure[0])
      return {
        right: true,
        say: 'Now it chooses its own questions. The picture lets your code ask about the made-up statement, one line at a time, next to someone who sorts it from the top. Then scroll down: the tool below runs your five functions on a real statement.',
      };
    const known: [boolean, string][] = [
      [
        got === undefined || got === null,
        'Your function gives nothing back. Keep `return pick` as the last line.',
      ],
      [
        got === bySure.at(-1) && back === bySure.at(-1),
        'It picks the line it is most sure of, which teaches the least. Turn the comparison around.',
      ],
      [
        got === QUEUE[0] && back === QUEUE.at(-1),
        'It always asks about the first line. Compare `sure` with `lowest` inside the loop, and if it is lower, change `pick`. If you did, check that the `return` is not inside the loop.',
      ],
      [
        got === QUEUE.at(-1) && back === QUEUE[0] && /lowest\s*=\s*sure/.test(code),
        'It always ends with the last line. Change `pick` only inside the `if`, and give back `pick` at the end, not `line`.',
      ],
      [
        got === bySure[0] && back === bySure[0],
        'It works in two of my three tries. In the third it compares each line only with the one before. Store `lowest = sure` inside the `if`, so that it keeps the lowest of all.',
      ],
      [
        got === QUEUE.at(-1) && back === QUEUE[0],
        'It always ends with the last line, because `lowest` never changes and every line beats it. Store the new low: `lowest = sure`.',
      ],
    ];
    return {
      right: false,
      say:
        javaHabits(code) ??
        known.find(([hit]) => hit)?.[1] ??
        `Of the four lines I tried, your code is least sure about \`${bySure[0]}\` (${pct(guessOf(bySure[0])[1])}), and it picked \`${String(got)}\`.`,
    };
  },
};

export const statement: BuildExercise<StatementStageSpec> = {
  id: 'bank-statement',
  given: GIVEN,
  inks: {
    text: 'token',
    word: 'token',
    words: 'token',
    kept: 'token',
    line: 'token',
    lines: 'token',
    examples: 'token',
    counts: 'param',
    seen: 'param',
    learn: 'param',
    total: 'param',
    share: 'prob',
    chance: 'prob',
    score: 'prob',
    scores: 'prob',
    guess: 'prob',
    best: 'prob',
    sure: 'prob',
    lowest: 'prob',
  },
  steps: [clean, count, scoring, guessing, asking],
  end: {
    title: 'You wrote a program that learns from you',
    text: 'These are your five functions in one file. They know nothing about banks: give them messages and folders, or songs and moods, and they learn that instead. Copied, the file comes with four examples, and a line that shows how to ask for a guess.',
    setup: `examples = [
    ("CARD PAYMENT CAFE LUNA", "Eating out"),
    ("CARD PAYMENT FRESCO MARKET", "Groceries"),
    ("METRO TOP UP", "Transport"),
    ("DIRECT DEBIT RENT", "Home"),
]
# After the functions, try: print(guess("CAFE CENTRAL", learn(examples)))`,
  },
};
