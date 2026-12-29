/**
 * The small CNN of this lesson, in the browser: the same arithmetic as
 * lessons/m02_neural_networks/l05_cnn/conv.py and model.py, on flat typed arrays.
 * Tested against the Python exports in cnn.test.ts.
 */
import type { Tensor } from '@core/data';

export const LESSON = 'm02_neural_networks/l05_cnn';
export const SIZE = 28;
export const CHANNELS = [8, 16] as const;
export const N_CLASSES = 10;

export interface Weights {
  conv1W: Float32Array; // (8, 1, 3, 3)
  conv1B: Float32Array; // (8,)
  conv2W: Float32Array; // (16, 8, 3, 3)
  conv2B: Float32Array; // (16,)
  fcW: Float32Array; // (10, 784)
  fcB: Float32Array; // (10,)
}

export interface Activations {
  conv1: Float32Array; // (8, 28, 28) after ReLU
  pool1: Float32Array; // (8, 14, 14)
  conv2: Float32Array; // (16, 14, 14) after ReLU
  pool2: Float32Array; // (16, 7, 7)
  logits: Float32Array; // (10,)
  probs: Float32Array; // (10,)
}

/** Picks the six arrays out of what loadTensors(LESSON, 'weights') returns. */
export function weightsFromTensors(tensors: Record<string, Tensor>): Weights {
  const get = (name: string) => {
    const tensor = tensors[name];
    if (!tensor) throw new Error(`weights file has no tensor "${name}"`);
    return tensor.data as Float32Array;
  };
  return {
    conv1W: get('conv1.weight'),
    conv1B: get('conv1.bias'),
    conv2W: get('conv2.weight'),
    conv2B: get('conv2.bias'),
    fcW: get('fc.weight'),
    fcB: get('fc.bias'),
  };
}

/**
 * A 3x3 convolutional layer with a border of zeros, followed by ReLU.
 * input: (inC, size, size), weight: (outC, inC, 3, 3). Returns (outC, size, size).
 */
export function conv3x3Relu(
  input: Float32Array,
  inC: number,
  size: number,
  weight: Float32Array,
  bias: Float32Array,
): Float32Array {
  const outC = bias.length;
  const area = size * size;
  const out = new Float32Array(outC * area);
  for (let o = 0; o < outC; o++) {
    const base = o * area;
    for (let c = 0; c < inC; c++) {
      const w = (o * inC + c) * 9;
      const src = c * area;
      for (let i = 0; i < size; i++) {
        for (let j = 0; j < size; j++) {
          let acc = 0;
          for (let di = -1; di <= 1; di++) {
            const y = i + di;
            if (y < 0 || y >= size) continue;
            for (let dj = -1; dj <= 1; dj++) {
              const x = j + dj;
              if (x < 0 || x >= size) continue;
              acc += input[src + y * size + x] * weight[w + (di + 1) * 3 + (dj + 1)];
            }
          }
          out[base + i * size + j] += acc;
        }
      }
    }
    for (let k = 0; k < area; k++) {
      const v = out[base + k] + bias[o];
      out[base + k] = v > 0 ? v : 0;
    }
  }
  return out;
}

/** 2x2 max pooling: (channels, size, size) -> (channels, size / 2, size / 2). */
export function maxPool2(input: Float32Array, channels: number, size: number): Float32Array {
  const half = size >> 1;
  const out = new Float32Array(channels * half * half);
  for (let c = 0; c < channels; c++) {
    for (let i = 0; i < half; i++) {
      for (let j = 0; j < half; j++) {
        const p = c * size * size + 2 * i * size + 2 * j;
        out[c * half * half + i * half + j] = Math.max(
          input[p],
          input[p + 1],
          input[p + size],
          input[p + size + 1],
        );
      }
    }
  }
  return out;
}

/** Runs one 28x28 image (values in [0, 1]) through the network and keeps every step. */
export function forward(w: Weights, image: Float32Array): Activations {
  const [c1, c2] = CHANNELS;
  const conv1 = conv3x3Relu(image, 1, SIZE, w.conv1W, w.conv1B);
  const pool1 = maxPool2(conv1, c1, SIZE);
  const conv2 = conv3x3Relu(pool1, c1, SIZE / 2, w.conv2W, w.conv2B);
  const pool2 = maxPool2(conv2, c2, SIZE / 2);
  const logits = new Float32Array(N_CLASSES);
  const n = pool2.length;
  for (let k = 0; k < N_CLASSES; k++) {
    let acc = w.fcB[k];
    for (let i = 0; i < n; i++) acc += w.fcW[k * n + i] * pool2[i];
    logits[k] = acc;
  }
  let max = -Infinity;
  for (const z of logits) max = Math.max(max, z);
  const probs = new Float32Array(N_CLASSES);
  let total = 0;
  for (let k = 0; k < N_CLASSES; k++) total += probs[k] = Math.exp(logits[k] - max);
  for (let k = 0; k < N_CLASSES; k++) probs[k] /= total;
  return { conv1, pool1, conv2, pool2, logits, probs };
}

/**
 * One filter over one image with no border: (size, size) and (3, 3) -> (size - 2, size - 2).
 * This is `correlate2d` from conv.py.
 */
export function correlate(
  image: ArrayLike<number>,
  size: number,
  kernel: ArrayLike<number>,
): Float32Array {
  const outSize = size - 2;
  const out = new Float32Array(outSize * outSize);
  for (let i = 0; i < outSize; i++) {
    for (let j = 0; j < outSize; j++) {
      let acc = 0;
      for (let di = 0; di < 3; di++) {
        for (let dj = 0; dj < 3; dj++) {
          acc += image[(i + di) * size + j + dj] * kernel[di * 3 + dj];
        }
      }
      out[i * outSize + j] = acc;
    }
  }
  return out;
}

/** The nine products of a filter laid over the patch whose top-left corner is (row, col). */
export function patchProducts(
  image: ArrayLike<number>,
  size: number,
  kernel: ArrayLike<number>,
  row: number,
  col: number,
): { patch: number[]; products: number[]; sum: number } {
  const patch: number[] = [];
  const products: number[] = [];
  let sum = 0;
  for (let di = 0; di < 3; di++) {
    for (let dj = 0; dj < 3; dj++) {
      const value = image[(row + di) * size + col + dj];
      patch.push(value);
      products.push(value * kernel[di * 3 + dj]);
      sum += value * kernel[di * 3 + dj];
    }
  }
  return { patch, products, sum };
}

// ── Drawing ──────────────────────────────────────────────────────────────────

/** Brush radius in cells. MNIST strokes are about 2 to 3 pixels wide. */
export const BRUSH = 1.25;

/** Adds a soft round dot of ink at (x, y), in cell coordinates. Ink only ever gets darker. */
export function stamp(ink: Float32Array, x: number, y: number, radius = BRUSH): void {
  const reach = Math.ceil(radius + 1);
  for (let i = Math.floor(y - reach); i <= Math.ceil(y + reach); i++) {
    if (i < 0 || i >= SIZE) continue;
    for (let j = Math.floor(x - reach); j <= Math.ceil(x + reach); j++) {
      if (j < 0 || j >= SIZE) continue;
      const d = Math.hypot(j + 0.5 - x, i + 0.5 - y);
      const value = Math.min(1, Math.max(0, radius + 0.5 - d)); // full ink inside, a soft rim
      if (value > ink[i * SIZE + j]) ink[i * SIZE + j] = value;
    }
  }
}

/** Ink along the segment from (x0, y0) to (x1, y1): a dot every half cell. */
export function stroke(
  ink: Float32Array,
  x0: number,
  y0: number,
  x1: number,
  y1: number,
  radius = BRUSH,
): void {
  const steps = Math.max(1, Math.ceil(Math.hypot(x1 - x0, y1 - y0) * 2));
  for (let s = 0; s <= steps; s++) {
    stamp(ink, x0 + ((x1 - x0) * s) / steps, y0 + ((y1 - y0) * s) / steps, radius);
  }
}

/** Ink along the first `fraction` (0..1) of a polyline, measured by length. */
export function strokePath(
  ink: Float32Array,
  points: readonly (readonly [number, number])[],
  fraction = 1,
): void {
  let total = 0;
  for (let i = 1; i < points.length; i++) {
    total += Math.hypot(points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]);
  }
  let budget = total * Math.min(1, Math.max(0, fraction));
  if (budget <= 0) return;
  for (let i = 1; i < points.length && budget > 0; i++) {
    const [x0, y0] = points[i - 1];
    const [x1, y1] = points[i];
    const length = Math.hypot(x1 - x0, y1 - y0);
    const part = Math.min(1, budget / (length || 1));
    stroke(ink, x0, y0, x0 + (x1 - x0) * part, y0 + (y1 - y0) * part);
    budget -= length;
  }
}

/**
 * Puts a drawing where MNIST digits are: scaled so that it fits a 20x20 box,
 * then moved so that its center of mass is at the center of the 28x28 image.
 * An empty drawing comes back unchanged.
 */
export function centerLikeMnist(ink: Float32Array): Float32Array {
  let top = SIZE;
  let left = SIZE;
  let bottom = -1;
  let right = -1;
  for (let i = 0; i < SIZE; i++) {
    for (let j = 0; j < SIZE; j++) {
      if (ink[i * SIZE + j] > 0.05) {
        top = Math.min(top, i);
        bottom = Math.max(bottom, i);
        left = Math.min(left, j);
        right = Math.max(right, j);
      }
    }
  }
  if (bottom < 0) return ink.slice();
  const h = bottom - top + 1;
  const w = right - left + 1;
  const scale = 20 / Math.max(h, w);
  const sh = Math.max(1, Math.round(h * scale));
  const sw = Math.max(1, Math.round(w * scale));

  // Resample the bounding box to (sh, sw) with bilinear interpolation.
  const scaled = new Float32Array(sh * sw);
  let mass = 0;
  let cy = 0;
  let cx = 0;
  for (let i = 0; i < sh; i++) {
    for (let j = 0; j < sw; j++) {
      const y = top + ((i + 0.5) * h) / sh - 0.5;
      const x = left + ((j + 0.5) * w) / sw - 0.5;
      const y0 = Math.min(SIZE - 1, Math.max(0, Math.floor(y)));
      const x0 = Math.min(SIZE - 1, Math.max(0, Math.floor(x)));
      const y1 = Math.min(SIZE - 1, y0 + 1);
      const x1 = Math.min(SIZE - 1, x0 + 1);
      const fy = Math.min(1, Math.max(0, y - y0));
      const fx = Math.min(1, Math.max(0, x - x0));
      const value =
        ink[y0 * SIZE + x0] * (1 - fy) * (1 - fx) +
        ink[y0 * SIZE + x1] * (1 - fy) * fx +
        ink[y1 * SIZE + x0] * fy * (1 - fx) +
        ink[y1 * SIZE + x1] * fy * fx;
      scaled[i * sw + j] = value;
      mass += value;
      cy += value * (i + 0.5);
      cx += value * (j + 0.5);
    }
  }
  if (mass <= 0) return ink.slice();
  const offY = Math.round(SIZE / 2 - cy / mass);
  const offX = Math.round(SIZE / 2 - cx / mass);
  const out = new Float32Array(SIZE * SIZE);
  for (let i = 0; i < sh; i++) {
    for (let j = 0; j < sw; j++) {
      const y = i + offY;
      const x = j + offX;
      if (y >= 0 && y < SIZE && x >= 0 && x < SIZE) out[y * SIZE + x] = scaled[i * sw + j];
    }
  }
  return out;
}

/** Moves an image sideways by whole pixels, filling with zeros (no wrap-around). */
export function shiftImage(image: Float32Array, dx: number): Float32Array {
  const out = new Float32Array(SIZE * SIZE);
  for (let i = 0; i < SIZE; i++) {
    for (let j = 0; j < SIZE; j++) {
      const x = j - dx;
      if (x >= 0 && x < SIZE) out[i * SIZE + j] = image[i * SIZE + x];
    }
  }
  return out;
}

/** Pixel values 0..255 (as exported) to ink 0..1. */
export function fromPixels(pixels: readonly number[]): Float32Array {
  return Float32Array.from(pixels, (p) => p / 255);
}

// ── A scripted drawing, for the captured clip and for learners without a pointer ──

/** Hand-made pen paths in cell coordinates. Illustrative: they only move the pen. */
export const DEMO_PATHS: Record<string, readonly (readonly [number, number])[]> = {
  '2': [
    [8.5, 9.5], [10, 7.5], [12.5, 6.2], [15.5, 6.2], [18, 7.6], [19, 10], [18.2, 12.8],
    [15.5, 15.8], [12, 18.8], [8.8, 21.8], [13, 21.8], [20, 21.8],
  ],
  '7': [
    [8, 7], [13, 7], [19.5, 7], [17.5, 10.5], [15.3, 14.5], [13.6, 18.5], [12.5, 22],
  ],
}; // prettier-ignore

export const DEMO_DURATION = 8;

/** The drawing at time t of the scripted demo: a 2 appears, is held, then a 7. */
export function demoInk(t: number): Float32Array {
  const ink = new Float32Array(SIZE * SIZE);
  const half = DEMO_DURATION / 2;
  const digit = t < half ? '2' : '7';
  const local = t < half ? t : t - half;
  const progress = local / (half * 0.7); // draw for 70% of the slot, then hold
  // The first digit starts with a quarter of its stroke: a film should not open on a blank pad.
  strokePath(ink, DEMO_PATHS[digit], digit === '2' ? 0.25 + 0.75 * progress : progress);
  return ink;
}
