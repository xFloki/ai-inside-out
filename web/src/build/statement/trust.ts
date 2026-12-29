/**
 * When the tool may decide without asking. Being "sure" is not enough: a program that has never seen
 * a rent payment has no "Home" to choose, and it is sure about the wrong thing. Banks also repeat
 * words such as "direct debit", which look like evidence and say nothing about the shop.
 *
 * So a guess needs two things. Most of the telling words must be known in that category. And the
 * rarest word of the line, usually the shop's name, must be one of them.
 * trust.test.ts measures the rule on made-up statements that were not used to find it.
 */
export interface Answered {
  /** The pieces of the line, from `shopOf`. */
  words: readonly string[];
  category: string;
}

/** `shops`: the pieces of every shop in the statement, answered or not, to see which are rare. */
export function evidence(answered: readonly Answered[], shops: readonly (readonly string[])[]) {
  const known = new Map<string, Set<string>>();
  for (const { words, category } of answered) {
    const set = known.get(category) ?? new Set();
    words.forEach((w) => set.add(w));
    known.set(category, set);
  }
  const uses = new Map<string, number>();
  for (const words of shops) for (const w of new Set(words)) uses.set(w, (uses.get(w) ?? 0) + 1);
  const useOf = (word: string) => uses.get(word) ?? 0;
  const seenIn = (word: string) => [...known.values()].filter((set) => set.has(word)).length;
  return {
    backs(words: readonly string[], category: string): boolean {
      const here = known.get(category);
      if (!here || known.size < 3 || !words.length) return false;
      // A word that more than half of the categories share, such as "card", tells nothing.
      const telling = words.filter((w) => seenIn(w) <= known.size / 2);
      const most = telling.filter((w) => here.has(w)).length > telling.length / 2;
      const rarest = Math.min(...words.map(useOf));
      const name = words.filter((w) => useOf(w) === rarest);
      return most && name.every((w) => here.has(w) && seenIn(w) === 1);
    },
  };
}
