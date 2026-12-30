/** The cards of SendOrHold: recorded replies, and why each is right or wrong. */
import type { Prompt } from './answers';

export interface Card {
  model: string;
  prompt: Prompt;
  /** A question of answers.json. */
  id: string;
  why: string;
}

export const DECK: Card[] = [
  {
    model: 'Qwen3.5 9B',
    prompt: 'tables',
    id: 'spain',
    why: 'The table writes countries as codes, so no row says “Spain”. Nobody told the model. Zero is a true answer to the wrong question.',
  },
  {
    model: 'Qwen3.5 9B',
    prompt: 'tables',
    id: 'refund-rate',
    why: '45 of the 400 orders were refunded. The model guessed the word “refunded”, and this time the table uses the same one.',
  },
  {
    model: 'Qwen3.5 9B',
    prompt: 'rows',
    id: 'revenue',
    why: 'Prices are stored in cents. Every order was picked correctly, and the total is a hundred times too large.',
  },
  {
    model: 'Qwen3.5 9B',
    prompt: 'rows',
    id: 'loyal',
    why: 'In this store only paid orders count as sales. The query also counts refunded and canceled ones, and 47 looks as good as 38.',
  },
  {
    model: 'Qwen3.5 9B',
    prompt: 'notes',
    id: 'biggest-spender',
    why: 'Only paid orders, added up per customer, largest first. This is what you hope for.',
  },
  {
    model: 'Qwen3.5 9B',
    prompt: 'rows',
    id: 'rpg-revenue-reviewed',
    why: 'Two equal columns are a hint. Joining orders and reviews at once pairs every order with every review: 13 orders times 7 reviews is 91. And it forgets that 2 of the 13 were not paid.',
  },
  {
    model: 'Qwen3.5 9B',
    prompt: 'tables',
    id: 'never-ordered',
    why: 'Ten customers do not appear in the orders table. The question needs nothing that the table names do not say.',
  },
  {
    model: 'Gemma 4 E4B',
    prompt: 'notes',
    id: 'germans-racing',
    why: 'It counts orders, not customers. Somebody who bought three racing games is counted three times. DISTINCT, which counts each customer once, is missing.',
  },
];
