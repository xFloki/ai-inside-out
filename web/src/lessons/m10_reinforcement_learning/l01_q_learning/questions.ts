/** Questions this lesson adds to the test at the end of module 10. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'discounted-coin',
    question:
      'A coin worth 8 is three moves away: two moves that pay nothing, then the one that picks it up. With a discount `gamma` of 0.5, what is the value of the first cell?',
    answer: 2,
    tolerance: 0.001,
    explain:
      'The reward of the third move is discounted twice: 8 × 0.5 × 0.5 = 2. The move that picks up the coin counts in full.',
  },
  {
    type: 'choice',
    id: 'restaurant',
    question:
      'You always eat at the first restaurant you liked in a new city. In the terms of this lesson, what is missing?',
    options: ['A discount', 'Exploration', 'A reward', 'A larger learning rate'],
    answer: 1,
    explain:
      'You have a reward (the meal) and you act on it. You never try the others, so you cannot find out that one is better.',
  },
  {
    type: 'choice',
    id: 'why-a-network',
    question: 'Why does a deep Q-network replace the table with a neural network?',
    options: [
      'Because the update rule only works with gradients',
      'Because a screen of pixels has far too many states for one row each',
      'Because a network does not need to explore',
    ],
    answer: 1,
    explain:
      'A table learns each state separately and needs a row for each one. A network shares its weights between states, so it can also answer for a screen it has never seen.',
  },
]);
