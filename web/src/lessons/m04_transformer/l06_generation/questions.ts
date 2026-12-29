/** Questions this lesson adds to the test at the end of module 4. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'count-the-nucleus',
    question:
      'Four tokens have probabilities 0.5, 0.3, 0.15 and 0.05. How many of them does top-p with `p = 0.9` keep?',
    answer: 3,
    unit: 'tokens',
    explain:
      'The first two add up to 0.8, which is below 0.9, so the third stays as well and the sum reaches 0.95. The fourth is cut.',
  },
  {
    type: 'number',
    id: 'halve-the-temperature',
    question:
      'Two tokens have probabilities 0.8 and 0.2 at temperature 1. What is the probability of the first one at temperature 0.5?',
    answer: 0.94,
    tolerance: 0.011,
    explain:
      'Dividing the logits by 0.5 doubles them, which squares the probabilities before they are rescaled: 0.64 / (0.64 + 0.04) = 0.94.',
  },
  {
    type: 'choice',
    id: 'two-step-search',
    question:
      'The first token is `A` (0.6) or `B` (0.4). After `A` the best next token has 0.3, after `B` it has 0.9. What does beam search with 2 beams return, compared with greedy decoding?',
    options: [
      'Both start with `A`, the more likely first token',
      'Greedy starts with `A` and beam search with `B`',
      'Both start with `B`, the more probable text',
    ],
    answer: 1,
    explain:
      'Greedy takes `A` and ends at 0.6 × 0.3 = 0.18. Beam search keeps both beginnings and finds 0.4 × 0.9 = 0.36 behind `B`.',
  },
]);
