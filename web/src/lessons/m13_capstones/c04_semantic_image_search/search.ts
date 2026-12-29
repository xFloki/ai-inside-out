/** The search of search.py and the loss of contrastive.py, on the exported vectors. */
export const LESSON = 'm13_capstones/c04_semantic_image_search';
export const DIM = 512;

export interface IndexData {
  photos: string[];
  usual: number[];
  sentences: string[];
  answers: Record<string, string[]>;
  by_name: Record<string, string[]>;
  reference: { clip: string[][]; corrected: string[][] };
  batch: { photo: string; caption: string }[];
  batch_loss: Record<string, number>;
}

export const row = (table: Float32Array, i: number) => table.subarray(i * DIM, (i + 1) * DIM);

export function dot(a: ArrayLike<number>, b: ArrayLike<number>): number {
  let sum = 0;
  for (let i = 0; i < a.length; i++) sum += a[i] * b[i];
  return sum;
}

export interface Hit {
  index: number;
  score: number;
}

/** Every photo with its score, best first. `usual` is subtracted when it is given. */
export function rank(photos: Float32Array, query: Float32Array, usual?: number[]): Hit[] {
  return Array.from({ length: photos.length / DIM }, (_, index) => ({
    index,
    score: dot(row(photos, index), query) - (usual?.[index] ?? 0),
  })).sort((a, b) => b.score - a.score);
}

export function softmax(values: number[]): number[] {
  const max = Math.max(...values);
  const e = values.map((v) => Math.exp(v - max));
  const sum = e.reduce((a, b) => a + b, 0);
  return e.map((v) => v / sum);
}

/** The mean of one multiple-choice question per row and one per column. */
export function clipLoss(table: number[][], scale: number): number {
  const n = table.length;
  const ask = (rows: number[][]) =>
    rows.reduce((sum, r, i) => sum - Math.log(softmax(r.map((v) => v * scale))[i]), 0) / n;
  const turned = table.map((_, j) => table.map((r) => r[j]));
  return (ask(table) + ask(turned)) / 2;
}
