/** Questions this lesson adds to the test at the end of module 6. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'after-the-mask',
    question:
      'A model gives `yes` 20%, `no` 5% and other tokens the remaining 75%. The grammar allows only `yes` and `no`. What percentage does `yes` get after the mask?',
    answer: 80,
    unit: '%',
    explain:
      'The allowed tokens hold 20 + 5 = 25 points. Scaled up to 100%, `yes` gets 20 / 25 = 80%.',
  },
  {
    type: 'order',
    id: 'one-token',
    question: 'Put the moves of constrained decoding in order, for one token.',
    items: [
      'The model gives every token a score',
      'The grammar marks the tokens that would break the format',
      'The marked tokens get a score of minus infinity',
      'The best token left is written',
      'The grammar moves to its next state',
    ],
    explain:
      'The scores come from the model alone. The mask sits between the scores and the choice, and the grammar can only move on once it knows which token was written.',
  },
  {
    type: 'choice',
    id: 'what-is-promised',
    question:
      'A service extracts the total of an invoice with a schema that asks for a number. Which error can still happen?',
    options: [
      'The answer contains the wrong number',
      'The answer has a sentence before the JSON',
      'The total comes back as text instead of a number',
    ],
    answer: 0,
    explain:
      'The grammar rules out the last two, because those tokens can never be written. It knows nothing about the invoice, so a wrong but well-formed number passes.',
  },
]);
