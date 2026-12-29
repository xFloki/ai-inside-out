/** The last step of CLIP: compare one photo vector with a few text vectors. */

export interface Match {
  label: string;
  cosine: number;
  prob: number;
}

export function softmax(logits: readonly number[]): number[] {
  const top = Math.max(...logits);
  const weights = logits.map((z) => Math.exp(z - top));
  const sum = weights.reduce((a, b) => a + b, 0);
  return weights.map((w) => w / sum);
}

/** Row `i` of a matrix stored flat, as a view. */
export function row(flat: Float32Array, i: number, width: number): Float32Array {
  return flat.subarray(i * width, (i + 1) * width);
}

/** Dot product. CLIP's exported vectors have length 1, so this is the cosine similarity. */
export function dot(a: ArrayLike<number>, b: ArrayLike<number>): number {
  let sum = 0;
  for (let i = 0; i < a.length; i++) sum += (a[i] ?? 0) * (b[i] ?? 0);
  return sum;
}

/** Zero-shot classification over whatever labels are passed in, best first. */
export function classify(
  image: ArrayLike<number>,
  texts: readonly { label: string; vector: ArrayLike<number> }[],
  scale: number,
): Match[] {
  const cosines = texts.map(({ vector }) => dot(image, vector));
  const probs = softmax(cosines.map((c) => scale * c));
  return texts
    .map(({ label }, i) => ({ label, cosine: cosines[i] ?? 0, prob: probs[i] ?? 0 }))
    .sort((a, b) => b.prob - a.prob);
}

/** The largest chip (in px) with which `count` chips fit an area, wrapping onto lines. */
export function chipSize(count: number, width: number, height: number, gap: number): number {
  for (let size = 44; size > 4; size--) {
    const perLine = Math.floor((width + gap) / (size + gap));
    if (perLine > 0 && Math.ceil(count / perLine) * (size + gap) - gap <= height) return size;
  }
  return 4;
}
