import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import {
  EXAMPLES,
  Value,
  descend,
  trace,
  type ExampleName,
  type Graph,
  type Update,
} from './engine';
import {
  backwardSentence,
  buildSteps,
  expression,
  fmtLoss,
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
  it('every node of the three examples has a name of its own', () => {
    for (const graph of [chain, reuse, neuron]) {
      const labels = graph.nodes.map((n) => n.label);
      expect(labels.every((label) => label.length > 0)).toBe(true);
      expect(new Set(labels).size).toBe(labels.length);
    }
    expect(nodeName(neuron, 2)).toBe('p1');
    expect(nodeName(neuron, 6)).toBe('s');
    expect(nodeName(neuron, 8)).toBe('z');
    expect(gradName(neuron, 6)).toBe('∂L/∂s');
    expect(gradName(neuron, 1)).toBe('∂L/∂w1');
    expect(opGlyph('**2')).toBe('x²');
  });

  it('unnamed nodes are called by their expression', () => {
    const a = new Value(2, [], '', 'a');
    const b = new Value(3, [], '', 'b');
    const c = new Value(1, [], '', 'c');
    const graph = trace(a.mul(b).add(c).mul(c).named('out'));
    const product = graph.nodes.findIndex((n) => n.op === '*' && !n.label);
    const sum = graph.nodes.findIndex((n) => n.op === '+');
    expect(nodeName(graph, product)).toBe('a·b');
    expect(nodeName(graph, sum)).toBe('a·b + c');
    expect(gradName(graph, sum)).toBe('∂out/∂(a·b + c)');
    expect(expression(graph, graph.root)).toBe('(a·b + c)·c');
  });
});

describe('forward text', () => {
  it('states the arithmetic with the real numbers', () => {
    expect(forwardEquation(neuron, 2)).toBe('p1 = x1·w1 = 2.00 × 0.50 = 1.00');
    expect(forwardEquation(neuron, 5)).toBe('p2 = x2·w2 = 3.00 × (−1.00) = −3.00');
    expect(forwardEquation(neuron, 6)).toBe('s = p1 + p2 = 1.00 + (−3.00) = −2.00');
    expect(forwardEquation(neuron, 8)).toBe('z = s + b = −2.00 + 1.00 = −1.00');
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
    expect(pushRule(neuron, step, step.pushes[1])).toBe('∂L/∂w1 += ∂p1/∂w1 × ∂L/∂p1');
    expect(backwardSentence(neuron, last)).toContain('p1 holds a gradient of −1.48');
    const sum = neuron.backward_steps.find((b) => neuron.nodes[b.node].label === 's')!;
    expect(pushRule(neuron, sum, sum.pushes[0])).toBe('∂L/∂p1 += ∂s/∂p1 × ∂L/∂s');
  });

  it('never uses one symbol for two quantities on the first backward step', () => {
    // The root sends first. Its local slope is named by its expression, because
    // "∂L/∂e" is already the name of the gradient being filled in.
    const first = (graph: Graph) => {
      const step = graph.backward_steps[0];
      expect(step.node).toBe(graph.root);
      return step.pushes.map((push) => pushRule(graph, step, push));
    };
    expect(first(chain)).toEqual(['∂L/∂e += ∂(e²)/∂e × ∂L/∂L']);
    expect(first(neuron)).toEqual(['∂L/∂e += ∂(e²)/∂e × ∂L/∂L']);
    expect(first(reuse)).toEqual(['∂L/∂s += ∂(s·x)/∂s × ∂L/∂L', '∂L/∂x += ∂(s·x)/∂x × ∂L/∂L']);
    for (const graph of [chain, reuse, neuron]) {
      graph.backward_steps.forEach((step) => {
        for (const push of step.pushes) {
          const [left, right] = pushRule(graph, step, push).split(' += ');
          expect(right.split(' × ')).not.toContain(left);
        }
      });
    }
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

describe('loss formatting', () => {
  it('keeps four decimals only where they carry information', () => {
    expect(fmtLoss(15)).toBe('15.00');
    expect(fmtLoss(8.58)).toBe('8.58');
    expect(fmtLoss(3.1032139702975035)).toBe('3.1032');
    expect(fmtLoss(0.04408792636942054)).toBe('0.0441');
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

  it('does not say that nothing moved when the step lands at the mirror point', () => {
    const inputs = { w: 2, x: 2, y: 10 };
    const jump = descend('chain', inputs, ['w'], 0.25);
    expect(jump.params.w).toBe(8);
    expect(jump.loss_after).toBe(jump.loss_before);
    expect(updateSentence(chain, jump)).toContain('jumped over the minimum');
  });
});
