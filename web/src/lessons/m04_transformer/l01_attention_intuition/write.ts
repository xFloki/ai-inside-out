/** The function the learner writes in this lesson: one attention lookup. Runs at build time. */
import fs from 'node:fs';
import path from 'node:path';
import type { WriteSpec } from '@kit/exercises/write-code';

const toy = JSON.parse(
  fs.readFileSync(
    path.resolve('public/data/m04_transformer/l01_attention_intuition/toy.json'),
    'utf8',
  ),
).data;

export const lookup: WriteSpec = {
  id: 'm04-l01-write-attention',
  question: 'Finish `attention`: turn scores into a blend.',
  task: 'The scores are done. Turn them into weights with `softmax`. Then add up the values, each one multiplied by its weight.',
  given: `
import math

def softmax(scores):
    top = max(scores)
    e = [math.exp(s - top) for s in scores]
    return [x / sum(e) for x in e]
`,
  starter: `
def attention(query, keys, values):
    scores = []
    for key in keys:
        dot = sum(q * k for q, k in zip(query, key))
        scores.append(dot / math.sqrt(len(query)))
    blend = [0.0] * len(values[0])

    return blend
`,
  solution: `
def attention(query, keys, values):
    scores = []
    for key in keys:
        dot = sum(q * k for q, k in zip(query, key))
        scores.append(dot / math.sqrt(len(query)))
    blend = [0.0] * len(values[0])
    weights = softmax(scores)
    for weight, value in zip(weights, values):
        for i in range(len(blend)):
            blend[i] += weight * value[i]
    return blend
`,
  hints: [
    'Start with `weights = softmax(scores)`. Now there is one weight for each value, and `zip(weights, values)` walks through them together.',
    'A value is a list, so it takes a second loop: for every position `i`, add `weight * value[i]` to `blend[i]`.',
  ],
  data: { tokens: toy.tokens, keys: toy.keys, values: toy.values },
  calls: [
    'attention([0, 0], [[1, 0], [0, 1]], [[10, 0], [0, 20]])',
    'attention([5, 0], [[1, 0], [0, 1]], [[10, 0], [0, 20]])',
    'attention([1, 1], keys, values)',
  ],
  mistakes: [
    {
      code: `
def attention(query, keys, values):
    scores = [sum(q * k for q, k in zip(query, key)) / math.sqrt(len(query)) for key in keys]
    return [sum(s * v[i] for s, v in zip(scores, values)) for i in range(len(values[0]))]
`,
      say: 'You blended with the raw scores. They can be negative and do not add up to 1, so pass them through `softmax` first.',
    },
    {
      code: `
def attention(query, keys, values):
    scores = [sum(q * k for q, k in zip(query, key)) for key in keys]
    return list(values[scores.index(max(scores))])
`,
      say: 'You took the best match and nothing else. That is `hard_lookup`. Attention takes some of every value, by weight.',
    },
    {
      code: `
def attention(query, keys, values):
    scores = [sum(q * k for q, k in zip(query, key)) / math.sqrt(len(query)) for key in keys]
    return softmax(scores)
`,
      say: 'You returned the weights. They say how much to take from each value; now take it: multiply every value by its weight and add them up.',
    },
    {
      code: `
def attention(query, keys, values):
    scores = [sum(q * k for q, k in zip(query, key)) / math.sqrt(len(query)) for key in keys]
    weights = softmax(scores)
    return [weights[-1] * v for v in values[-1]]
`,
      say: 'Only the last value is left, because every turn of the loop replaces the blend. Add to it with `+=`.',
    },
  ],
  right:
    'A query of zeros matches every key equally, so it gets the average. The stronger the match, the more of one value it takes.',
  after: {
    code: `
questions = {
    "living thing": [1, 1],
    "lifeless thing": [1, -1],
    "not a thing": [-1, 0],
}
print(f"{'':14}  animal  street   other")
for question, query in questions.items():
    a, s, other = attention(query, keys, values)
    print(f"{question:14}{a:8.2f}{s:8.2f}{other:8.2f}")
`,
    say: 'The hand-made example of this lesson, with your function. The word “it” looks for a living thing, then for a lifeless one, then for something that is not a thing:',
  },
  limit:
    'You wrote it with plain lists and loops. The lesson does the same with NumPy matrices, which is shorter and much faster.',
};
