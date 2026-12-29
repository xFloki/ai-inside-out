/** Questions this lesson adds to the test at the end of its module. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'room-left',
    question:
      'A model has a window of 8,000 tokens and you keep 1,000 free for the reply. The context is 6,200 tokens. How many tokens may the next tool result add?',
    answer: 800,
    tolerance: 0.001,
    explain:
      'The call may send 8,000 − 1,000 = 7,000 tokens, and 6,200 are taken: 7,000 − 6,200 = 800.',
  },
  {
    type: 'choice',
    id: 'pick-a-policy',
    question:
      'An agent has read thirty long files. The user stated the requirements in the first message, and the files can be read again. Which policy fits best?',
    options: ['Drop the oldest turns', 'Clear the old tool results', 'Keep everything'],
    answer: 1,
    explain:
      'The files are the bulk, and they can be fetched again. Dropping the oldest turns would throw away the requirements.',
  },
  {
    type: 'choice',
    id: 'next-week',
    question:
      'A user comes back a week later in a new conversation, and the assistant knows their name. How?',
    options: [
      'The model learned it from the first conversation',
      'Your code saved it and put it in the new context',
      'The context window was large enough',
    ],
    answer: 1,
    explain:
      'The model keeps nothing between calls. A stored note, sent again, is the only bridge between two conversations.',
  },
]);
