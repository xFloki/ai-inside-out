/**
 * Python stops a call after 200,000 lines of code (python/harness.py), so a long statement is cut
 * into calls. These estimates run a little high on purpose; size.test.ts checks them.
 */
export interface Shop {
  text: string;
  /** Lines of the statement with these words. */
  times: number;
}
const BUDGET = 120_000;
const LEARN_AT_MOST = 40_000;
const wordsIn = (text: string) => text.split(/\s+/).length;

/** Each shop as often as it came, or less often if that would be too many examples to learn. */
export function examplesFrom(known: readonly (Shop & { category: string })[]): string[][] {
  const cost = (most: number) =>
    known.reduce((n, s) => n + Math.min(s.times, most) * (6 + 5 * wordsIn(s.text)), 0);
  let most = Math.max(1, ...known.map((s) => s.times));
  while (most > 1 && cost(most) > LEARN_AT_MOST) most = Math.ceil(most / 2);
  return known.flatMap((s) =>
    Array.from({ length: Math.min(s.times, most) }, () => [s.text, s.category]),
  );
}

/** Lines per call: every line is scored under every category, word by word. */
export function chunkSize(texts: readonly string[], categories: number): number {
  const words = Math.max(1, ...texts.map(wordsIn));
  return Math.min(150, Math.max(5, Math.floor(BUDGET / (categories * (10 + 8 * words) + 20))));
}
export const chunks = <T>(all: readonly T[], size: number): T[][] =>
  Array.from({ length: Math.ceil(all.length / size) }, (_, i) =>
    all.slice(i * size, (i + 1) * size),
  );
