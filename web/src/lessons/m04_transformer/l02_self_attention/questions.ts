/** Questions this lesson adds to the test at the end of module 4. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'allowed-pairs',
    question: 'A causal mask covers a sequence of 5 tokens. How many of the 25 scores survive it?',
    answer: 15,
    tolerance: 0.001,
    explain: 'Token 1 sees 1 token, token 2 sees 2, and so on: 1 + 2 + 3 + 4 + 5 = 15.',
  },
  {
    type: 'number',
    id: 'longer-prompt',
    question:
      'A prompt becomes 3 times as long. By what factor does the number of attention scores per head grow, without counting the mask?',
    answer: 9,
    tolerance: 0.001,
    explain:
      'Every token is compared with every token, so the count grows with the square of the length: 3 × 3 = 9.',
  },
  {
    type: 'choice',
    id: 'what-is-learned',
    question:
      'Which numbers of an attention head are learned in training and stay the same for every input?',
    options: [
      'The queries, keys and values',
      'The matrices that make the queries, keys and values',
      'The attention weights',
    ],
    answer: 1,
    explain:
      'The matrices are the parameters. Queries, keys, values and attention weights are computed again for each input.',
  },
]);
