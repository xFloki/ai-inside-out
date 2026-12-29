/**
 * Questions this lesson adds to the test at the end of module 3. Numbers are worked out in
 * `explain`. The score of the medicine pair was measured with all-MiniLM-L6-v2 (0.936).
 */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'masked-average',
    question:
      'A sentence has two real tokens with the vectors `[1, 6]` and `[5, 2]`, and one padding token with `[9, 9]`. What is the first number of the mean-pooled vector, before it is scaled to length 1?',
    answer: 3,
    tolerance: 0.001,
    explain:
      'The mask leaves the padding out of the sum and of the count: (1 + 5) / 2 = 3. With the padding it would be 5.',
  },
  {
    type: 'choice',
    id: 'work-per-query',
    question:
      'The vectors of a million documents are already stored. A user sends one query. How many texts does the embedding model have to read now?',
    options: [
      'One: the query',
      'A million: every document',
      'A million and one',
      'Only the ten best documents',
    ],
    answer: 0,
    explain:
      'The documents were embedded once, in advance. For a query the model runs on the query alone, and the rest is comparing vectors.',
  },
  {
    type: 'choice',
    id: 'safe-or-not',
    question:
      'You embed "This medicine is safe for children." and "This medicine is not safe for children." with all-MiniLM-L6-v2. What should you expect?',
    options: [
      'A cosine close to −1, because they say the opposite',
      'A cosine close to 0, because they are unrelated',
      'A high cosine, because they are about the same thing',
    ],
    answer: 2,
    explain:
      'The model gives them 0.94. A high score says that two texts share a subject. It does not say that they agree.',
  },
]);
