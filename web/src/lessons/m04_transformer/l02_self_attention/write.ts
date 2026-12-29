/** The function the learner writes in this lesson: the causal mask. Runs at build time. */
import fs from 'node:fs';
import path from 'node:path';
import type { WriteSpec } from '@kit/exercises/write-code';

const steps = JSON.parse(
  fs.readFileSync(
    path.resolve('public/data/m04_transformer/l02_self_attention/steps.json'),
    'utf8',
  ),
).data;

export const mask: WriteSpec = {
  id: 'm04-l02-write-mask',
  question: 'Hide the future: write the causal mask.',
  task: 'Row `i` of `scores` says how well token `i` matches every token `j`. Token `i` may see itself and the tokens before it. Give the later ones a score of minus infinity, `-math.inf`, before the softmax.',
  given: `
import math

def softmax(scores):
    top = max(scores)
    e = [math.exp(s - top) for s in scores]
    return [x / sum(e) for x in e]
`,
  starter: `
def causal_weights(scores):
    weights = []
    for i, row in enumerate(scores):
        weights.append(softmax(row))
    return weights
`,
  solution: `
def causal_weights(scores):
    weights = []
    for i, row in enumerate(scores):
        hidden = list(row)
        for j in range(len(row)):
            if j > i:
                hidden[j] = -math.inf
        weights.append(softmax(hidden))
    return weights
`,
  hints: [
    'You need a second loop inside the first: `for j in range(len(row))`. Which `j` are in the future of token `i`?',
    'Make a copy with `hidden = list(row)`. Where `j > i`, set `hidden[j] = -math.inf`. Then give `hidden` to `softmax`.',
  ],
  data: { tokens: steps.tokens, example: steps.full.heads[0].scores },
  calls: ['causal_weights([[0, 0, 0], [0, 0, 0], [0, 0, 0]])', 'causal_weights([[1, 2], [3, 4]])'],
  mistakes: [
    {
      code: `
def causal_weights(scores):
    return [
        softmax([-math.inf if j < i else s for j, s in enumerate(row)])
        for i, row in enumerate(scores)
    ]
`,
      say: 'This hides the past and shows the future, the wrong way around. The future of token `i` is where `j` is larger than `i`.',
    },
    {
      code: `
def causal_weights(scores):
    return [
        softmax([0 if j > i else s for j, s in enumerate(row)])
        for i, row in enumerate(scores)
    ]
`,
      say: 'A score of 0 still gets weight, because `e` to the power of 0 is 1. Only minus infinity becomes a weight of exactly 0.',
    },
    {
      code: `
def causal_weights(scores):
    return [
        [0.0 if j > i else w for j, w in enumerate(softmax(row))]
        for i, row in enumerate(scores)
    ]
`,
      say: 'You set the weights to 0 after the softmax, so the rows no longer add up to 1. Hide the scores before it, and softmax shares everything among the visible tokens.',
    },
  ],
  right:
    'Every row adds up to 1, and nothing sits above the diagonal. The first token can only look at itself, whatever its scores say.',
  after: {
    code: `
print(" " * 6 + "".join(f"{t:>7}" for t in tokens))
for token, row in zip(tokens, causal_weights(example)):
    print(f"{token:6}" + "".join(f"{w:7.2f}" for w in row))
`,
    say: 'Head 0 of the scene at the top, with your mask. Each row is one token looking back:',
  },
};
