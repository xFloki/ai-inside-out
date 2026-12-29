/**
 * The self-attention walkthrough as data: for each step, which matrices are on screen, which one
 * is being computed, and how to explain any one of its cells.
 * Numbers come from lessons/m04_transformer/l02_self_attention/export.py (steps.json).
 */
export const LESSON = 'm04_transformer/l02_self_attention';

/** A number, or null for a masked score (minus infinity). */
export type Cell = number | null;

export interface HeadWeights {
  w_q: number[][];
  w_k: number[][];
  w_v: number[][];
}

export interface HeadSteps {
  q: number[][];
  k: number[][];
  v: number[][];
  scores: Cell[][];
  weights: number[][];
  output: number[][];
}

export interface Run {
  heads: HeadSteps[];
  concat: number[][];
  output: number[][];
}

export interface StepsFile {
  tokens: string[];
  d_model: number;
  n_head: number;
  d_head: number;
  x: number[][];
  heads: HeadWeights[];
  w_o: number[][];
  mask: boolean[][];
  causal: Run;
  full: Run;
}

export interface GptLayerFile {
  model: string;
  layer: number;
  tokens: string[];
  /** [head][from][to] */
  weights: number[][][];
}

export type Coloring = 'sign' | 'attention';

export interface MatrixSpec {
  id: string;
  /** Name shown above the matrix, e.g. "Q" or "W_Q". */
  name: string;
  values: Cell[][];
  coloring: Coloring;
  /** Token labels for the rows or columns, when they are tokens. */
  rowLabels?: string[];
  colLabels?: string[];
  /** True for the matrix this step computes. */
  result?: boolean;
  /** What a result cell shows before it is computed (blank when missing). */
  before?: Cell[][];
}

export type Part = { op: string } | MatrixSpec;

export interface Highlight {
  /** Matrix id -> rows and columns to light up. */
  [matrixId: string]: { rows?: number[]; cols?: number[] };
}

export interface StepSpec {
  label: string;
  parts: Part[];
  /** Explains cell (i, j) of the result matrix `id` in one line. */
  explain(id: string, i: number, j: number): string;
  /** What to light up in the operands for cell (i, j) of the result matrix `id`. */
  highlight(id: string, i: number, j: number): Highlight;
}

export const STEP_LABELS = [
  'Tokens',
  'Project',
  'Score',
  'Mask',
  'Softmax',
  'Blend',
  'Combine heads',
];

/**
 * Short number for formulas: whole numbers and halves stay short, the rest get two decimals.
 * A number that only rounds to zero is printed as "0.00", so that "0" always means exactly zero
 * (a masked weight) and never "too small to show".
 */
export function short(x: Cell, digits = 2): string {
  if (x === null) return '−∞';
  const scale = 10 ** digits;
  const rounded = Math.round(x * scale) / scale;
  if (rounded === 0) return x === 0 ? '0' : (0).toFixed(digits);
  const text = Number.isInteger(rounded * 2)
    ? String(Math.abs(rounded))
    : Math.abs(rounded).toFixed(digits);
  return rounded < 0 ? `−${text}` : text;
}

/** "=" when the printed number is the exact result, "≈" when it was rounded for display. */
export function equals(x: number): string {
  return Math.abs(Math.round(x * 100) / 100 - x) < 1e-9 ? '=' : '≈';
}

/** A factor inside a product: negative numbers get parentheses. */
const factor = (x: number, digits = 2) => (x < 0 ? `(${short(x, digits)})` : short(x, digits));

/**
 * "a1×b1 + a2×b2 + …" for a row of A and a column of B. Rows that are themselves results are
 * printed with three decimals, so that a reader who adds up the terms gets the number shown.
 */
export function dotTerms(a: readonly number[], b: readonly number[], digits = 2): string {
  return a.map((value, n) => `${factor(value, digits)}×${factor(b[n])}`).join(' + ');
}

const column = (m: readonly (readonly number[])[], j: number) => m.map((row) => row[j]);
const transpose = (m: number[][]) => m[0].map((_, j) => column(m, j));

/** Builds the seven steps for one head, with or without the causal mask. */
export function buildSteps(file: StepsFile, head: number, causal: boolean): StepSpec[] {
  const { tokens, x, w_o: wO } = file;
  const run = causal ? file.causal : file.full;
  const w = file.heads[head];
  const h = run.heads[head];
  const unmasked = file.full.heads[head].scores as number[][];
  const root = `√${file.d_head}`;
  const T = (i: number) => `“${tokens[i]}”`;
  const none = () => ({});

  const projections = [
    { id: 'q', name: 'Q', weightsId: 'w_q', weightsName: 'W_Q', values: h.q, weights: w.w_q },
    { id: 'k', name: 'K', weightsId: 'w_k', weightsName: 'W_K', values: h.k, weights: w.w_k },
    { id: 'v', name: 'V', weightsId: 'w_v', weightsName: 'W_V', values: h.v, weights: w.w_v },
  ];

  return [
    {
      label: STEP_LABELS[0],
      parts: [{ id: 'x', name: 'X', values: x, coloring: 'sign', rowLabels: tokens, result: true }],
      explain: (_id, i, j) => `Number ${j + 1} of the 4 that stand for ${T(i)}: ${short(x[i][j])}.`,
      highlight: (_id, i) => ({ x: { rows: [i] } }),
    },
    {
      label: STEP_LABELS[1],
      parts: [
        { id: 'x', name: 'X', values: x, coloring: 'sign', rowLabels: tokens },
        { op: '×' },
        ...projections.map((p): MatrixSpec => ({
          id: p.weightsId,
          name: p.weightsName,
          values: p.weights,
          coloring: 'sign',
        })),
        { op: '=' },
        ...projections.map((p): MatrixSpec => ({
          id: p.id,
          name: p.name,
          values: p.values,
          coloring: 'sign',
          rowLabels: tokens,
          result: true,
        })),
      ],
      explain(id, i, j) {
        const p = projections.find((item) => item.id === id)!;
        return `${p.name}[${T(i)}, ${j + 1}] = row ${T(i)} of X · column ${j + 1} of ${p.weightsName} = ${dotTerms(x[i], column(p.weights, j))} ${equals(p.values[i][j])} ${short(p.values[i][j])}`;
      },
      highlight(id, i, j) {
        const p = projections.find((item) => item.id === id)!;
        return { x: { rows: [i] }, [p.weightsId]: { cols: [j] } };
      },
    },
    {
      label: STEP_LABELS[2],
      parts: [
        { id: 'q', name: 'Q', values: h.q, coloring: 'sign', rowLabels: tokens },
        { op: '×' },
        { id: 'kt', name: 'Kᵀ', values: transpose(h.k), coloring: 'sign', colLabels: tokens },
        { op: `÷ ${root} =` },
        {
          id: 'scores',
          name: 'scores',
          values: unmasked,
          coloring: 'sign',
          rowLabels: tokens,
          colLabels: tokens,
          result: true,
        },
      ],
      explain: (_id, i, j) =>
        `How well the key of ${T(j)} answers the query of ${T(i)}: (${dotTerms(h.q[i], h.k[j])}) ÷ ${root} ${equals(unmasked[i][j])} ${short(unmasked[i][j])}`,
      highlight: (_id, i, j) => ({ q: { rows: [i] }, kt: { cols: [j] } }),
    },
    {
      label: STEP_LABELS[3],
      parts: [
        {
          id: 'scores',
          name: causal ? 'scores, masked' : 'scores, no mask',
          values: h.scores,
          before: unmasked,
          coloring: 'sign',
          rowLabels: tokens,
          colLabels: tokens,
          result: true,
        },
      ],
      explain(_id, i, j) {
        if (!causal) return `No mask: ${T(i)} may look at every token, including later ones.`;
        return j > i
          ? `${T(j)} comes after ${T(i)}, so ${T(i)} must not see it: the score becomes −∞.`
          : `${T(j)} is ${i === j ? 'the token itself' : `before ${T(i)}`}: the score stays ${short(h.scores[i][j])}.`;
      },
      highlight: none,
    },
    {
      label: STEP_LABELS[4],
      parts: [
        {
          id: 'scores',
          name: 'scores',
          values: h.scores,
          coloring: 'sign',
          rowLabels: tokens,
          colLabels: tokens,
        },
        { op: 'softmax of each row =' },
        {
          id: 'weights',
          name: 'weights',
          values: h.weights,
          coloring: 'attention',
          rowLabels: tokens,
          colLabels: tokens,
          result: true,
        },
      ],
      explain(_id, i, j) {
        const row = h.scores[i];
        if (row[j] === null) return `e^−∞ = 0: ${T(i)} puts no weight on ${T(j)}.`;
        const allowed = row.filter((s): s is number => s !== null);
        const sum = allowed.map((s) => `e^${short(s)}`).join(' + ');
        return `e^${short(row[j])} ÷ (${sum}) ≈ ${short(h.weights[i][j])}. The row of ${T(i)} sums to 1.`;
      },
      highlight: (_id, i) => ({ scores: { rows: [i] } }),
    },
    {
      label: STEP_LABELS[5],
      parts: [
        {
          id: 'weights',
          name: 'weights',
          values: h.weights,
          coloring: 'attention',
          rowLabels: tokens,
          colLabels: tokens,
        },
        { op: '×' },
        { id: 'v', name: 'V', values: h.v, coloring: 'sign', rowLabels: tokens },
        { op: '=' },
        {
          id: 'out',
          name: `head ${head} output`,
          values: h.output,
          coloring: 'sign',
          rowLabels: tokens,
          result: true,
        },
      ],
      explain: (_id, i, j) =>
        `${T(i)} blends the values with its weights: ${dotTerms(h.weights[i], column(h.v, j), 3)} ≈ ${short(h.output[i][j])}`,
      highlight: (_id, i, j) => ({ weights: { rows: [i] }, v: { cols: [j] } }),
    },
    {
      label: STEP_LABELS[6],
      parts: [
        {
          id: 'concat',
          name: 'head 0 | head 1',
          values: run.concat,
          coloring: 'sign',
          rowLabels: tokens,
        },
        { op: '×' },
        { id: 'w_o', name: 'W_O', values: wO, coloring: 'sign' },
        { op: '=' },
        {
          id: 'output',
          name: 'output',
          values: run.output,
          coloring: 'sign',
          rowLabels: tokens,
          result: true,
        },
      ],
      explain: (_id, i, j) =>
        `Both heads side by side, mixed by W_O: ${dotTerms(run.concat[i], column(wO, j), 3)} ≈ ${short(run.output[i][j])}`,
      highlight: (_id, i, j) => ({ concat: { rows: [i] }, w_o: { cols: [j] } }),
    },
  ];
}

/** The cells of a step's result matrices in the order they are filled in: row by row. */
export function fillOrder(step: StepSpec): { id: string; i: number; j: number }[] {
  const order: { id: string; i: number; j: number }[] = [];
  for (const part of step.parts) {
    if ('op' in part || !part.result) continue;
    part.values.forEach((row, i) => row.forEach((_, j) => order.push({ id: part.id, i, j })));
  }
  return order;
}
