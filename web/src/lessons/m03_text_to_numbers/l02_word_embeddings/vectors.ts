/**
 * Nearest neighbors and analogies on a table of word vectors, in the browser.
 * The same arithmetic as `nearest` and `analogy` in
 * lessons/m03_text_to_numbers/l02_word_embeddings/word2vec.py; vectors.test.ts checks the
 * answers against the Python export.
 */

/** A table of word vectors. Rows are stored as int8 to keep the download small. */
export interface Embeddings {
  words: readonly string[];
  row: Map<string, number>;
  data: Int8Array;
  dim: number;
  /** Length of every row, so a dot product can be turned into a cosine. */
  norms: Float32Array;
}

export function prepare(words: readonly string[], data: Int8Array, dim: number): Embeddings {
  const norms = new Float32Array(words.length);
  for (let i = 0; i < words.length; i++) {
    let sum = 0;
    for (let d = 0, o = i * dim; d < dim; d++, o++) sum += data[o] * data[o];
    norms[i] = Math.sqrt(sum);
  }
  return { words, row: new Map(words.map((word, i) => [word, i])), data, dim, norms };
}

/** Row `i` scaled to length 1. */
export function unit(e: Embeddings, i: number): Float32Array {
  const out = new Float32Array(e.dim);
  const norm = e.norms[i] || 1;
  for (let d = 0, o = i * e.dim; d < e.dim; d++, o++) out[d] = e.data[o] / norm;
  return out;
}

/** Cosine similarity of `query` with every row. */
export function cosineToAll(e: Embeddings, query: Float32Array): Float32Array {
  let qn = 0;
  for (let d = 0; d < e.dim; d++) qn += query[d] * query[d];
  qn = Math.sqrt(qn) || 1;
  const scores = new Float32Array(e.words.length);
  for (let i = 0; i < e.words.length; i++) {
    let dot = 0;
    for (let d = 0, o = i * e.dim; d < e.dim; d++, o++) dot += e.data[o] * query[d];
    scores[i] = dot / ((e.norms[i] || 1) * qn);
  }
  return scores;
}

export interface Scored {
  index: number;
  word: string;
  cosine: number;
}

/** The `k` best-scoring rows, best first, skipping the rows in `exclude`. */
export function best(
  e: Embeddings,
  scores: Float32Array,
  k: number,
  exclude: ReadonlySet<number> = new Set(),
): Scored[] {
  const order = Array.from(scores.keys())
    .filter((i) => !exclude.has(i))
    .sort((i, j) => scores[j] - scores[i])
    .slice(0, k);
  return order.map((index) => ({ index, word: e.words[index], cosine: scores[index] }));
}

/** The point b - a + c: "a is to b as c is to ?". Each word's vector has length 1. */
export function analogyQuery(e: Embeddings, a: number, b: number, c: number): Float32Array {
  const [va, vb, vc] = [unit(e, a), unit(e, b), unit(e, c)];
  return vb.map((x, d) => x - va[d] + vc[d]);
}
