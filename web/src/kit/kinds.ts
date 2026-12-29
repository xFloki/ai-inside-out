/**
 * The data palette: one colour per kind of thing, the same in every piece.
 * Components take a `kind` and resolve it to a CSS variable; they never take
 * a raw colour.
 */
export const DATA_KINDS = [
  'token',
  'vector',
  'attention',
  'param',
  'grad',
  'prob',
  'tool',
] as const;

/** A kind of data with a reserved colour. */
export type DataKind = (typeof DATA_KINDS)[number];

/** Kinds plus the helpers: neutral context marks and the sign of a value. */
export type ColorKind = DataKind | 'neutral' | 'neg' | 'pos';

export const KIND_MEANING: Record<DataKind, string> = {
  token: 'text, tokens, raw input',
  vector: 'embeddings, activations, hidden states',
  attention: 'attention, connections, retrieval links',
  param: 'weights, parameters',
  grad: 'loss, error, gradients',
  prob: 'probabilities, outputs, predictions',
  tool: "tools, external systems, agents' actions",
};

/** CSS colour for a kind: kindVar('vector') -> 'var(--c-vector)'. */
export function kindVar(kind: ColorKind): string {
  return `var(--c-${kind})`;
}

/**
 * A kind's colour at a strength between 0 and 1, mixed towards the current
 * surface. This is the sequential ramp: one hue, more ink for more value.
 */
export function kindMix(kind: ColorKind, strength: number): string {
  const pct = Math.round(Math.min(1, Math.max(0, strength)) * 1000) / 10;
  return `color-mix(in oklab, var(--c-${kind}) ${pct}%, var(--surface))`;
}

/**
 * Diverging colour for a signed value in [-1, 1]: cool for negative, warm for
 * positive, the surface itself at zero.
 */
export function signMix(value: number): string {
  return kindMix(value < 0 ? 'neg' : 'pos', Math.abs(value));
}
