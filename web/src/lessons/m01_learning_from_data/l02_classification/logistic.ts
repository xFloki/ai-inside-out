/**
 * The arithmetic of the classification pieces, mirroring
 * lessons/m01_learning_from_data/l02_classification/logistic.py.
 * The training runs themselves come from Python (runs.json); this file only
 * evaluates a model the page already has. logistic.test.ts checks it against the export.
 */

export interface Model {
  w0: number;
  w1: number;
  b: number;
}

export const sigmoid = (z: number): number => 1 / (1 + Math.exp(-z));

/** The logit of a point: positive on the class-1 side of the boundary. */
export const logit = (m: Model, x: number, y: number): number => m.w0 * x + m.w1 * y + m.b;

export const probability = (m: Model, x: number, y: number): number => sigmoid(logit(m, x, y));

/** Cross-entropy of one prediction: −log of the probability given to the true class. */
export function pointLoss(p: number, label: number): number {
  const q = Math.min(1 - 1e-12, Math.max(1e-12, label === 1 ? p : 1 - p));
  return -Math.log(q);
}

export function meanLoss(m: Model, xs: number[], ys: number[], labels: number[]): number {
  let total = 0;
  for (let i = 0; i < xs.length; i++) total += pointLoss(probability(m, xs[i], ys[i]), labels[i]);
  return total / xs.length;
}

export function accuracy(m: Model, xs: number[], ys: number[], labels: number[]): number {
  let right = 0;
  for (let i = 0; i < xs.length; i++)
    if (probability(m, xs[i], ys[i]) >= 0.5 === (labels[i] === 1)) right++;
  return right / xs.length;
}

/**
 * The part of the line w·x + b = 0 inside the square [-r, r]², as two points,
 * or null when the model has no boundary yet (w = 0) or it misses the square.
 */
export function boundarySegment(m: Model, r: number): [[number, number], [number, number]] | null {
  const { w0, w1, b } = m;
  if (Math.abs(w0) < 1e-9 && Math.abs(w1) < 1e-9) return null;
  const hits: [number, number][] = [];
  const add = (x: number, y: number) => {
    if (Math.abs(x) <= r + 1e-9 && Math.abs(y) <= r + 1e-9) hits.push([x + 0, y + 0]); // + 0 turns -0 into 0
  };
  if (Math.abs(w1) > 1e-9) {
    add(-r, -(w0 * -r + b) / w1);
    add(r, -(w0 * r + b) / w1);
  }
  if (Math.abs(w0) > 1e-9) {
    add(-(w1 * -r + b) / w0, -r);
    add(-(w1 * r + b) / w0, r);
  }
  if (hits.length < 2) return null;
  // Keep the two hits that are farthest apart (corners can be hit twice).
  let best: [[number, number], [number, number]] = [hits[0], hits[1]];
  let bestD = -1;
  for (let i = 0; i < hits.length; i++)
    for (let j = i + 1; j < hits.length; j++) {
      const d = (hits[i][0] - hits[j][0]) ** 2 + (hits[i][1] - hits[j][1]) ** 2;
      if (d > bestD) {
        bestD = d;
        best = [hits[i], hits[j]];
      }
    }
  return bestD > 1e-12 ? best : null;
}
