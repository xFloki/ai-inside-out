import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import {
  ACTIVATIONS,
  classify,
  collapse,
  countCorrect,
  decisionSegment,
  neuron,
  perceptronPass,
  tinyNetwork,
  weightedSum,
  type ActivationName,
  type TinyNetwork,
} from './neuron';

// The real exported files, so these tests fail if the export and the page drift apart.
const dataDir = new URL('../../../../public/data/m02_neural_networks/l01_neuron/', import.meta.url);
const loadJson = (name: string) =>
  JSON.parse(readFileSync(new URL(name, dataDir), 'utf8')) as { data: unknown };
const activationsFile = loadJson('activations.json');
const gatesFile = loadJson('gates.json');
const pointsFile = loadJson('points.json');
const xorFile = loadJson('xor_network.json');

const FILES = {
  'activations.json': activationsFile,
  'gates.json': gatesFile,
  'points.json': pointsFile,
  'xor_network.json': xorFile,
} as const;
const read = <T>(name: keyof typeof FILES): T => FILES[name].data as unknown as T;
const NAMES: ActivationName[] = ['step', 'sigmoid', 'tanh', 'relu'];

describe('browser neuron against the NumPy export', () => {
  it('activation curves', () => {
    const { z, curves } = read<{ z: number[]; curves: Record<ActivationName, number[]> }>(
      'activations.json',
    );
    for (const name of NAMES) {
      z.forEach((value, i) => expect(ACTIVATIONS[name](value)).toBeCloseTo(curves[name][i], 4));
    }
  });

  it('reference inputs', () => {
    const { reference } = read<{
      reference: {
        w: number[];
        b: number;
        inputs: number[][];
        z: number[];
        outputs: Record<ActivationName, number[]>;
      };
    }>('points.json');
    reference.inputs.forEach((x, i) => {
      expect(weightedSum(x, reference.w, reference.b)).toBeCloseTo(reference.z[i], 12);
      for (const name of NAMES) {
        expect(neuron(x, reference.w, reference.b, name)).toBeCloseTo(
          reference.outputs[name][i],
          4,
        );
      }
    });
  });

  it('the perceptron solutions classify their gates, and nothing classifies XOR', () => {
    const { inputs, gates } = read<{
      inputs: number[][];
      gates: Record<string, { targets: number[]; learned: boolean; w: number[]; b: number }>;
    }>('gates.json');
    expect(countCorrect(inputs, gates.and.targets, gates.and.w, gates.and.b)).toBe(4);
    expect(countCorrect(inputs, gates.or.targets, gates.or.w, gates.or.b)).toBe(4);
    expect(gates.xor.learned).toBe(false);
    let best = 0;
    for (let w1 = -3; w1 <= 3; w1 += 0.25)
      for (let w2 = -3; w2 <= 3; w2 += 0.25)
        for (let b = -3; b <= 3; b += 0.25)
          best = Math.max(best, countCorrect(inputs, gates.xor.targets, [w1, w2], b));
    expect(best).toBe(3);
  });

  it('the perceptron rule replays the exported history, pass by pass', () => {
    const { inputs, gates } = read<{
      inputs: number[][];
      gates: Record<
        string,
        { targets: number[]; history: { w: number[]; b: number; mistakes: number }[] }
      >;
    }>('gates.json');
    for (const gate of Object.values(gates)) {
      let state = { w: [0, 0], b: 0, mistakes: 0 };
      for (const entry of gate.history) {
        state = perceptronPass(inputs, gate.targets, state.w, state.b);
        expect(state).toEqual({ w: entry.w, b: entry.b, mistakes: entry.mistakes });
      }
    }
  });

  it('the two clusters of the playground can be separated by the perceptron rule', () => {
    const { points } = read<{ points: { x: number[][]; y: number[] } }>('points.json');
    let state = { w: [0, 0], b: 0, mistakes: 1 };
    let passes = 0;
    while (state.mistakes > 0 && passes < 100) {
      state = perceptronPass(points.x, points.y, state.w, state.b);
      passes++;
    }
    expect(state.mistakes).toBe(0);
  });

  it('the hand-wired XOR network, with and without its hidden activation', () => {
    const xor = read<{
      inputs: number[][];
      hidden: { w: number[][]; b: number[] };
      out: { w: number[]; b: number };
      with_step: { hidden: number[][]; output: number[] };
      without_activation: {
        hidden: number[][];
        output: number[];
        collapsed: { w: number[]; b: number };
      };
    }>('xor_network.json');
    const net: TinyNetwork = { hidden: xor.hidden, out: xor.out };
    xor.inputs.forEach((x, i) => {
      const on = tinyNetwork(net, x, true);
      expect(on.hidden).toEqual(xor.with_step.hidden[i]);
      expect(on.output).toBe(xor.with_step.output[i]);
      const off = tinyNetwork(net, x, false);
      expect(off.hidden).toEqual(xor.without_activation.hidden[i]);
      expect(off.output).toBe(xor.without_activation.output[i]);
      // The collapsed neuron gives the same weighted sum as the two layers without activation.
      const single = collapse(net);
      expect(weightedSum(x, single.w, single.b)).toBeCloseTo(off.z, 12);
    });
    expect(collapse(net)).toEqual(xor.without_activation.collapsed);
  });
});

describe('geometry helpers', () => {
  it('classify puts the boundary itself on the positive side, like step()', () => {
    expect(classify([1, 1], [1, 1], -2)).toBe(1);
    expect(classify([1, 0.9], [1, 1], -2)).toBe(0);
  });

  it('floating-point dust does not push a point off the line', () => {
    expect(weightedSum([1, 1], [1.15, 0.35], -1.5)).toBe(0);
    expect(classify([1, 1], [1.15, 0.35], -1.5)).toBe(1);
  });

  it('decision segment crosses the square where the weighted sum is zero', () => {
    const seg = decisionSegment([1, 2], -1, -2, 2)!; // x1 + 2 x2 - 1 = 0
    for (const [x, y] of seg) expect(x + 2 * y - 1).toBeCloseTo(0, 12);
    expect(decisionSegment([1, 0], 0, -2, 2)).toEqual([
      [0, -2],
      [0, 2],
    ]);
    expect(decisionSegment([0, 0], 1, -2, 2)).toBeNull();
    expect(decisionSegment([1, 1], 10, -2, 2)).toBeNull();
  });
});
