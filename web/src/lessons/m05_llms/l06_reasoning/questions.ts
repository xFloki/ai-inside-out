/** Questions this lesson adds to the test at the end of module 5. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'swaps-per-token',
    question:
      'A problem has 20 steps that depend on each other. A model writes 4 thinking tokens and then the answer. How many steps must each written token cover, if they share the work equally?',
    answer: 4,
    explain: 'Four thoughts and the answer are 5 written tokens, and 20 / 5 = 4.',
  },
  {
    type: 'choice',
    id: 'vote-same-error',
    question:
      'You sample 15 chains for a problem, and 11 of them make the same mistake. What does voting give you?',
    options: [
      'The wrong answer: the vote confirms the shared mistake',
      'The right answer: 15 chains are enough to average out errors',
      'A tie that has to be broken by a longer chain',
    ],
    answer: 0,
    explain:
      'A vote picks the most common answer. It helps when wrong chains disagree with each other, not when they agree.',
  },
]);
