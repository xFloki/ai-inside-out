/**
 * When the tool may decide without asking. Being "sure" is not enough early on: a program that
 * has never seen a rent payment has no "Home" to choose, and it is sure about the wrong thing.
 * So a guess also needs evidence: half of the line's telling words must be known in that category.
 * trust.test.ts measures the rule on made-up statements that were not used to find it.
 */
export interface Answered {
  /** What the learner's `words` keeps of the line. */
  words: readonly string[];
  category: string;
}

export function evidence(answered: readonly Answered[]) {
  const known = new Map<string, Set<string>>();
  for (const { words, category } of answered) {
    const set = known.get(category) ?? new Set();
    words.forEach((w) => set.add(w));
    known.set(category, set);
  }
  const seenIn = (word: string) => [...known.values()].filter((set) => set.has(word)).length;
  return {
    /** With one or two categories every guess looks sure. */
    enough: known.size >= 3,
    /** A word that more than half of the categories share, such as "card", tells nothing. */
    backs(words: readonly string[], category: string): boolean {
      const telling = words.filter((w) => seenIn(w) <= known.size / 2);
      const has = telling.filter((w) => known.get(category)?.has(w)).length;
      return known.size >= 3 && telling.length > 0 && has / telling.length >= 0.5;
    },
  };
}
