/** Questions this lesson adds to the test at the end of module 4. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'untie-the-table',
    question:
      'A model has 100,000 tokens in its vocabulary, vectors of 1,000 numbers and `tie_word_embeddings: true`. You change that line to false and nothing else. How many parameters does it gain?',
    options: ['None', '100 million', '200 million'],
    answer: 1,
    explain:
      'The output table was the token table used a second time. Now it is a matrix of its own, 100,000 by 1,000.',
  },
  {
    type: 'choice',
    id: 'experts-in-memory',
    question:
      'A file says `num_experts: 128` and `num_experts_per_tok: 8`. What do the 120 experts that a token skips still cost?',
    options: ['Nothing', 'Memory', 'Memory and calculations for that token'],
    answer: 1,
    explain:
      'The next token may need other experts, so all of them have to be at hand. No calculation is done with the ones a token skips.',
  },
  {
    type: 'choice',
    id: 'no-parameters',
    question: 'Which of these lines can you change without changing the number of parameters?',
    options: ['`rope_theta`', '`num_key_value_heads`', '`intermediate_size`'],
    answer: 0,
    explain:
      'Rotary positions turn queries and keys by a fixed angle, with nothing to learn. The other two are sides of a matrix.',
  },
]);
