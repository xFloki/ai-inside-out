import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { EXAMPLES, descend, trace, type ExampleName, type Update } from './engine';
import {
  backwardSentence,
  buildSteps,
  forwardEquation,
  forwardSentence,
  gradName,
  nodeName,
  opGlyph,
  pushEquation,
  pushRule,
  updateEquation,
  updateSentence,
} from './story';

// The real exported files, so these tests fail if the export and the page drift apart.
const dataDir = new URL(
  '../../../../public/data/m02_neural_networks/l03_backprop/',
  import.meta.url,
);
const loadJson = (name: string) =>
  JSON.parse(readFileSync(new URL(name, dataDir), 'utf8')) as { data: unknown };
const graphsFile = loadJson('graphs.json');

const exported = graphsFile.data as unknown as {
  graphs: Record<
    ExampleName,
    { inputs: Record<string, number>; trainable: string[]; update: Update }
  >;
};
const make = (name: ExampleName) => trace(EXAMPLES[name](exported.graphs[name].inputs));
const neuron = make('neuron');
const reuse = make('reuse');
const chain = make('chain');

describe('steps', () => {
  it('inputs, one step per operation, the loss, one per backward push group, the update', () => {
    expect(buildSteps(neuron).map((s) => s.kind)).toEqual([
      'inputs',
      ...new Array(7).fill('forward'),
      'loss',
      ...new Array(7).fill('backward'),
      'update',
    ]);
    expect(buildSteps(chain)).toHaveLength(9);
    expect(buildSteps(reuse)).toHaveLength(7);
    expect(buildSteps(neuron)[3].label).toBe('Forward 3/7');
  });
});

describe('names', () => {
  it('unnamed nodes are called by their expression', () => {
    expect(nodeName(neuron, 2)).toBe('x1·w1');
    expect(nodeName(neuron, 6)).toBe('x1·w1 + x2·w2');
    expect(nodeName(neuron, 8)).toBe('z');
    expect(gradName(neuron, 6)).toBe('∂L/∂(x1·w1 + x2·w2)');
    expect(gradName(neuron, 1)).toBe('∂L/∂w1');
    expect(opGlyph('**2')).toBe('x²');
  });
});

describe('forward text', () => {
  it('states the arithmetic with the real numbers', () => {
    expect(forwardEquation(neuron, 2)).toBe('x1·w1 = 2.00 × 0.50 = 1.00');
    expect(forwardEquation(neuron, 5)).toBe('x2·w2 = 3.00 × (−1.00) = −3.00');
    expect(forwardEquation(neuron, 8)).toBe('z = x1·w1 + x2·w2 + b = −2.00 + 1.00 = −1.00');
    expect(forwardEquation(neuron, 9)).toBe('a = tanh(z) = tanh(−1.00) = −0.76');
    expect(forwardEquation(neuron, 11)).toBe('e = a − y = −0.76 − 1.00 = −1.76');
    expect(forwardEquation(neuron, 12)).toBe('L = e² = (−1.76)² = 3.10');
    expect(forwardEquation(reuse, 3)).toBe('L = s·x = 5.00 × 3.00 = 15.00');
    expect(forwardSentence(neuron, 9)).toContain('1 − a² = 0.42');
    expect(forwardSentence(chain, 2)).toContain('3.00 for w and 2.00 for x');
  });
});

describe('backward text', () => {
  it('writes each use of the chain rule with numbers and in symbols', () => {
    const last = neuron.backward_steps.length - 1;
    const step = neuron.backward_steps[last];
    expect(pushEquation(neuron, last, step.pushes[1])).toBe('∂L/∂w1 += 2.00 × (−1.48) = −2.96');
    expect(pushRule(neuron, step, step.pushes[1])).toBe('∂L/∂w1 += ∂(x1·w1)/∂w1 × ∂L/∂(x1·w1)');
    expect(backwardSentence(neuron, last)).toContain('holds a gradient of −1.48');
  });

  it('shows the sum when a gradient arrives along a second path', () => {
    const second = reuse.backward_steps[1];
    expect(pushEquation(reuse, 0, reuse.backward_steps[0].pushes[1])).toBe(
      '∂L/∂x += 5.00 × 1.00 = 5.00',
    );
    expect(pushEquation(reuse, 1, second.pushes[0])).toBe(
      '∂L/∂x += 1.00 × 3.00 = 3.00, total 5.00 + 3.00 = 8.00',
    );
    expect(backwardSentence(reuse, 1)).toContain('x already has a gradient from another path');
    expect(backwardSentence(reuse, 0)).not.toContain('already');
  });
});

describe('update text', () => {
  it('moves each parameter against its gradient', () => {
    const { trainable, update } = exported.graphs.neuron;
    const live = descend('neuron', exported.graphs.neuron.inputs, trainable, update.lr);
    expect(updateEquation(neuron, live, 'w1')).toBe('w1 = 0.50 − 0.1 × (−2.96) = 0.80');
    expect(updateSentence(neuron, live)).toContain('L = 0.0441 instead of 3.1032');
  });

  it('says so when the step is too large', () => {
    const { inputs, trainable } = exported.graphs.chain;
    const tooFar = descend('chain', inputs, trainable, 0.12);
    expect(updateSentence(chain, tooFar)).toContain('too large');
  });
});
