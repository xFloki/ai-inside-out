/**
 * One neuron, in the browser: a weighted sum, then an activation.
 * Mirrors lessons/m02_neural_networks/l01_neuron/neuron.py; neuron.test.ts
 * checks it against the numbers that lesson exports.
 */

export type ActivationName = 'step' | 'sigmoid' | 'tanh' | 'relu';

export const ACTIVATIONS: Record<ActivationName, (z: number) => number> = {
  step: (z) => (z >= 0 ? 1 : 0),
  sigmoid: (z) => 1 / (1 + Math.exp(-z)),
  tanh: (z) => Math.tanh(z),
  relu: (z) => Math.max(0, z),
};

/** What each activation's output means as a yes/no answer: the output value at the boundary z = 0. */
export const THRESHOLD: Record<ActivationName, number> = {
  step: 0.5,
  sigmoid: 0.5,
  tanh: 0,
  relu: 0,
};

/** The weighted sum z = w · x + b. */
export function weightedSum(x: readonly number[], w: readonly number[], b: number): number {
  let z = b;
  for (let i = 0; i < w.length; i++) z += x[i] * w[i];
  return z;
}

export function neuron(
  x: readonly number[],
  w: readonly number[],
  b: number,
  activation: ActivationName,
): number {
  return ACTIVATIONS[activation](weightedSum(x, w, b));
}

/** The class a neuron assigns to a point: 1 on the positive side of its line (z >= 0), else 0. */
export function classify(x: readonly number[], w: readonly number[], b: number): 0 | 1 {
  return weightedSum(x, w, b) >= 0 ? 1 : 0;
}

/** How many points land on the side of the line their label asks for. */
export function countCorrect(
  points: readonly (readonly number[])[],
  labels: readonly number[],
  w: readonly number[],
  b: number,
): number {
  let right = 0;
  for (let i = 0; i < points.length; i++) if (classify(points[i], w, b) === labels[i]) right++;
  return right;
}

/**
 * The two points where the decision line w · x + b = 0 crosses the edge of the
 * square [lo, hi]², or null when the line misses the square (or w is zero).
 */
export function decisionSegment(
  w: readonly number[],
  b: number,
  lo: number,
  hi: number,
): [[number, number], [number, number]] | null {
  const [w1, w2] = w;
  const hits: [number, number][] = [];
  const add = (x: number, y: number): void => {
    if (x < lo - 1e-9 || x > hi + 1e-9 || y < lo - 1e-9 || y > hi + 1e-9) return;
    if (hits.some(([hx, hy]) => Math.abs(hx - x) < 1e-9 && Math.abs(hy - y) < 1e-9)) return;
    hits.push([x + 0, y + 0]); // "+ 0" turns -0 into 0
  };
  if (w2 !== 0) {
    add(lo, -(w1 * lo + b) / w2);
    add(hi, -(w1 * hi + b) / w2);
  }
  if (w1 !== 0) {
    add(-(w2 * lo + b) / w1, lo);
    add(-(w2 * hi + b) / w1, hi);
  }
  return hits.length >= 2 ? [hits[0], hits[1]] : null;
}

/** A two-layer network of threshold neurons: the hand-wired XOR of the lesson. */
export interface TinyNetwork {
  hidden: { w: number[][]; b: number[] };
  out: { w: number[]; b: number };
}

/**
 * Output of the hand-wired network for one input. With `hiddenActivation`
 * false the hidden neurons pass their weighted sums on unchanged, which
 * collapses the network into a single neuron.
 */
export function tinyNetwork(net: TinyNetwork, x: readonly number[], hiddenActivation: boolean) {
  const hiddenSums = net.hidden.w.map((w, j) => weightedSum(x, w, net.hidden.b[j]));
  const hidden = hiddenActivation ? hiddenSums.map(ACTIVATIONS.step) : hiddenSums;
  const z = weightedSum(hidden, net.out.w, net.out.b);
  return { hiddenSums, hidden, z, output: ACTIVATIONS.step(z) };
}

/** The single neuron that two layers without an activation in between are equal to. */
export function collapse(net: TinyNetwork): { w: number[]; b: number } {
  const nIn = net.hidden.w[0].length;
  const w = Array.from({ length: nIn }, (_, i) =>
    net.out.w.reduce((sum, wOut, j) => sum + wOut * net.hidden.w[j][i], 0),
  );
  const b = net.out.w.reduce((sum, wOut, j) => sum + wOut * net.hidden.b[j], net.out.b);
  return { w, b };
}

/**
 * One pass of Rosenblatt's perceptron rule over the data, starting from (w, b):
 * for every point the neuron gets wrong, move the line towards it. Same loop
 * as train_perceptron in neuron.py.
 */
export function perceptronPass(
  points: readonly (readonly number[])[],
  labels: readonly number[],
  w: readonly number[],
  b: number,
  lr = 1,
): { w: number[]; b: number; mistakes: number } {
  const next = [...w];
  let bias = b;
  let mistakes = 0;
  for (let i = 0; i < points.length; i++) {
    const error = labels[i] - classify(points[i], next, bias); // 0 if right, +1 or -1 if wrong
    if (error === 0) continue;
    for (let k = 0; k < next.length; k++) next[k] += lr * error * points[i][k];
    bias += lr * error;
    mistakes++;
  }
  return { w: next, b: bias, mistakes };
}
