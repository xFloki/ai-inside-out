/** Questions this lesson adds to the test at the end of module 4. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'why-positions',
    question:
      'An attention head with no mask and no position information reads “dog bites man” and then “man bites dog”. What does “bites” take home in the two cases?',
    options: [
      'The same vector both times',
      'Two different vectors, because the order changed',
      'Nothing in the second case',
    ],
    answer: 0,
    explain:
      'The scores and values are the same, only listed in another order, and a sum does not care about order.',
  },
  {
    type: 'choice',
    id: 'rope-distance',
    question:
      'With RoPE, a query at position 12 and a key at position 9 get some score. Which pair of positions gives the same score, for the same query and key?',
    options: ['12 and 6', '40 and 37', '9 and 12'],
    answer: 1,
    explain:
      'Only the distance counts, sign included: 12 − 9 = 40 − 37 = 3. In 9 and 12 the distance is −3.',
  },
  {
    type: 'choice',
    id: 'table-ends',
    question:
      'A model with a learned table of 1,024 positions gets a text of 3,000 tokens. What is the problem?',
    options: [
      'The table has no row for positions after the last one',
      'The table takes too long to read',
      'Learned positions only work for short words',
    ],
    answer: 0,
    explain:
      'A learned table has one trained row per position. Past its end there is nothing to add to the token.',
  },
]);
