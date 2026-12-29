/**
 * A multilayer perceptron that trains in the browser.
 *
 * This is a line-by-line port of lessons/m02_neural_networks/l02_mlp/mlp.py:
 * same layout of the weights (one row per neuron), same loss, same gradient,
 * same full-batch gradient descent. mlp.test.ts replays the NumPy reference
 * runs exported by that lesson and checks that the losses agree.
 *
 * Arrays are flat Float64Arrays in row-major order so a training step
 * allocates nothing.
 */
import { createRng, randn } from '@core/rng';

export type Activation = 'tanh' | 'relu';

export interface Layer {
  nIn: number;
  nOut: number;
  /** (nOut, nIn), row-major: W[j * nIn + i] is the weight from input i to neuron j. */
  W: Float64Array;
  /** (nOut,) */
  b: Float64Array;
}

export type Params = Layer[];

/** Weights as nested arrays, the way export.py writes them. */
export interface LayerJson {
  W: number[][];
  b: number[];
}

export function paramsFromJson(layers: readonly LayerJson[]): Params {
  return layers.map((layer) => {
    const nOut = layer.W.length;
    const nIn = layer.W[0].length;
    const W = new Float64Array(nOut * nIn);
    for (let j = 0; j < nOut; j++) W.set(layer.W[j], j * nIn);
    return { nIn, nOut, W, b: Float64Array.from(layer.b) };
  });
}

export function copyParams(params: Params): Params {
  return params.map((l) => ({ nIn: l.nIn, nOut: l.nOut, W: l.W.slice(), b: l.b.slice() }));
}

export function countParameters(params: Params): number {
  return params.reduce((n, l) => n + l.W.length + l.b.length, 0);
}

/**
 * Random starting weights for sizes such as [2, 4, 4, 1]: normal samples scaled
 * by sqrt(gain / nIn), biases at zero. Same formula as init_mlp in mlp.py, with
 * the site's seeded generator instead of NumPy's.
 */
export function initMlp(
  sizes: readonly number[],
  seed: number,
  activation: Activation = 'tanh',
): Params {
  const rng = createRng(seed);
  const gain = activation === 'relu' ? 2 : 1;
  const params: Params = [];
  for (let l = 0; l < sizes.length - 1; l++) {
    const nIn = sizes[l];
    const nOut = sizes[l + 1];
    const W = new Float64Array(nOut * nIn);
    const scale = Math.sqrt(gain / nIn);
    for (let k = 0; k < W.length; k++) W[k] = randn(rng) * scale;
    params.push({ nIn, nOut, W, b: new Float64Array(nOut) });
  }
  return params;
}

const sigmoid = (z: number): number => 1 / (1 + Math.exp(-z));

/**
 * Runs n points through the network. Returns every layer's output, input
 * included: outputs[0] is X, outputs[l] is (n, nOut of layer l) row-major,
 * and the last one holds the probabilities.
 */
export function forward(
  params: Params,
  X: Float64Array,
  n: number,
  activation: Activation = 'tanh',
  into?: Float64Array[],
): Float64Array[] {
  const outputs = into ?? allocateOutputs(params, n);
  outputs[0] = X;
  for (let l = 0; l < params.length; l++) {
    const { nIn, nOut, W, b } = params[l];
    const input = outputs[l];
    const out = outputs[l + 1];
    const last = l === params.length - 1;
    for (let r = 0; r < n; r++) {
      const rowIn = r * nIn;
      for (let j = 0; j < nOut; j++) {
        let z = b[j];
        const rowW = j * nIn;
        for (let i = 0; i < nIn; i++) z += input[rowIn + i] * W[rowW + i];
        out[r * nOut + j] = last
          ? sigmoid(z)
          : activation === 'tanh'
            ? Math.tanh(z)
            : Math.max(0, z);
      }
    }
  }
  return outputs;
}

export function allocateOutputs(params: Params, n: number): Float64Array[] {
  return [new Float64Array(0), ...params.map((l) => new Float64Array(n * l.nOut))];
}

/** Average surprise of the labels y (0 or 1) under the predictions p. */
export function crossEntropy(p: ArrayLike<number>, y: ArrayLike<number>, n: number): number {
  let total = 0;
  for (let r = 0; r < n; r++) {
    const q = Math.min(1 - 1e-12, Math.max(1e-12, p[r]));
    total += y[r] * Math.log(q) + (1 - y[r]) * Math.log(1 - q);
  }
  return -total / n;
}

export function accuracy(p: ArrayLike<number>, y: ArrayLike<number>, n: number): number {
  let right = 0;
  for (let r = 0; r < n; r++) if (p[r] >= 0.5 === (y[r] === 1)) right++;
  return right / n;
}

/** Scratch memory for training on n points, so steps do not allocate. */
export interface Workspace {
  n: number;
  outputs: Float64Array[];
  /** d loss / d z for each layer: (n, nOut). */
  deltas: Float64Array[];
  gradW: Float64Array[];
  gradB: Float64Array[];
}

export function createWorkspace(params: Params, n: number): Workspace {
  return {
    n,
    outputs: allocateOutputs(params, n),
    deltas: params.map((l) => new Float64Array(n * l.nOut)),
    gradW: params.map((l) => new Float64Array(l.W.length)),
    gradB: params.map((l) => new Float64Array(l.b.length)),
  };
}

/**
 * Gradient of the loss for every weight and bias, written into the workspace.
 * Expects `forward` to have filled ws.outputs. Mirrors `backward` in mlp.py.
 */
export function backward(
  params: Params,
  y: ArrayLike<number>,
  ws: Workspace,
  activation: Activation = 'tanh',
): void {
  const n = ws.n;
  const lastIndex = params.length - 1;
  const p = ws.outputs[lastIndex + 1];
  const lastDelta = ws.deltas[lastIndex];
  for (let r = 0; r < n; r++) lastDelta[r] = (p[r] - y[r]) / n; // sigmoid + cross-entropy

  for (let l = lastIndex; l >= 0; l--) {
    const { nIn, nOut, W } = params[l];
    const delta = ws.deltas[l];
    const input = ws.outputs[l];
    const gW = ws.gradW[l].fill(0);
    const gB = ws.gradB[l].fill(0);
    for (let r = 0; r < n; r++) {
      for (let j = 0; j < nOut; j++) {
        const d = delta[r * nOut + j];
        gB[j] += d;
        const rowW = j * nIn;
        for (let i = 0; i < nIn; i++) gW[rowW + i] += d * input[r * nIn + i];
      }
    }
    if (l > 0) {
      const prev = ws.deltas[l - 1]; // (n, nIn)
      for (let r = 0; r < n; r++) {
        for (let i = 0; i < nIn; i++) {
          let blame = 0;
          for (let j = 0; j < nOut; j++) blame += delta[r * nOut + j] * W[j * nIn + i];
          const h = input[r * nIn + i];
          prev[r * nIn + i] = blame * (activation === 'tanh' ? 1 - h * h : h > 0 ? 1 : 0);
        }
      }
    }
  }
}

/** One step of gradient descent on the whole dataset. Returns the loss before the step. */
export function gradientStep(
  params: Params,
  X: Float64Array,
  y: ArrayLike<number>,
  lr: number,
  ws: Workspace,
  activation: Activation = 'tanh',
): number {
  forward(params, X, ws.n, activation, ws.outputs);
  const loss = crossEntropy(ws.outputs[params.length], y, ws.n);
  backward(params, y, ws, activation);
  for (let l = 0; l < params.length; l++) {
    const { W, b } = params[l];
    const gW = ws.gradW[l];
    const gB = ws.gradB[l];
    for (let k = 0; k < W.length; k++) W[k] -= lr * gW[k];
    for (let k = 0; k < b.length; k++) b[k] -= lr * gB[k];
  }
  return loss;
}

/**
 * Centers of a size x size grid over [lo, hi]², row by row from the top, as a
 * flat (size * size, 2) array. Same layout as grid_points in mlp.py.
 */
export function gridPoints(size: number, lo: number, hi: number): Float64Array {
  const pts = new Float64Array(size * size * 2);
  const cell = (hi - lo) / size;
  for (let row = 0; row < size; row++) {
    for (let col = 0; col < size; col++) {
      const k = (row * size + col) * 2;
      pts[k] = lo + (col + 0.5) * cell;
      pts[k + 1] = hi - (row + 0.5) * cell;
    }
  }
  return pts;
}

/**
 * A training run that can be stepped, rewound and scrubbed. The state at step
 * k depends only on the starting weights and k, so `seek` gives the same
 * picture on every machine. Snapshots every `snapshotEvery` steps keep
 * scrubbing backwards fast.
 */
export class Trainer {
  readonly X: Float64Array;
  readonly y: Float64Array;
  readonly n: number;
  readonly lr: number;
  readonly activation: Activation;
  readonly sizes: number[];

  params: Params;
  step = 0;
  /** losses[k] is the loss before step k, so losses.length === step + 1 once measured. */
  losses: number[] = [];

  #ws: Workspace;
  #snapshots = new Map<number, Params>();
  #snapshotEvery: number;

  constructor(options: {
    init: Params;
    X: Float64Array;
    y: Float64Array;
    lr: number;
    activation?: Activation;
    snapshotEvery?: number;
  }) {
    this.X = options.X;
    this.y = options.y;
    this.n = options.y.length;
    this.lr = options.lr;
    this.activation = options.activation ?? 'tanh';
    this.params = copyParams(options.init);
    this.sizes = [options.init[0].nIn, ...options.init.map((l) => l.nOut)];
    this.#ws = createWorkspace(this.params, this.n);
    this.#snapshotEvery = options.snapshotEvery ?? 100;
    this.#snapshots.set(0, copyParams(options.init));
    this.losses = [this.#measure()];
  }

  #measure(): number {
    forward(this.params, this.X, this.n, this.activation, this.#ws.outputs);
    return crossEntropy(this.#ws.outputs[this.params.length], this.y, this.n);
  }

  /** Loss at the current step. */
  get loss(): number {
    return this.losses[this.step];
  }

  /** Share of points on the right side of 0.5 at the current step. */
  get accuracy(): number {
    forward(this.params, this.X, this.n, this.activation, this.#ws.outputs);
    return accuracy(this.#ws.outputs[this.params.length], this.y, this.n);
  }

  /** Advance by `count` steps of gradient descent. */
  advance(count = 1): void {
    for (let c = 0; c < count; c++) {
      gradientStep(this.params, this.X, this.y, this.lr, this.#ws, this.activation);
      this.step++;
      if (this.step % this.#snapshotEvery === 0 && !this.#snapshots.has(this.step)) {
        this.#snapshots.set(this.step, copyParams(this.params));
      }
      if (this.losses.length <= this.step) this.losses.push(this.#measure());
    }
  }

  /** Go to exactly step k, forwards or backwards. */
  seek(k: number): void {
    const target = Math.max(0, Math.round(k));
    if (target === this.step) return;
    if (target < this.step) {
      const from = Math.floor(target / this.#snapshotEvery) * this.#snapshotEvery;
      this.params = copyParams(this.#snapshots.get(from)!);
      this.step = from;
    }
    this.advance(target - this.step);
  }
}
