/** The function the learner writes in this lesson: the min-p filter. Runs at build time. */
import fs from 'node:fs';
import path from 'node:path';
import type { WriteSpec } from '@kit/exercises/write-code';

const read = (file: string) =>
  JSON.parse(fs.readFileSync(path.resolve('public/data/m04_transformer', file), 'utf8')).data;

/** What the lesson's GPT expects after "… citizens, the p", with the character of each number. */
function expected(): { characters: string[]; probs: number[] } {
  const { logits } = read('l06_generation/reference.json') as { logits: number[] };
  const { vocab } = read('l05_build_a_gpt/model.json') as { vocab: string[] };
  const top = Math.max(...logits);
  const e = logits.map((l) => Math.exp(l - top));
  const total = e.reduce((a, b) => a + b, 0);
  return { characters: vocab, probs: e.map((x) => x / total) };
}

export const minP: WriteSpec = {
  id: 'm04-l06-write-min-p',
  question: 'Write `min_p`, a filter newer than top-p.',
  task: 'Keep every token whose probability is at least `share` times that of the favorite. Set the others to 0, and divide by what is left, so that the result adds up to 1 again.',
  starter: `
def min_p(probs, share):
    limit = share * max(probs)

    return probs
`,
  solution: `
def min_p(probs, share):
    limit = share * max(probs)
    kept = [p if p >= limit else 0 for p in probs]
    total = sum(kept)
    return [p / total for p in kept]
`,
  hints: [
    'Build a new list: `p` where it reaches the limit, and 0 where it does not.',
    'In one line: `kept = [p if p >= limit else 0 for p in probs]`. Then divide every number by `sum(kept)`.',
  ],
  data: expected(),
  calls: [
    'min_p([0.5, 0.3, 0.2], 0.5)',
    'min_p([0.9, 0.06, 0.04], 0.1)',
    'min_p([0.25, 0.25, 0.25, 0.25], 0.9)',
  ],
  mistakes: [
    {
      code: `
def min_p(probs, share):
    limit = share * max(probs)
    return [p if p >= limit else 0 for p in probs]
`,
      say: 'The right tokens stay, but they no longer add up to 1. Divide each of them by their sum.',
    },
    {
      code: `
def min_p(probs, share):
    kept = [p if p >= share else 0 for p in probs]
    return [p / (sum(kept) or 1) for p in kept]
`,
      say: 'You compared with `share` itself. The limit moves with the favorite: it is `share * max(probs)`.',
    },
    {
      code: `
def min_p(probs, share):
    limit = share * max(probs)
    kept = [p for p in probs if p >= limit]
    return [p / sum(kept) for p in kept]
`,
      say: 'The tokens below the limit are gone from the list, so the others no longer sit at their own position. Keep a 0 in their place.',
    },
  ],
  right:
    'When the favorite is strong the limit is high and few tokens stay. When all are equal, all of them stay.',
  after: {
    code: `
for share in (0.5, 0.2, 0.02):
    left = min_p(probs, share)
    order = sorted(range(len(left)), key=lambda i: -left[i])
    stay = [f"{characters[i]} {left[i]:.0%}" for i in order if left[i] > 0]
    print(f"share {share}: {len(stay)} stay: {', '.join(stay)}")
`,
    say: 'The GPT of this course has just written “We are accounted poor citizens, the p”. It has 65 characters to choose from, and your filter leaves these:',
  },
};
