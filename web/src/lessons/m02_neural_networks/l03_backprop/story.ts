/**
 * The step-by-step story the backpropagation piece tells about a traced graph:
 * which steps there are, and the arithmetic and the sentence shown at each one.
 * Pure functions of the graph, so the text can be tested against the numbers.
 */
import { fmt } from '@core/format';
import type { BackwardStep, Graph, Push, Update } from './engine';

export type StepKind = 'inputs' | 'forward' | 'loss' | 'backward' | 'update';

export interface StoryStep {
  kind: StepKind;
  /** Short label for the transport bar, e.g. "Forward 2/7". */
  label: string;
  /** The node this step is about (forward: computed; backward: sends its gradient). */
  node?: number;
  /** Index into graph.backward_steps, for backward steps. */
  backward?: number;
}

/** Inputs, one step per operation, the loss, one step per backward push group, the update. */
export function buildSteps(graph: Graph): StoryStep[] {
  const forward = graph.forward_steps.length;
  const backward = graph.backward_steps.length;
  return [
    { kind: 'inputs', label: 'Inputs' },
    ...graph.forward_steps.map((node, i): StoryStep => ({
      kind: 'forward',
      label: `Forward ${i + 1}/${forward}`,
      node,
    })),
    { kind: 'loss', label: 'Start backward', node: graph.root },
    ...graph.backward_steps.map((step, i): StoryStep => ({
      kind: 'backward',
      label: `Backward ${i + 1}/${backward}`,
      node: step.node,
      backward: i,
    })),
    { kind: 'update', label: 'Update' },
  ];
}

const GLYPHS: Record<string, string> = { '+': '+', '*': '×', '-': '−', tanh: 'tanh', '**2': 'x²' };

/** The sign printed on a node for its operation. */
export function opGlyph(op: string): string {
  return GLYPHS[op] ?? op;
}

/** A number as it appears after an operator: negatives in parentheses. */
function operand(value: number, digits = 2): string {
  return value < 0 ? `(${fmt(value, digits)})` : fmt(value, digits);
}

/** How a node is called in text: its label, or the expression that computes it. */
export function nodeName(graph: Graph, id: number): string {
  const node = graph.nodes[id];
  return node.label || expression(graph, id);
}

/** A node's name as a factor or argument: unnamed sums and differences get parentheses. */
function factorName(graph: Graph, id: number): string {
  const node = graph.nodes[id];
  if (node.label) return node.label;
  const text = expression(graph, id);
  return node.op === '+' || node.op === '-' ? `(${text})` : text;
}

/** The operation of a node written with the names of its inputs: "x1·w1", "a − y", "e²". */
export function expression(graph: Graph, id: number): string {
  const node = graph.nodes[id];
  const [p0, p1] = node.parents;
  switch (node.op) {
    case '*':
      return `${factorName(graph, p0)}·${factorName(graph, p1)}`;
    case '+':
      return `${nodeName(graph, p0)} + ${nodeName(graph, p1)}`;
    case '-':
      return `${nodeName(graph, p0)} − ${factorName(graph, p1)}`;
    case 'tanh':
      return `tanh(${nodeName(graph, p0)})`;
    case '**2':
      return `${factorName(graph, p0)}²`;
    default:
      return node.label || node.op;
  }
}

/** The forward arithmetic of one operation, with numbers: "z = x1·w1 + x2·w2 + b = −2.00 + 1.00 = −1.00". */
export function forwardEquation(graph: Graph, id: number): string {
  const node = graph.nodes[id];
  const [a, b] = node.parents.map((p) => graph.nodes[p].value);
  let numbers: string;
  switch (node.op) {
    case '*':
      numbers = `${fmt(a)} × ${operand(b)}`;
      break;
    case '+':
      numbers = `${fmt(a)} + ${operand(b)}`;
      break;
    case '-':
      numbers = `${fmt(a)} − ${operand(b)}`;
      break;
    case 'tanh':
      numbers = `tanh(${fmt(a)})`;
      break;
    case '**2':
      numbers = `${operand(a)}²`;
      break;
    default:
      numbers = node.op;
  }
  const symbols = expression(graph, id);
  const head = node.label ? `${node.label} = ${symbols}` : symbols;
  return `${head} = ${numbers} = ${fmt(node.value)}`;
}

/** What the forward step does and which local slopes the node keeps for the way back. */
export function forwardSentence(graph: Graph, id: number): string {
  const node = graph.nodes[id];
  const names = node.parents.map((p) => nodeName(graph, p));
  const [l0, l1] = node.local_grads;
  switch (node.op) {
    case '*':
      return `Multiply. The node keeps a local slope for each input, to use on the way back: ${fmt(l0)} for ${names[0]} and ${fmt(l1)} for ${names[1]}. Each is the value of the other input.`;
    case '+':
      return `Add. Both local slopes are 1: nudge either input and the sum moves by the same amount.`;
    case '-':
      return `Subtract. The local slopes are 1 for ${names[0]} and −1 for ${names[1]}: raising ${names[1]} lowers the result.`;
    case 'tanh':
      return `Squash with tanh. Its local slope is 1 − ${node.label || 'tanh'}² = ${fmt(l0)}, small when the output is close to −1 or 1.`;
    case '**2':
      return `Square. Its local slope is 2·${names[0]} = ${fmt(l0)}.`;
    default:
      return '';
  }
}

/** "∂L/∂w1": the gradient of the root with respect to a node, as text. */
export function gradName(graph: Graph, id: number): string {
  const root = graph.nodes[graph.root].label || 'out';
  const node = graph.nodes[id];
  const name = node.label || `(${expression(graph, id)})`;
  return `∂${root}/∂${name}`;
}

/** How many earlier pushes already reached the same node (more than zero: gradients add up). */
export function earlierPushes(graph: Graph, stepIndex: number, push: Push): number {
  let count = 0;
  for (let i = 0; i < stepIndex; i++) {
    count += graph.backward_steps[i].pushes.filter((p) => p.to === push.to).length;
  }
  return count;
}

/** One use of the chain rule with numbers: "∂L/∂w1 += 2.00 × (−1.48) = −2.96". */
export function pushEquation(graph: Graph, stepIndex: number, push: Push): string {
  const base = `${gradName(graph, push.to)} += ${fmt(push.local)} × ${operand(push.upstream)} = ${fmt(push.contribution)}`;
  if (earlierPushes(graph, stepIndex, push) === 0) return base;
  const before = push.total - push.contribution;
  return `${base}, total ${fmt(before)} + ${operand(push.contribution)} = ${fmt(push.total)}`;
}

/**
 * The same use of the chain rule in symbols: "∂L/∂w1 += ∂p1/∂w1 × ∂L/∂p1".
 *
 * The local slope is written with the sending node's name. When the sender is
 * the root, its name is also the numerator of every gradient, so the local
 * slope is written with the root's expression instead: "∂L/∂e += ∂(e²)/∂e × ∂L/∂L".
 * Otherwise one symbol, ∂L/∂e, would stand for two different numbers.
 */
export function pushRule(graph: Graph, step: BackwardStep, push: Push): string {
  const node = graph.nodes[step.node];
  const from =
    node.label && step.node !== graph.root ? node.label : `(${expression(graph, step.node)})`;
  const to = graph.nodes[push.to].label || `(${expression(graph, push.to)})`;
  return `${gradName(graph, push.to)} += ∂${from}/∂${to} × ${gradName(graph, step.node)}`;
}

/** The sentence under a backward step. */
export function backwardSentence(graph: Graph, stepIndex: number): string {
  const step = graph.backward_steps[stepIndex];
  const name = nodeName(graph, step.node);
  const upstream = step.pushes[0].upstream;
  const adds = step.pushes.filter((p) => earlierPushes(graph, stepIndex, p) > 0);
  const many = step.pushes.length > 1;
  let text = `${name} holds a gradient of ${fmt(upstream)}. It sends it back to ${many ? 'each input' : 'its input'}, multiplied by the local slope on ${many ? 'that' : 'the'} arrow.`;
  if (adds.length > 0) {
    const target = nodeName(graph, adds[0].to);
    text += ` ${target} already has a gradient from another path, so the new part is added to it.`;
  }
  return text;
}

/** One parameter's move against its gradient: "w1 = 0.50 − 0.1 × (−2.96) = 0.80". */
export function updateEquation(graph: Graph, update: Update, label: string): string {
  const leaf = graph.nodes.find((n) => n.parents.length === 0 && n.label === label)!;
  return `${label} = ${fmt(leaf.value)} − ${trimLr(update.lr)} × ${operand(leaf.grad)} = ${fmt(update.params[label])}`;
}

/** The sentence under the update step. */
export function updateSentence(graph: Graph, update: Update): string {
  const root = graph.nodes[graph.root].label || 'the output';
  const before = fmtLoss(update.loss_before);
  const after = fmtLoss(update.loss_after);
  const moved = `Gradient descent moves each parameter a small step against its gradient (learning rate ${trimLr(update.lr)}).`;
  if (update.loss_after < update.loss_before) {
    return `${moved} A new forward pass with these values gives ${root} = ${after} instead of ${before}.`;
  }
  if (update.loss_after > update.loss_before) {
    return `${moved} This step is too large: a new forward pass gives ${root} = ${after}, higher than ${before}. Lower the learning rate.`;
  }
  if (graph.nodes.some((n) => n.label in update.params && n.grad !== 0)) {
    return `${moved} This step jumped over the minimum and landed at the same loss, ${root} = ${after}. Lower the learning rate.`;
  }
  return `${moved} Every gradient is 0 here, so nothing moves and ${root} stays at ${before}.`;
}

/** A loss with four decimals where they carry information (3.1032) and two for round numbers (15.00). */
export function fmtLoss(value: number): string {
  return Math.abs(value * 100 - Math.round(value * 100)) < 1e-9 ? fmt(value) : fmt(value, 4);
}

/** A learning rate without trailing zeros: 0.1, 0.01, 0.25. */
export function trimLr(lr: number): string {
  return String(Number(lr.toFixed(3)));
}
