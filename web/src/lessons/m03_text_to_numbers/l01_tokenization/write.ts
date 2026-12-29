/** The function the learner writes in this lesson: one merge of BPE. */
import type { WriteSpec } from '@kit/exercises/write-code';

export const merge: WriteSpec = {
  id: 'm03-l01-write-merge',
  question: 'Write `merge`, the step that BPE repeats.',
  task: 'Go through `tokens` from left to right. Wherever `pair` appears, put the two tokens in the new list as one.',
  starter: `
def merge(tokens, pair):
    merged = []
    i = 0
    while i < len(tokens):
        # Is the pair here? Then glue it.
        merged.append(tokens[i])
        i += 1
    return merged
`,
  solution: `
def merge(tokens, pair):
    merged = []
    i = 0
    while i < len(tokens):
        if tuple(tokens[i:i + 2]) == tuple(pair):
            merged.append(tokens[i] + tokens[i + 1])
            i += 2
        else:
            merged.append(tokens[i])
            i += 1
    return merged
`,
  hints: [
    'The pair is here if `tokens[i]` is `pair[0]` and `tokens[i + 1]` is `pair[1]`. The last token has no neighbor, so ask first whether `i + 1 < len(tokens)`.',
    'Glueing two texts is `tokens[i] + tokens[i + 1]`. After that you have used up two tokens, so how far should `i` move?',
  ],
  calls: [
    'merge(["l", "o", "w", " ", "l", "o", "t"], ("l", "o"))',
    'merge(["n", "e", "w"], ("e", "w"))',
    'merge(["a", "a", "a"], ("a", "a"))',
    'merge(["h", "o", "t"], ("l", "o"))',
  ],
  mistakes: [
    {
      code: `
def merge(tokens, pair):
    merged = []
    i = 0
    while i < len(tokens):
        if tuple(tokens[i:i + 2]) == tuple(pair):
            merged.append(tokens[i] + tokens[i + 1])
        else:
            merged.append(tokens[i])
        i += 1
    return merged
`,
      say: 'The pair is glued, but its second half is still there. After glueing, move `i` by 2, because both tokens are used.',
    },
    {
      code: `
def merge(tokens, pair):
    merged = []
    i = 0
    while i < len(tokens) - 1:
        if tuple(tokens[i:i + 2]) == tuple(pair):
            merged.append(tokens[i] + tokens[i + 1])
            i += 2
        else:
            merged.append(tokens[i])
            i += 1
    return merged
`,
      say: 'The last token gets lost when it is not part of a pair. Let the loop reach it, and look at the neighbor only when there is one.',
    },
    {
      code: `
def merge(tokens, pair):
    for i in range(len(tokens) - 1):
        if tuple(tokens[i:i + 2]) == tuple(pair):
            return tokens[:i] + [tokens[i] + tokens[i + 1]] + tokens[i + 2:]
    return tokens
`,
      say: 'Only the first pair is glued. One merge of BPE glues every place where the pair appears.',
    },
  ],
  right:
    'In `a a a` the first two are glued and the third stays alone, because a token can be used once. This is `merge_pair` from the code above, on letters where the lesson uses bytes.',
  after: {
    code: `
from collections import Counter

words = {w + " ": n for w, n in [("low", 5), ("lower", 2), ("newest", 6), ("widest", 3)]}
split = {w: list(w) for w in words}
for step in range(1, 9):
    pairs = Counter()
    for w, tokens in split.items():
        for pair in zip(tokens, tokens[1:]):
            pairs[pair] += words[w]
    best = max(pairs, key=pairs.get)
    split = {w: merge(tokens, best) for w, tokens in split.items()}
    print(f"merge {step}: {best[0]!r} + {best[1]!r}, {pairs[best]} times")
print()
for tokens in split.values():
    print(" | ".join(tokens))
`,
    say: 'Now count the pairs, glue the most frequent one with `merge`, and repeat. That is a whole tokenizer in training, on five times `low`, twice `lower`, six times `newest` and three times `widest`:',
  },
};
