/** Questions this lesson adds to the test at the end of module 15. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'everyone-passes',
    question:
      'You test five models on 30 of your invoices and all five read every invoice correctly. What do you do next?',
    options: [
      'Add invoices that went wrong before, such as blurred scans, and test again',
      'Take the largest model, to be safe',
      'Take the smallest model, since all five are equally good',
    ],
    answer: 0,
    explain:
      'A test that everybody passes shows only that it is easy. The five may be far apart on the invoices that cause trouble, and those are the ones to test.',
  },
  {
    type: 'number',
    id: 'cascade-share',
    question:
      'A small model takes 1 second per request and a large one 4 seconds. Every request goes to the small model first, and 25 of every 100 go on to the large one. How many seconds does a request take on average?',
    answer: 2,
    explain:
      'All requests pay 1 second for the small model, and a quarter also pay 4 seconds: 1 + 0.25 × 4 = 2. The large model alone would take 4.',
  },
  {
    type: 'choice',
    id: 'what-the-card-cannot-say',
    question: 'Which of these can you not find out from a model card, however good it is?',
    options: [
      'Whether the license lets your company use the model',
      'Which languages its makers trained it for',
      'How often it is right on your own requests',
    ],
    answer: 2,
    explain:
      'A card describes the model and how its makers tested it. Your requests, your prompt and your idea of a right answer are not in it, so you have to run them.',
  },
]);
