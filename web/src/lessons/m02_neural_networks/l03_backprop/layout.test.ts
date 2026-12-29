import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { EXAMPLES, trace, type ExampleName, type Graph } from './engine';
import { assignGrid, bezierPoint, curvePath, layoutGraph, type GraphLayout } from './layout';

// The real exported files, so these tests fail if the export and the page drift apart.
const dataDir = new URL(
  '../../../../public/data/m02_neural_networks/l03_backprop/',
  import.meta.url,
);
const loadJson = (name: string) =>
  JSON.parse(readFileSync(new URL(name, dataDir), 'utf8')) as { data: unknown };
const graphsFile = loadJson('graphs.json');

const exported = graphsFile.data as unknown as {
  order: ExampleName[];
  graphs: Record<ExampleName, { inputs: Record<string, number> }>;
};
const graphs = Object.fromEntries(
  exported.order.map((name) => [name, trace(EXAMPLES[name](exported.graphs[name].inputs))]),
) as Record<ExampleName, Graph>;

const WIDTHS = [336, 420, 700, 1066, 1248];

function rect(layout: GraphLayout, id: number, pad = 0) {
  const n = layout.nodes[id];
  return {
    left: n.x - layout.nodeW / 2 - pad,
    right: n.x + layout.nodeW / 2 + pad,
    top: n.y - layout.nodeH / 2 - pad,
    bottom: n.y + layout.nodeH / 2 + pad,
  };
}

describe('grid assignment', () => {
  it('neuron: seven levels, inputs just before the operation that uses them', () => {
    const g = graphs.neuron;
    const { level, lane } = assignGrid(g.nodes, g.root);
    const at = (label: string) => g.nodes.find((n) => n.label === label)!.id;
    expect(Math.max(...level)).toBe(6);
    expect([at('x1'), at('w1'), at('x2'), at('w2')].map((id) => level[id])).toEqual([0, 0, 0, 0]);
    expect(level[at('b')]).toBe(level[at('z')] - 1);
    expect(level[at('y')]).toBe(level[at('e')] - 1);
    // The chain of operations runs in one straight lane.
    const chain = ['z', 'a', 'e', 'L'].map((label) => lane[at(label)]);
    expect(new Set(chain).size).toBe(1);
    expect(Math.max(...lane)).toBe(3);
  });

  it('every operation is at least one level after each of its parents', () => {
    for (const g of Object.values(graphs)) {
      const { level } = assignGrid(g.nodes, g.root);
      for (const n of g.nodes)
        for (const p of n.parents) expect(level[p]).toBeLessThan(level[n.id]);
    }
  });
});

describe('pixel layout', () => {
  for (const [name, g] of Object.entries(graphs)) {
    for (const width of WIDTHS) {
      const layout = layoutGraph(g.nodes, g.root, width);

      it(`${name} at ${width}px: nodes inside the box and not overlapping`, () => {
        for (const n of g.nodes) {
          const r = rect(layout, n.id);
          expect(r.left).toBeGreaterThanOrEqual(0);
          expect(r.right).toBeLessThanOrEqual(width);
          expect(r.top).toBeGreaterThanOrEqual(0);
          expect(r.bottom).toBeLessThanOrEqual(layout.height);
        }
        for (const a of g.nodes) {
          for (const b of g.nodes) {
            if (a.id >= b.id) continue;
            const ra = rect(layout, a.id);
            const rb = rect(layout, b.id);
            const apart =
              ra.right + 4 <= rb.left ||
              rb.right + 4 <= ra.left ||
              ra.bottom + 4 <= rb.top ||
              rb.bottom + 4 <= ra.top;
            expect(apart, `${a.id} and ${b.id} overlap`).toBe(true);
          }
        }
      });

      it(`${name} at ${width}px: parents come before children along the flow`, () => {
        for (const n of g.nodes) {
          for (const p of n.parents) {
            if (layout.orientation === 'horizontal') {
              expect(layout.nodes[p].x).toBeLessThan(layout.nodes[n.id].x);
            } else {
              expect(layout.nodes[p].y).toBeLessThan(layout.nodes[n.id].y);
            }
          }
        }
      });

      it(`${name} at ${width}px: edges stay in the box and never run through another node`, () => {
        expect(layout.edges).toHaveLength(g.nodes.reduce((s, n) => s + n.parents.length, 0));
        for (const edge of layout.edges) {
          for (let i = 0; i <= 40; i++) {
            const [x, y] = bezierPoint(edge.curve, i / 40);
            expect(x).toBeGreaterThanOrEqual(0);
            expect(x).toBeLessThanOrEqual(width);
            expect(y).toBeGreaterThanOrEqual(0);
            expect(y).toBeLessThanOrEqual(layout.height);
            for (const n of g.nodes) {
              if (n.id === edge.from || n.id === edge.to) continue;
              const r = rect(layout, n.id, 4);
              const inside = x > r.left && x < r.right && y > r.top && y < r.bottom;
              expect(inside, `edge ${edge.from}->${edge.to} crosses node ${n.id}`).toBe(false);
            }
          }
        }
      });
    }
  }

  it('flows left to right when there is room and top to bottom on a phone', () => {
    const g = graphs.neuron;
    expect(layoutGraph(g.nodes, g.root, 1066).orientation).toBe('horizontal');
    expect(layoutGraph(g.nodes, g.root, 336).orientation).toBe('vertical');
    expect(layoutGraph(g.nodes, g.root, 336, { orientation: 'horizontal' }).orientation).toBe(
      'horizontal',
    );
  });

  it('edges start at the parent and end at the child', () => {
    const g = graphs.reuse;
    const layout = layoutGraph(g.nodes, g.root, 1066);
    for (const edge of layout.edges) {
      const [x0] = bezierPoint(edge.curve, 0);
      const [x1] = bezierPoint(edge.curve, 1);
      expect(x0).toBeCloseTo(layout.nodes[edge.from].x + layout.nodeW / 2, 6);
      expect(x1).toBeCloseTo(layout.nodes[edge.to].x - layout.nodeW / 2, 6);
      expect(curvePath(edge.curve)).toMatch(/^M[-\d.,]+C[-\d., ]+$/);
    }
  });
});
