import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'which-failure',
    question:
      'Four calls failed last night. For which one does a program gain nothing by sending the same request again a minute later?',
    options: [
      'The service was overloaded (529)',
      'The prompt was longer than the model accepts (400)',
      'You sent too many requests in one minute (429, retry-after 20)',
      'No reply came before the time limit',
    ],
    answer: 1,
    explain:
      'The same prompt is still too long a minute later, so the program has to change it. The other three depend on the moment.',
  },
  {
    type: 'number',
    id: 'worst-case',
    question:
      'A model costs $2 per million tokens read and $10 per million written. You are about to send 5,000 tokens with max_tokens set to 1,000. How many cents can this call cost at most?',
    answer: 2,
    tolerance: 0.05,
    explain:
      '5,000 tokens at $2 per million are 1 cent. At most 1,000 tokens at $10 per million are another cent.',
  },
]);
