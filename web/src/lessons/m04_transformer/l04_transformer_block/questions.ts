/** Questions this lesson adds to the test at the end of module 4. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'who-moves-information',
    question: 'In a transformer block, which part can bring information from one token to another?',
    options: ['The MLP', 'LayerNorm', 'Attention'],
    answer: 2,
    explain:
      'The MLP and LayerNorm treat each token on its own. Only attention reads other tokens.',
  },
  {
    type: 'number',
    id: 'mlp-width',
    question:
      'A model has token vectors of 512 numbers, and its MLP widens them to 4 times their size. How many numbers does the widest layer of the MLP have?',
    answer: 2048,
    tolerance: 0.001,
    explain:
      '4 × 512 = 2,048. After that, a second matrix brings the result back to 512, so it can be added to the stream.',
  },
  {
    type: 'choice',
    id: 'why-add',
    question:
      'Each sublayer adds its output to the stream instead of replacing it. What does that make easier?',
    options: [
      'Training deep stacks, because gradients have a direct path back to the first blocks',
      'Reading tokens in any order',
      'Storing fewer parameters',
    ],
    answer: 0,
    explain:
      'The additions form a straight line from the last block to the first, so the gradient does not have to pass through every sublayer to get there.',
  },
]);
