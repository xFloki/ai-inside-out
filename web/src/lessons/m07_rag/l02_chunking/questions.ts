/** Questions this lesson adds to the test at the end of module 7. None is a quiz of the page. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'count-windows',
    question:
      'A text of 210 words is cut into windows of 50 words with an overlap of 10. The last window ends exactly at the last word. How many chunks are there?',
    answer: 5,
    tolerance: 0,
    explain:
      'Each window starts 50 − 10 = 40 words after the previous one: at 0, 40, 80, 120 and 160. The fifth ends at 160 + 50 = 210.',
  },
  {
    type: 'number',
    id: 'mrr-by-hand',
    question:
      'Four questions have their evidence at rank 2, cut, rank 1 and rank 4. What is the mean reciprocal rank (MRR)?',
    answer: 0.4375,
    tolerance: 0.005,
    explain:
      '(1/2 + 0 + 1 + 1/4) / 4 = 1.75 / 4 = 0.4375. The cut question adds 0 but still counts in the division.',
  },
  {
    type: 'choice',
    id: 'past-the-limit',
    question:
      'Your chunks are 400 tokens long and the embedding model reads 256. The answer to a question is in the last 50 tokens of a chunk. What happens?',
    options: [
      'The vector of the chunk says nothing about the answer, and no error warns you',
      'The model raises an error',
      'The model splits the chunk in two by itself',
    ],
    answer: 0,
    explain:
      'The model ignores everything after its limit. The chunk still gets a vector, but one made only from its first 256 tokens.',
  },
]);
