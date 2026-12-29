/**
 * Search in the browser, two ways. The same arithmetic as `search` and `keyword_scores`
 * in lessons/m03_text_to_numbers/l03_sentence_embeddings/embed.py; search.test.ts checks
 * both against the Python export.
 */
import type { Hit } from './data';

/** Cosine similarity of a unit vector with every row of a matrix of unit vectors. */
export function semanticScores(query: Float32Array, corpus: Float32Array, dim: number): number[] {
  const scores: number[] = [];
  for (let offset = 0; offset < corpus.length; offset += dim) {
    let dot = 0;
    for (let d = 0; d < dim; d++) dot += corpus[offset + d] * query[d];
    scores.push(dot);
  }
  return scores;
}

// prettier-ignore
const STOP_WORDS = new Set([
  'a', 'an', 'and', 'are', 'as', 'at', 'be', 'by', 'do', 'does', 'for', 'from', 'how', 'i',
  'in', 'is', 'it', 'my', 'of', 'on', 'or', 'so', 'that', 'the', 'to', 'was', 'what', 'when',
  'where', 'which', 'who', 'why', 'will', 'with', 'you', 'your',
]);

/** Lower-case words of a text, without the most common function words. */
export function contentWords(text: string): Set<string> {
  const words = text.toLowerCase().match(/[a-z0-9]+/g) ?? [];
  return new Set(words.filter((word) => !STOP_WORDS.has(word)));
}

/** The share of words two texts have in common (Jaccard), for every corpus sentence. */
export function keywordScores(query: string, corpus: readonly string[]): number[] {
  const q = contentWords(query);
  return corpus.map((sentence) => {
    const s = contentWords(sentence);
    let shared = 0;
    for (const word of q) if (s.has(word)) shared += 1;
    const union = q.size + s.size - shared;
    return union > 0 ? shared / union : 0;
  });
}

/** The `k` best rows, best first. Rows in `skip` and rows scoring `floor` or less are left out. */
export function top(scores: readonly number[], k: number, skip = -1, floor = -Infinity): Hit[] {
  return scores
    .map((score, index) => ({ index, score }))
    .filter((hit) => hit.index !== skip && hit.score > floor)
    .sort((a, b) => b.score - a.score || a.index - b.index)
    .slice(0, k);
}
