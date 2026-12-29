/** Questions this lesson adds to the test at the end of module 14. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'messages-in-turn-four',
    question:
      'A chat program sends the whole history. How many messages does the request for the fourth question carry?',
    answer: 7,
    tolerance: 0,
    unit: 'messages',
    explain: 'Three questions with their three replies, and the fourth question: 2 × 4 − 1 = 7.',
  },
  {
    type: 'choice',
    id: 'which-error-to-retry',
    question:
      'Which of these failures should your Java client send again, unchanged, after a pause?',
    options: [
      'A 400 with `invalid_request_error`',
      'A 429 with `rate_limit_error`',
      'Both, because models give a different answer every time',
    ],
    answer: 1,
    explain:
      'A 429 means "too many requests right now", so the same request can pass a little later. A 400 says that the request itself is wrong, and it will be wrong again.',
  },
]);
