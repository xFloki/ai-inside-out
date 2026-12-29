/**
 * Byte-pair encoding in the browser: the same algorithm as
 * lessons/m03_text_to_numbers/l01_tokenization/bpe.py, so the page can train a
 * tokenizer on whatever the learner types and run GPT-2's real merge table.
 *
 * Tokens are ids. A single byte has its own value as id (0 to 255); the token
 * made by merge number i has id 256 + i. A merge is the pair of ids it glues.
 * bpe.test.ts checks this file against the Python exports, merge by merge.
 */

/** GPT-2's chunk pattern: contractions, runs of letters, digits or symbols, each with its leading space. */
const CHUNK_PATTERN =
  /'s|'t|'re|'ve|'m|'ll|'d| ?\p{L}+| ?\p{N}+| ?[^\s\p{L}\p{N}]+|\s+(?!\S)|\s+/gu;

const encoder = new TextEncoder();
const strictDecoder = new TextDecoder('utf-8', { fatal: true });

/** A merge: the ids of the left and right token it glues together. */
export type Merge = readonly [number, number];

/** Cut text into chunks. Joining the chunks gives the text back. */
export function pretokenize(text: string): string[] {
  return text.match(CHUNK_PATTERN) ?? [];
}

/** One number for a pair of ids, usable as a Map key. Ids stay far below 2^20. */
export const pairKey = (left: number, right: number): number => left * 1048576 + right;

/** Replace every occurrence of the pair (left, right) with the id `merged`, left to right. */
export function mergePair(
  tokens: readonly number[],
  left: number,
  right: number,
  merged: number,
): number[] {
  const out: number[] = [];
  let i = 0;
  while (i < tokens.length) {
    if (i + 1 < tokens.length && tokens[i] === left && tokens[i + 1] === right) {
      out.push(merged);
      i += 2;
    } else {
      out.push(tokens[i]);
      i += 1;
    }
  }
  return out;
}

/** What happened at one training step. */
export interface TrainingStep {
  /** The winning pair, as ids. */
  pair: Merge;
  /** How often it occurred. */
  count: number;
  /** The five most frequent pairs before the merge: [left id, right id, count]. */
  top: [number, number, number][];
  /** Tokens the corpus takes after this merge. */
  tokens: number;
}

export interface TrainingTrace {
  merges: Merge[];
  steps: TrainingStep[];
  /** Tokens the corpus takes before any merge: its length in bytes. */
  startTokens: number;
}

/**
 * Learn up to `numMerges` merges from `text`, recording every step.
 * Ties go to the pair seen first, as in the Python version.
 */
export function trainBpe(text: string, numMerges: number): TrainingTrace {
  const counts = new Map<string, number>();
  for (const chunk of pretokenize(text)) counts.set(chunk, (counts.get(chunk) ?? 0) + 1);
  let words = [...counts.entries()].map(([chunk, count]) => ({
    tokens: Array.from(encoder.encode(chunk)),
    count,
  }));
  const total = () => words.reduce((n, w) => n + w.tokens.length * w.count, 0);

  const trace: TrainingTrace = { merges: [], steps: [], startTokens: total() };
  for (let m = 0; m < numMerges; m++) {
    const pairs = new Map<number, { left: number; right: number; count: number }>();
    for (const { tokens, count } of words) {
      for (let i = 0; i + 1 < tokens.length; i++) {
        const key = pairKey(tokens[i], tokens[i + 1]);
        const entry = pairs.get(key);
        if (entry) entry.count += count;
        else pairs.set(key, { left: tokens[i], right: tokens[i + 1], count });
      }
    }
    if (pairs.size === 0) break;
    // A stable sort keeps first-seen order among equal counts.
    const ranked = [...pairs.values()].sort((a, b) => b.count - a.count);
    const best = ranked[0];
    const merged = 256 + m;
    words = words.map((w) => ({
      ...w,
      tokens: mergePair(w.tokens, best.left, best.right, merged),
    }));
    trace.merges.push([best.left, best.right]);
    trace.steps.push({
      pair: [best.left, best.right],
      count: best.count,
      top: ranked.slice(0, 5).map((p) => [p.left, p.right, p.count]),
      tokens: total(),
    });
  }
  return trace;
}

/** The bytes of every token: 256 single bytes, then one entry per merge. */
export function buildVocab(merges: readonly Merge[]): Uint8Array[] {
  const vocab: Uint8Array[] = [];
  for (let b = 0; b < 256; b++) vocab.push(Uint8Array.of(b));
  for (const [left, right] of merges) {
    const joined = new Uint8Array(vocab[left].length + vocab[right].length);
    joined.set(vocab[left]);
    joined.set(vocab[right], vocab[left].length);
    vocab.push(joined);
  }
  return vocab;
}

/** A token as readable text. Bytes that are not complete UTF-8 are printed as \xNN. */
export function tokenText(bytes: Uint8Array): string {
  try {
    return strictDecoder.decode(bytes);
  } catch {
    return Array.from(bytes, (b) =>
      b < 0x80 ? String.fromCharCode(b) : `\\x${b.toString(16).padStart(2, '0')}`,
    ).join('');
  }
}

/** Encode and decode with a list of merges. */
export class BpeTokenizer {
  readonly merges: readonly Merge[];
  readonly vocab: Uint8Array[];
  #rank = new Map<number, number>();
  #cache = new Map<string, number[]>();

  constructor(merges: readonly Merge[]) {
    this.merges = merges;
    this.vocab = buildVocab(merges);
    merges.forEach(([left, right], i) => this.#rank.set(pairKey(left, right), i));
  }

  /**
   * Replay the merges on one chunk, earliest-learned first.
   * `limit` uses only the first `limit` merges, as if training had stopped there.
   */
  encodeChunk(chunk: string, limit = this.merges.length): number[] {
    const cacheKey = `${limit}\u0000${chunk}`;
    const hit = this.#cache.get(cacheKey);
    if (hit) return hit;
    let tokens = Array.from(encoder.encode(chunk));
    while (tokens.length > 1) {
      let best = Infinity;
      for (let i = 0; i + 1 < tokens.length; i++) {
        const rank = this.#rank.get(pairKey(tokens[i], tokens[i + 1]));
        if (rank !== undefined && rank < best) best = rank;
      }
      if (best >= limit) break;
      const [left, right] = this.merges[best];
      tokens = mergePair(tokens, left, right, 256 + best);
    }
    if (this.#cache.size < 20000) this.#cache.set(cacheKey, tokens);
    return tokens;
  }

  /** Text to token ids. */
  encode(text: string, limit = this.merges.length): number[] {
    return pretokenize(text).flatMap((chunk) => this.encodeChunk(chunk, limit));
  }

  /** Token ids to text. */
  decode(ids: readonly number[]): string {
    const parts = ids.map((id) => this.vocab[id]);
    const bytes = new Uint8Array(parts.reduce((n, p) => n + p.length, 0));
    let offset = 0;
    for (const part of parts) {
      bytes.set(part, offset);
      offset += part.length;
    }
    return new TextDecoder().decode(bytes);
  }

  /** A token as readable text. */
  text(id: number): string {
    return tokenText(this.vocab[id]);
  }
}

/** Our ids to GPT-2's ids: only the 256 single bytes are numbered differently. */
export function toGpt2Ids(ids: readonly number[], byteOrder: readonly number[]): number[] {
  const position = new Map(byteOrder.map((byte, i) => [byte, i]));
  return ids.map((id) => (id < 256 ? (position.get(id) as number) : id));
}

/** One token per character (Unicode code point). */
export function charTokens(text: string): string[] {
  return Array.from(text);
}

/** One token per word or punctuation run. */
export function wordTokens(text: string): string[] {
  return pretokenize(text)
    .map((chunk) => chunk.trim())
    .filter((chunk) => chunk.length > 0);
}
