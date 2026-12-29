/**
 * Which stored keys and values survive an edit of the text.
 *
 * The key and the value of a letter in one block are made from a single vector: the residual
 * stream that enters the block at that position. If that vector is what it was, so are they.
 */
import type { GPT } from '@lessons/m04_transformer/_shared/gpt';

export const LESSON = 'm04_transformer/l07_kv_cache';
/** Rounding moves the last digits. The smallest real change found, over every one-letter edit, is 4e-4. */
const TOLERANCE = 1e-4;

/** The vectors that enter every block at every position, for one text read from scratch. */
export function blockInputs(gpt: GPT, ids: readonly number[]): Float32Array[][] {
  gpt.reset();
  for (const id of ids) gpt.append(id);
  return Array.from({ length: gpt.config.n_layer }, (_, layer) =>
    ids.map((_, t) => gpt.residual(2 * layer, t).slice()),
  );
}

/** [block][position of `after`]: is the vector there the same as in `before`? */
export function surviving(before: Float32Array[][], after: Float32Array[][]): boolean[][] {
  return after.map((row, layer) =>
    row.map((x, t) => {
      const old = before[layer][t];
      return old !== undefined && x.every((value, i) => Math.abs(value - old[i]) < TOLERANCE);
    }),
  );
}

/** Tokens that can be reused: everything before the first difference, but never the last token. */
export function reusable(before: readonly number[], after: readonly number[]): number {
  let same = 0;
  while (same < Math.min(before.length, after.length - 1) && before[same] === after[same]) same++;
  return same;
}
