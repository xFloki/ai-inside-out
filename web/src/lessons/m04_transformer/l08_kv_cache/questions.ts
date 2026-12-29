/** Questions this lesson adds to the test at the end of module 4. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'tokens-with-cache',
    question:
      'A model reads a prompt of 200 tokens and writes 50, with a KV cache. How many tokens go through the network in total? The last token written is never read.',
    answer: 249,
    explain:
      'The first call reads the 200 of the prompt. Each of the other 49 calls reads one token: 200 + 49.',
  },
  {
    type: 'choice',
    id: 'edit-in-the-middle',
    question:
      'A model has read a text of 1,000 tokens. You change only token 300 and send the text again. What can it reuse?',
    options: [
      'The keys and values of tokens 1 to 299',
      'Everything except token 300',
      'Nothing: any change empties the cache',
    ],
    answer: 0,
    explain:
      'Tokens after the change have looked at it, directly or through other tokens, so their vectors change from the second block on. Tokens before it could not see it.',
  },
]);
