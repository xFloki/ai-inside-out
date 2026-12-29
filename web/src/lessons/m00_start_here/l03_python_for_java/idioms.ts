/** The shape of idioms.json (written by the lesson's export.py) and the text of one result entry. */

export interface ArrayData {
  shape: number[];
  values: number[];
}

export interface InputArray extends ArrayData {
  name: string;
  /** How the expression uses it: `c`, or `c[:, None]` when it becomes a column. */
  label: string;
}

export interface Idiom {
  name: string;
  code: string;
  how: 'pick' | 'sum' | 'add' | 'times' | 'matmul';
  inputs: InputArray[];
  java: string;
  /** Set when NumPy refuses the expression. */
  error?: string;
  output?: ArrayData;
  /** For each result entry and each input, the positions it was made from. */
  sources?: number[][][];
}

/** Rows and columns to draw. A flat array is drawn as one row. */
export function gridOf(shape: number[]): [number, number] {
  return shape.length === 1 ? [1, shape[0]] : [shape[0], shape[1]];
}

/** A shape as Python prints it: `(3,)`, `(3, 4)`. */
export function shapeText(shape: number[]): string {
  return shape.length === 1 ? `(${shape[0]},)` : `(${shape.join(', ')})`;
}

/** `[2]` in a flat array, `[1, 2]` in a table. */
export function indexText(shape: number[], position: number): string {
  if (shape.length === 1) return `[${position}]`;
  return `[${Math.floor(position / shape[1])}, ${position % shape[1]}]`;
}

/** How one result entry was made, with its numbers: `1 + 20 = 21`. */
export function workText(idiom: Idiom, entry: number): string {
  if (!idiom.output || !idiom.sources) return '';
  const [first, second] = idiom.sources[entry].map((positions, which) =>
    positions.map((p) => idiom.inputs[which].values[p]),
  );
  const result = idiom.output.values[entry];
  if (idiom.how === 'pick')
    return `${idiom.inputs[0].name}${indexText(idiom.inputs[0].shape, idiom.sources[entry][0][0])} = ${result}`;
  if (idiom.how === 'sum')
    return first.length === 1 ? `${result}` : `${first.join(' + ')} = ${result}`;
  if (idiom.how === 'add') return `${first[0]} + ${second[0]} = ${result}`;
  if (idiom.how === 'times') return `${first[0]} × ${second[0]} = ${result}`;
  return `${first.map((v, i) => `${v} × ${second[i]}`).join(' + ')} = ${result}`;
}
