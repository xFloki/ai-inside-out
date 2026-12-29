/** Questions this lesson adds to the test at the end of module 6. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'tokens-sent',
    question:
      'A prompt starts with 1,000 fixed tokens, and every round adds 200. How many tokens do the first 3 calls send in total? The first call sends only the fixed part.',
    answer: 3600,
    unit: 'tokens',
    explain: '1,000 + 1,200 + 1,400 = 3,600. Everything already said is sent again in every call.',
  },
  {
    type: 'choice',
    id: 'who-forgot',
    question:
      'After an hour of chat, an assistant no longer knows the budget you gave in your second message. The application uses a sliding window. What happened?',
    options: [
      'The round with the budget is no longer in the prompt',
      'The model overwrote it with newer facts',
      'The model needs to be trained again on the conversation',
    ],
    answer: 0,
    explain:
      'A model stores nothing between calls. It answers from the prompt of the current call, and the window has dropped that round.',
  },
  {
    type: 'order',
    id: 'cache-friendly',
    question:
      'Order the parts of a prompt so that a cache can reuse as much as possible between calls.',
    items: [
      'Tool definitions, the same in every call',
      'The system prompt, changed about once a month',
      'The conversation so far, which only grows',
      'The current time',
    ],
    explain:
      'A cache matches from the first token to the first difference, so what changes least goes first and what changes on every call goes last.',
  },
]);
