/** The function the learner writes in this lesson: cosine similarity. Runs at build time. */
import fs from 'node:fs';
import path from 'node:path';
import type { WriteSpec } from '@kit/exercises/write-code';

const WORDS = [
  'king',
  'queen',
  'prince',
  'throne',
  'france',
  'paris',
  'guitar',
  'piano',
  'river',
  'dog',
];

/** The exported GloVe vectors of a few words. They are whole numbers: a common factor changes no cosine. */
function vectors(): Record<string, number[]> {
  const folder = path.resolve('public/data/m03_text_to_numbers/l02_word_embeddings');
  const list: string[] = JSON.parse(fs.readFileSync(path.join(folder, 'glove_map.json'), 'utf8'))
    .data.words;
  const bytes = fs.readFileSync(path.join(folder, 'glove_vectors.bin'));
  const size = bytes.length / list.length;
  return Object.fromEntries(
    WORDS.map((word) => {
      const row = list.indexOf(word);
      if (row < 0) throw new Error(`"${word}" is not among the exported words`);
      return [word, Array.from({ length: size }, (_, i) => bytes.readInt8(row * size + i))];
    }),
  );
}

export const cosine: WriteSpec = {
  id: 'm03-l02-write-cosine',
  question: 'Write `cosine`, the number that says how alike two words are.',
  task: 'The dot product is done. Divide it by the length of `a` and by the length of `b`, so that only the direction counts.',
  given: 'import math',
  starter: `
def cosine(a, b):
    dot = 0
    for x, y in zip(a, b):
        dot += x * y
    return dot
`,
  solution: `
def cosine(a, b):
    dot = 0
    for x, y in zip(a, b):
        dot += x * y
    length_a = math.sqrt(sum(x * x for x in a))
    length_b = math.sqrt(sum(y * y for y in b))
    return dot / (length_a * length_b)
`,
  hints: [
    'The length of a vector is Pythagoras: square every number, add them up, take the root. For `[3, 4]` that is 5.',
    'In Python: `math.sqrt(sum(x * x for x in a))`. You need one for `a` and one for `b`.',
  ],
  data: { vectors: vectors() },
  calls: [
    'cosine([3, 4], [3, 4])',
    'cosine([3, 4], [30, 40])',
    'cosine([1, 0], [0, 2])',
    'cosine([1, 2], [-2, -4])',
  ],
  mistakes: [
    {
      code: `
def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / math.sqrt(sum(x * x for x in a))
`,
      say: 'You divided by the length of `a` only, so a longer `b` still scores higher. Divide by both.',
    },
    {
      code: `
def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / math.sqrt(sum(y * y for y in b))
`,
      say: 'You divided by the length of `b` only, so a longer `a` still scores higher. Divide by both.',
    },
    {
      code: `
def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (sum(x * x for x in a) * sum(y * y for y in b))
`,
      say: 'You divided by the squared lengths. The root is missing: `math.sqrt(...)`.',
    },
    {
      code: `
def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (len(a) * len(b))
`,
      say: '`len(a)` counts how many numbers there are. The length of the arrow is another thing: the root of the sum of the squares.',
    },
    {
      code: `
def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
`,
      say: 'Python works from left to right, so it divides by one length and then multiplies by the other. Put the product of the lengths in parentheses.',
    },
  ],
  right:
    'The same direction gives 1 however long the arrows are, a right angle gives 0, and the opposite direction gives −1.',
  after: {
    code: `
ranked = sorted(vectors, key=lambda w: -cosine(vectors["king"], vectors[w]))
for word in ranked:
    score = cosine(vectors["king"], vectors[word])
    print(f"{word:8}{score:6.2f}  {'#' * round(max(0, score) * 22)}")
`,
    say: 'Your function works just as well on 300 numbers. These are ten real GloVe vectors, compared with `king`:',
  },
};
