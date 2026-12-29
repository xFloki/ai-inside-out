/** Questions this lesson adds to the test at the end of the capstones module. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'agreement-wins',
    question:
      'Reciprocal rank fusion adds `1 / (60 + rank)` for each list a chunk is in. Chunk A is 1st in one list and missing from the other. Chunk B is 10th in both. Which one ranks higher?',
    options: ['Chunk A', 'Chunk B', 'They tie'],
    answer: 1,
    explain:
      'A scores 1/61 = 0.016. B scores 1/70 + 1/70 = 0.029. With a constant as large as 60, being in both lists counts for more than being first in one.',
  },
  {
    type: 'choice',
    id: 'second-one',
    question:
      'A chat app over your files lists three ferries. The user types “What about the second one?”, and the app searches with exactly those words. What goes wrong first?',
    options: [
      'The search: the message does not say what it is about',
      'The model: it cannot count to two',
      'The citation check: the source numbers are off by one',
    ],
    answer: 0,
    explain:
      'No chunk is about “the second one”. The app has to put the name of the ferry back into the question before it searches.',
  },
  {
    type: 'number',
    id: 'context-budget',
    question:
      'The best chunks for a question have 250, 200, 180 and 90 tokens, in that order. The app adds them in order and stops at the first one that would pass its budget of 600 tokens. How many chunks go into the prompt?',
    answer: 2,
    unit: 'chunks',
    explain:
      '250 + 200 = 450 fits. Adding 180 would make 630, so the app stops there. The chunk of 90 would fit, but the app never looks at it.',
  },
]);
