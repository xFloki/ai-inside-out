import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import {
  EXAMPLES,
  Value,
  descend,
  topologicalOrder,
  trace,
  type ExampleName,
  type Graph,
  type Update,
} from './engine';

// The real exported files, so these tests fail if the export and the page drift apart.
const dataDir = new URL(
  '../../../../public/data/m02_neural_networks/l03_backprop/',
  import.meta.url,
);
const loadJson = (name: string) =>
  JSON.parse(readFileSync(new URL(name, dataDir), 'utf8')) as { data: unknown };
const graphsFile = loadJson('graphs.json');

interface Exported extends Graph {
  title: string;
  inputs: Record<string, number>;
  trainable: string[];
  update: Update;
}

const exported = graphsFile.data as unknown as {
  order: ExampleName[];
  graphs: Record<ExampleName, Exported>;
};

describe('browser autograd against the Python engine', () => {
  for (const name of exported.order) {
    const reference = exported.graphs[name];

    it(`${name}: same graph, values and gradients`, () => {
      const graph = trace(EXAMPLES[name](reference.inputs));
      expect(graph.root).toBe(reference.root);
      expect(graph.forward_steps).toEqual(reference.forward_steps);
      expect(graph.nodes).toHaveLength(reference.nodes.length);
      graph.nodes.forEach((node, i) => {
        const ref = reference.nodes[i];
        expect(node.label).toBe(ref.label);
        expect(node.parents).toEqual(ref.parents);
        expect(node.op).toBe(ref.op);
        expect(node.value).toBeCloseTo(ref.value, 12);
        expect(node.grad).toBeCloseTo(ref.grad, 12);
        node.local_grads.forEach((g, k) => expect(g).toBeCloseTo(ref.local_grads[k], 12));
      });
    });

    it(`${name}: same backward pass, multiplication by multiplication`, () => {
      const graph = trace(EXAMPLES[name](reference.inputs));
      expect(graph.backward_steps).toHaveLength(reference.backward_steps.length);
      graph.backward_steps.forEach((step, i) => {
        const ref = reference.backward_steps[i];
        expect(step.node).toBe(ref.node);
        step.pushes.forEach((push, k) => {
          expect(push.to).toBe(ref.pushes[k].to);
          expect(push.local).toBeCloseTo(ref.pushes[k].local, 12);
          expect(push.upstream).toBeCloseTo(ref.pushes[k].upstream, 12);
          expect(push.contribution).toBeCloseTo(ref.pushes[k].contribution, 12);
          expect(push.total).toBeCloseTo(ref.pushes[k].total, 12);
        });
      });
    });

    it(`${name}: same gradient-descent step`, () => {
      const update = descend(name, reference.inputs, reference.trainable, reference.update.lr);
      expect(update.loss_before).toBeCloseTo(reference.update.loss_before, 12);
      expect(update.loss_after).toBeCloseTo(reference.update.loss_after, 12);
      for (const [label, value] of Object.entries(reference.update.params)) {
        expect(update.params[label]).toBeCloseTo(value, 12);
      }
    });
  }
});

describe('Value', () => {
  it('adds the gradients of a value used twice', () => {
    const x = new Value(3);
    const out = x.add(2).mul(x); // (x + 2) * x, d/dx = 2x + 2 = 8
    out.backward();
    expect(out.data).toBe(15);
    expect(x.grad).toBe(8);
  });

  it('does not double gradients when backward runs twice', () => {
    const loss = EXAMPLES.neuron(exported.graphs.neuron.inputs);
    loss.backward();
    const first = topologicalOrder(loss).map((v) => v.grad);
    loss.backward();
    expect(topologicalOrder(loss).map((v) => v.grad)).toEqual(first);
  });

  it('matches a nudge for other inputs than the defaults', () => {
    const inputs = { x1: -1.2, w1: 0.7, x2: 0.4, w2: 1.9, b: -0.3, y: 0.5 };
    const graph = trace(EXAMPLES.neuron(inputs));
    const eps = 1e-6;
    for (const label of ['w1', 'w2', 'b']) {
      const up = EXAMPLES.neuron({
        ...inputs,
        [label]: inputs[label as keyof typeof inputs] + eps,
      }).data;
      const down = EXAMPLES.neuron({
        ...inputs,
        [label]: inputs[label as keyof typeof inputs] - eps,
      }).data;
      const node = graph.nodes.find((n) => n.label === label)!;
      expect(node.grad).toBeCloseTo((up - down) / (2 * eps), 6);
    }
  });
});
