/** The seven plates of the opened model, in the order the landing page draws them. */
export const PLATE_NAMES = {
  token: 'Tokens',
  vector: 'Vectors',
  attention: 'Attention',
  param: 'Weights',
  prob: 'Probabilities',
  grad: 'Loss',
  tool: 'Tools',
} as const;
export type FlatKind = keyof typeof PLATE_NAMES;
