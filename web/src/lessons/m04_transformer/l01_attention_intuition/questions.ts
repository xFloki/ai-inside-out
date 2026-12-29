/** Questions this lesson adds to the test at the end of module 4. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'dot-product',
    question:
      'A query is [1, 2] and a key is [3, −1]. What is their dot product, before any scaling?',
    answer: 1,
    tolerance: 0.001,
    explain: '1 × 3 + 2 × (−1) = 1. Multiply number by number and add up.',
  },
  {
    type: 'choice',
    id: 'nothing-matches',
    question: 'A query matches none of the keys well. What does attention return?',
    options: [
      'Nothing, or an error',
      'A vector of zeros',
      'A blend of the values anyway, because the weights always sum to 1',
    ],
    answer: 2,
    explain:
      'Softmax turns any list of scores into weights that sum to 1. Attention cannot answer “nothing here”, unless a model learns to park its weight on a token that says little.',
  },
  {
    type: 'choice',
    id: 'who-gives-what',
    question:
      'A search engine compares your words with page titles and then hands you the pages. In attention, what plays the part of the pages?',
    options: ['The queries', 'The keys', 'The values'],
    answer: 2,
    explain:
      'Your words are the query, the titles are the keys, and what you take home is the value.',
  },
]);
