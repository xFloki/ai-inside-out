/**
 * A tiny automatic-differentiation engine, in the browser.
 *
 * This is a port of lessons/m02_neural_networks/l03_backprop/engine.py and
 * graph.py: a `Value` remembers its parents and its local derivatives, and
 * `trace` records the forward order and every chain-rule multiplication of
 * the backward pass. engine.test.ts checks it against the graphs exported by
 * the Python version, number for number.
 */

export class Value {
  data: number;
  /** d(final output) / d(this value), filled in by backward(). */
  grad = 0;
  parents: readonly Value[];
  /** d(this value) / d(each parent). */
  localGrads: readonly number[] = [];
  op: string;
  label: string;

  constructor(data: number, parents: readonly Value[] = [], op = '', label = '') {
    this.data = data;
    this.parents = parents;
    this.op = op;
    this.label = label;
  }

  #make(data: number, parents: readonly Value[], op: string, localGrads: number[]): Value {
    const out = new Value(data, parents, op);
    out.localGrads = localGrads;
    return out;
  }

  add(other: Value | number): Value {
    const o = asValue(other);
    return this.#make(this.data + o.data, [this, o], '+', [1, 1]);
  }

  mul(other: Value | number): Value {
    const o = asValue(other);
    return this.#make(this.data * o.data, [this, o], '*', [o.data, this.data]);
  }

  sub(other: Value | number): Value {
    const o = asValue(other);
    return this.#make(this.data - o.data, [this, o], '-', [1, -1]);
  }

  pow(exponent: number): Value {
    return this.#make(this.data ** exponent, [this], `**${exponent}`, [
      exponent * this.data ** (exponent - 1),
    ]);
  }

  tanh(): Value {
    const t = Math.tanh(this.data);
    return this.#make(t, [this], 'tanh', [1 - t ** 2]);
  }

  named(label: string): this {
    this.label = label;
    return this;
  }

  /** Fill in `grad` for every value this one depends on. */
  backward(): void {
    const order = topologicalOrder(this);
    for (const node of order) node.grad = 0;
    this.grad = 1;
    for (let i = order.length - 1; i >= 0; i--) {
      const node = order[i];
      node.parents.forEach((parent, k) => {
        parent.grad += node.localGrads[k] * node.grad; // the chain rule, one edge at a time
      });
    }
  }
}

function asValue(x: Value | number): Value {
  return x instanceof Value ? x : new Value(x);
}

/** Every value `root` depends on, each one after all of its parents. */
export function topologicalOrder(root: Value): Value[] {
  const order: Value[] = [];
  const seen = new Set<Value>();
  const visit = (node: Value): void => {
    if (seen.has(node)) return;
    seen.add(node);
    node.parents.forEach(visit);
    order.push(node);
  };
  visit(root);
  return order;
}

// ------------------------------------------------------------------- tracing

export interface GraphNode {
  id: number;
  label: string;
  op: string;
  value: number;
  grad: number;
  parents: number[];
  local_grads: number[];
}

export interface Push {
  /** The parent that receives the gradient. */
  to: number;
  /** d node / d parent. */
  local: number;
  /** d L / d node. */
  upstream: number;
  /** local × upstream. */
  contribution: number;
  /** The parent's gradient after adding this contribution. */
  total: number;
}

export interface BackwardStep {
  node: number;
  pushes: Push[];
}

export interface Graph {
  nodes: GraphNode[];
  root: number;
  /** Ids of the operation nodes in the order the forward pass computes them. */
  forward_steps: number[];
  backward_steps: BackwardStep[];
}

/** The graph under `root` as plain data, with a step-by-step backward pass. */
export function trace(root: Value): Graph {
  const order = topologicalOrder(root);
  const ids = new Map(order.map((node, index) => [node, index]));
  root.backward();

  const nodes: GraphNode[] = order.map((node, id) => ({
    id,
    label: node.label,
    op: node.op,
    value: node.data,
    grad: node.grad,
    parents: node.parents.map((p) => ids.get(p)!),
    local_grads: [...node.localGrads],
  }));

  const running = new Array<number>(order.length).fill(0);
  running[ids.get(root)!] = 1;
  const backward_steps: BackwardStep[] = [];
  for (let i = order.length - 1; i >= 0; i--) {
    const node = order[i];
    if (node.parents.length === 0) continue;
    const upstream = running[i];
    const pushes = node.parents.map((parent, k) => {
      const to = ids.get(parent)!;
      const local = node.localGrads[k];
      running[to] += local * upstream;
      return { to, local, upstream, contribution: local * upstream, total: running[to] };
    });
    backward_steps.push({ node: i, pushes });
  }

  return {
    nodes,
    root: ids.get(root)!,
    forward_steps: nodes.filter((n) => n.parents.length > 0).map((n) => n.id),
    backward_steps,
  };
}

// ------------------------------------------------------------------ examples

export type ExampleName = 'chain' | 'reuse' | 'neuron';
export type Inputs = Record<string, number>;

/** The three expressions of the lesson, built exactly as graph.py builds them. */
export const EXAMPLES: Record<ExampleName, (inputs: Inputs) => Value> = {
  // L = (w * x - y)²
  chain(v) {
    const w = new Value(v.w, [], '', 'w');
    const x = new Value(v.x, [], '', 'x');
    const y = new Value(v.y, [], '', 'y');
    const prediction = w.mul(x).named('ŷ');
    const error = prediction.sub(y).named('e');
    return error.pow(2).named('L');
  },
  // L = (x + y) * x
  reuse(v) {
    const x = new Value(v.x, [], '', 'x');
    const y = new Value(v.y, [], '', 'y');
    const s = x.add(y).named('s');
    return s.mul(x).named('L');
  },
  // L = (tanh(x1*w1 + x2*w2 + b) - y)²
  neuron(v) {
    const x1 = new Value(v.x1, [], '', 'x1');
    const w1 = new Value(v.w1, [], '', 'w1');
    const x2 = new Value(v.x2, [], '', 'x2');
    const w2 = new Value(v.w2, [], '', 'w2');
    const b = new Value(v.b, [], '', 'b');
    const y = new Value(v.y, [], '', 'y');
    const p1 = x1.mul(w1).named('p1');
    const p2 = x2.mul(w2).named('p2');
    const s = p1.add(p2).named('s');
    const z = s.add(b).named('z');
    const a = z.tanh().named('a');
    const error = a.sub(y).named('e');
    return error.pow(2).named('L');
  },
};

export interface Update {
  lr: number;
  params: Inputs;
  loss_before: number;
  loss_after: number;
}

/** One step of gradient descent on the trainable inputs of an example. */
export function descend(
  name: ExampleName,
  inputs: Inputs,
  trainable: readonly string[],
  lr: number,
): Update {
  const graph = trace(EXAMPLES[name](inputs));
  const params: Inputs = {};
  for (const label of trainable) {
    const leaf = graph.nodes.find((n) => n.parents.length === 0 && n.label === label)!;
    params[label] = leaf.value - lr * leaf.grad;
  }
  const after = EXAMPLES[name]({ ...inputs, ...params });
  return { lr, params, loss_before: graph.nodes[graph.root].value, loss_after: after.data };
}
