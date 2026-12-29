import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { parseTensors, type TensorManifest } from '@core/data';
import {
  DEMO_DURATION,
  SIZE,
  centerLikeMnist,
  correlate,
  demoInk,
  forward,
  fromPixels,
  maxPool2,
  patchProducts,
  shiftImage,
  stroke,
  weightsFromTensors,
} from './cnn';

const DATA = new URL('../../../../public/data/m02_neural_networks/l05_cnn/', import.meta.url);
const read = <T>(name: string): T =>
  JSON.parse(readFileSync(new URL(name, DATA), 'utf8')).data as T;

interface Sample {
  index: number;
  label: number;
  predicted: number;
  confidence: number;
  pixels: number[];
}
interface Reference {
  index: number;
  label: number;
  logits: number[];
  sums: Record<'conv1' | 'pool1' | 'conv2' | 'pool2', number>;
}

const manifest = JSON.parse(
  readFileSync(new URL('weights.tensors.json', DATA), 'utf8'),
) as TensorManifest;
const bin = readFileSync(new URL('weights.bin', DATA));
const buffer = bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.byteLength) as ArrayBuffer;
const weights = weightsFromTensors(parseTensors(manifest, buffer));
const samples = read<{ examples: Sample[]; mistakes: Sample[] }>('samples.json');
const filters = read<{
  vertical_edge: number[][];
  horizontal_edge: number[][];
  example: { image: number[][]; vertical: number[][]; horizontal: number[][] };
}>('filters.json');

const total = (xs: Float32Array) => xs.reduce((a, b) => a + b, 0);

describe('the browser CNN against the Python exports', () => {
  it('has 9,098 parameters', () => {
    const count = Object.values(weights).reduce((n, w) => n + w.length, 0);
    expect(count).toBe(9098);
  });

  it('reproduces the reference logits and activation sums', () => {
    const byIndex = new Map(samples.examples.map((s) => [s.index, s]));
    const refs = read<{ samples: Reference[] }>('reference.json').samples;
    expect(refs.length).toBe(3);
    for (const ref of refs) {
      const acts = forward(weights, fromPixels(byIndex.get(ref.index)!.pixels));
      ref.logits.forEach((z, k) => expect(acts.logits[k]).toBeCloseTo(z, 3));
      for (const name of ['conv1', 'pool1', 'conv2', 'pool2'] as const) {
        expect(total(acts[name]) / ref.sums[name]).toBeCloseTo(1, 4);
      }
    }
  });

  it('classifies every exported digit as Python did, mistakes included', () => {
    for (const sample of [...samples.examples, ...samples.mistakes]) {
      const { probs } = forward(weights, fromPixels(sample.pixels));
      const predicted = probs.indexOf(Math.max(...probs));
      expect(predicted).toBe(sample.predicted);
      expect(Math.max(...probs)).toBeCloseTo(sample.confidence, 3);
    }
  });

  it('computes the 5x5 edge example of the page', () => {
    const { image, vertical, horizontal } = filters.example;
    const flat = image.flat();
    expect(Array.from(correlate(flat, 5, filters.vertical_edge.flat()))).toEqual(vertical.flat());
    expect(Array.from(correlate(flat, 5, filters.horizontal_edge.flat()))).toEqual(
      horizontal.flat(),
    );
    const { products, sum } = patchProducts(flat, 5, filters.vertical_edge.flat(), 0, 0);
    expect(products).toEqual([-0, 0, 1, -0, 0, 1, -0, 0, 1]);
    expect(sum).toBe(3);
  });

  it('pools by keeping the largest of each 2x2 block', () => {
    const input = Float32Array.from({ length: 16 }, (_, i) => i);
    expect(Array.from(maxPool2(input, 1, 4))).toEqual([5, 7, 13, 15]);
  });
});

describe('drawing helpers', () => {
  it('centers a drawing made in a corner, and leaves an empty one alone', () => {
    const ink = new Float32Array(SIZE * SIZE);
    stroke(ink, 2, 2, 2, 9); // a short vertical bar in the top-left corner
    const centered = centerLikeMnist(ink);
    let mass = 0;
    let cx = 0;
    let cy = 0;
    let top = SIZE;
    let bottom = -1;
    centered.forEach((v, k) => {
      mass += v;
      cx += v * ((k % SIZE) + 0.5);
      cy += v * (Math.floor(k / SIZE) + 0.5);
      if (v > 0.05) {
        top = Math.min(top, Math.floor(k / SIZE));
        bottom = Math.max(bottom, Math.floor(k / SIZE));
      }
    });
    expect(Math.abs(cx / mass - 14)).toBeLessThan(1);
    expect(Math.abs(cy / mass - 14)).toBeLessThan(1);
    expect(bottom - top + 1).toBe(20); // the long side fills the 20-pixel box
    expect(total(centerLikeMnist(new Float32Array(SIZE * SIZE)))).toBe(0);
  });

  it('shifts without wrapping around', () => {
    const image = new Float32Array(SIZE * SIZE);
    image[27] = 1; // top-right pixel
    expect(total(shiftImage(image, 1))).toBe(0);
    expect(shiftImage(image, -3)[24]).toBe(1);
  });

  it('the scripted demo draws a 2 and then a 7, and the network reads both', () => {
    const read = (t: number) => {
      const { probs } = forward(weights, centerLikeMnist(demoInk(t)));
      return probs.indexOf(Math.max(...probs));
    };
    expect(total(demoInk(0))).toBeGreaterThan(0); // the film does not open on a blank pad
    expect(read(DEMO_DURATION / 2 - 0.1)).toBe(2);
    expect(read(DEMO_DURATION - 0.1)).toBe(7);
  });
});
