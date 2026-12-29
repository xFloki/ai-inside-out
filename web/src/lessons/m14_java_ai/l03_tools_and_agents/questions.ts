/** Questions this lesson adds to the test at the end of module 14. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'who-runs-the-tool',
    question:
      'A reply from the model contains a `tool_use` block for your method `cancelOrder`. What has happened to the order at that moment?',
    options: [
      'Nothing yet: the block is only a request, and your code decides whether to run it',
      'It is canceled: the provider called your method',
      'It is canceled as soon as you send the next request',
    ],
    answer: 0,
    explain:
      'The model produces a name and arguments. The method runs in your process, when your loop calls it. That is the place to check permissions or ask a person.',
  },
  {
    type: 'number',
    id: 'messages-after-three-rounds',
    question:
      'An agent gets one question. The model asks for tools in its first three replies, two calls each time, and answers in the fourth. How many messages does the fourth request carry?',
    answer: 7,
    tolerance: 0,
    explain:
      'One question, then two messages per round: the reply with its calls, and one user message with both results. 1 + 3 × 2 = 7. The number of calls in a reply does not change the count.',
  },
  {
    type: 'choice',
    id: 'error-or-exception',
    question:
      'The model calls `findCustomer("Ana Ruis")` and no such customer exists. What helps the agent most?',
    options: [
      'Throw, and let the request to your application fail',
      'Return an error result that says no customer has that name and lists the closest ones',
      'Return an empty string',
    ],
    answer: 1,
    explain:
      'The model reads the result in its next request. A sentence that says what was wrong and what would be right gives it something to correct. An empty string can be read as "found, but no data".',
  },
]);
