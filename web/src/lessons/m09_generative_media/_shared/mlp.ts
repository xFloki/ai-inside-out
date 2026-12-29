/**
 * A small multilayer perceptron that runs in the browser, for the weights the
 * generative-media lessons export from PyTorch (decoders, denoisers).
 *
 * Arrays are flat and row-major, as `loadTensors` returns them: a batch of n
 * inputs of width d is a Float32Array of length n * d.
 */
import type { Tensor } from '@core/data';

export interface Dense {
  /** Weights, row-major (nOut, nIn): PyTorch's `linear.weight`. */
  W: Float32Array;
  /** Biases (nOut): PyTorch's `linear.bias`. */
  b: Float32Array;
  nIn: number;
  nOut: number;
}

export type Activation = 'relu' | 'silu';

/** Builds a layer from two exported tensors (`W` of shape (nOut, nIn) and `b`). */
export function dense(W: Tensor, b: Tensor): Dense {
  const [nOut, nIn] = W.shape;
  if (b.shape[0] !== nOut) throw new Error(`Bias of ${b.shape[0]} for a layer of ${nOut} units.`);
  return { W: W.data as Float32Array, b: b.data as Float32Array, nIn, nOut };
}

/**
 * Collects layers named `<prefix>W1`, `<prefix>b1`, `<prefix>W2`, … from an
 * exported tensor file, in order, until one is missing.
 */
export function layersFrom(tensors: Record<string, Tensor>, prefix = ''): Dense[] {
  const layers: Dense[] = [];
  for (let i = 1; tensors[`${prefix}W${i}`]; i++) {
    layers.push(dense(tensors[`${prefix}W${i}`], tensors[`${prefix}b${i}`]));
  }
  if (layers.length === 0) throw new Error(`No layers named ${prefix}W1, ${prefix}W2, … found.`);
  return layers;
}

/** One layer for a batch: out[r] = W · x[r] + b, then the activation if given. */
export function denseForward(
  layer: Dense,
  x: Float32Array,
  n: number,
  activation: Activation | null,
): Float32Array {
  const { W, b, nIn, nOut } = layer;
  const out = new Float32Array(n * nOut);
  for (let r = 0; r < n; r++) {
    const xo = r * nIn;
    const oo = r * nOut;
    for (let j = 0; j < nOut; j++) {
      let acc = b[j];
      const wo = j * nIn;
      for (let i = 0; i < nIn; i++) acc += W[wo + i] * x[xo + i];
      if (activation === 'relu') acc = acc > 0 ? acc : 0;
      else if (activation === 'silu') acc = acc / (1 + Math.exp(-acc));
      out[oo + j] = acc;
    }
  }
  return out;
}

/**
 * The whole network for a batch of n inputs: the activation after every layer
 * but the last. Returns a new array of length n * (width of the last layer).
 */
export function mlpForward(
  layers: readonly Dense[],
  x: Float32Array,
  n: number,
  activation: Activation,
): Float32Array {
  let h = x;
  for (let i = 0; i < layers.length; i++) {
    h = denseForward(layers[i], h, n, i < layers.length - 1 ? activation : null);
  }
  return h;
}

/** Sigmoid of every element, in place. Turns a decoder's logits into pixels in [0, 1]. */
export function sigmoidInPlace(values: Float32Array): Float32Array {
  for (let i = 0; i < values.length; i++) values[i] = 1 / (1 + Math.exp(-values[i]));
  return values;
}

/**
 * The step or time, scaled to [0, 1], as sines and cosines at `nFreq`
 * frequencies: the same features as `time_features` in the Python lessons.
 * Writes 2 * nFreq numbers into `out` starting at `offset`.
 */
export function timeFeatures(t01: number, nFreq: number, out: Float32Array, offset: number): void {
  for (let k = 0; k < nFreq; k++) {
    const angle = t01 * 2 ** k * (Math.PI / 2);
    out[offset + k] = Math.sin(angle);
    out[offset + nFreq + k] = Math.cos(angle);
  }
}
