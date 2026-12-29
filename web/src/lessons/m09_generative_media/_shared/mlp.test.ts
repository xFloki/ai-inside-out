import { describe, expect, it } from 'vitest';
import { dense, denseForward, layersFrom, mlpForward, sigmoidInPlace, timeFeatures } from './mlp';
import type { Tensor } from '@core/data';

const tensor = (data: number[], shape: number[]): Tensor => ({
  data: new Float32Array(data),
  shape,
  dtype: 'float32',
});

describe('mlp', () => {
  // Two inputs, two hidden units, one output. Small enough to check by hand.
  const tensors = {
    W1: tensor([1, 2, -1, 0.5], [2, 2]),
    b1: tensor([0, 1], [2]),
    W2: tensor([2, -3], [1, 2]),
    b2: tensor([0.5], [1]),
  };

  it('computes a dense layer by hand', () => {
    const layer = dense(tensors.W1, tensors.b1);
    // x = (1, 1): row 1 gives 1 + 2 = 3, row 2 gives -1 + 0.5 + 1 = 0.5
    expect(Array.from(denseForward(layer, new Float32Array([1, 1]), 1, null))).toEqual([3, 0.5]);
    // x = (1, -2): row 1 gives 1 - 4 = -3 (ReLU: 0), row 2 gives -1 - 1 + 1 = -1 (ReLU: 0)
    expect(Array.from(denseForward(layer, new Float32Array([1, -2]), 1, 'relu'))).toEqual([0, 0]);
  });

  it('runs a batch through the whole network', () => {
    const layers = layersFrom(tensors);
    expect(layers.map((l) => [l.nIn, l.nOut])).toEqual([
      [2, 2],
      [2, 1],
    ]);
    // (1, 1): hidden (3, 0.5), output 2 * 3 - 3 * 0.5 + 0.5 = 5. (1, -2): hidden (0, 0), output 0.5.
    const out = mlpForward(layers, new Float32Array([1, 1, 1, -2]), 2, 'relu');
    expect(Array.from(out)).toEqual([5, 0.5]);
  });

  it('applies SiLU as x * sigmoid(x)', () => {
    const layer = dense(tensor([1], [1, 1]), tensor([0], [1]));
    const out = denseForward(layer, new Float32Array([2, -2]), 2, 'silu');
    expect(out[0]).toBeCloseTo(2 / (1 + Math.exp(-2)), 6);
    expect(out[1]).toBeCloseTo(-2 / (1 + Math.exp(2)), 6);
  });

  it('finds layers under a prefix and refuses an empty set', () => {
    const prefixed = { 'net/W1': tensors.W1, 'net/b1': tensors.b1 };
    expect(layersFrom(prefixed, 'net/')).toHaveLength(1);
    expect(() => layersFrom(prefixed, 'other/')).toThrow(/No layers/);
  });

  it('turns logits into pixels', () => {
    const pixels = sigmoidInPlace(new Float32Array([0, 100, -100]));
    expect(pixels[0]).toBeCloseTo(0.5, 6);
    expect(pixels[1]).toBeCloseTo(1, 6);
    expect(pixels[2]).toBeCloseTo(0, 6);
  });

  it('builds the time features of the Python lessons', () => {
    const out = new Float32Array(10);
    timeFeatures(1, 4, out, 2);
    // t = 1: angles are a quarter turn, half turn, 1 turn and 2 turns.
    const expected = [0, 0, 1, 0, 0, 0, 0, -1, 1, 1];
    expected.forEach((value, i) => expect(out[i]).toBeCloseTo(value, 6));
  });
});
