/** The four bets the lesson compares, and four problems to match them with. Hand-written. */
export type BetId = 'recursive' | 'jepa' | 'graph' | 'llm';

export interface Bet {
  id: BetId;
  name: string;
  bet: string;
  predicts: string;
  result: string;
  doubt: string;
}

export const BETS: Bet[] = [
  {
    id: 'recursive',
    name: 'Tiny recursive models',
    bet: 'Reuse a small network many times',
    predicts: 'The whole answer, again and again',
    result: '45% on ARC-AGI-1 puzzles with 7 million parameters',
    doubt: 'One model per kind of puzzle; no language',
  },
  {
    id: 'jepa',
    name: 'JEPA',
    bet: 'Predict the meaning of what is hidden, not its pixels',
    predicts: 'A vector for the hidden part',
    result: 'Plans robot arm moves after 62 hours of robot video',
    doubt: 'Short plans, and it says nothing by itself',
  },
  {
    id: 'graph',
    name: 'Graph neural networks',
    bet: 'Wire the network like the problem',
    predicts: 'A value for each node, from its neighbors',
    result: '10 days of global weather in under a minute',
    doubt: 'Somebody has to supply the graph',
  },
  {
    id: 'llm',
    name: 'Large language models',
    bet: 'One big network, and text for everything',
    predicts: 'The next token',
    result: 'One model for code, letters and questions',
    doubt: 'Every step costs tokens, and errors stay in the text',
  },
];

export interface Problem {
  name: string;
  best: BetId;
  why: string;
}

export const PROBLEMS: Problem[] = [
  {
    name: 'Tomorrow’s wind, all over the globe',
    best: 'graph',
    why: 'Weather moves from each place to its neighbors, and a mesh over the globe is a graph.',
  },
  {
    name: 'A very hard sudoku',
    best: 'recursive',
    why: 'The answer has a fixed shape and can be checked and improved many times. No words needed.',
  },
  {
    name: 'A robot arm that reaches for a cup',
    best: 'jepa',
    why: 'It has to foresee what its move leads to. Where the cup ends up matters; every pixel of the table does not.',
  },
  {
    name: 'A polite email to your landlord',
    best: 'llm',
    why: 'The answer is language, and most of the knowledge it needs comes from text.',
  },
];
