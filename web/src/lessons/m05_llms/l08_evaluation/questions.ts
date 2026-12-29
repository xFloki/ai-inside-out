/** Questions this lesson adds to the test at the end of module 5. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'paired-difference',
    question:
      'Two models answer the same 300 questions. The 95% interval of the difference in accuracy, A minus B, runs from −1 to +6 points. What do you report?',
    options: [
      'A is better, by about 2.5 points',
      'The exam does not show a difference: more questions are needed',
      'The two models are equally good',
    ],
    answer: 1,
    explain:
      'Zero is inside the interval, so B could be as good as A or slightly better. That is not proof that they are equal either: the same interval also allows a lead of 6 points.',
  },
  {
    type: 'number',
    id: 'guessing-baseline',
    question:
      'An exam has 60 questions with 4 options and 40 questions with 2 options. What accuracy, in percent, does blind guessing get on average?',
    answer: 35,
    tolerance: 0.5,
    explain:
      'Guessing gets 60 × 1/4 = 15 of the first kind and 40 × 1/2 = 20 of the second: 35 of 100. A score near 35% on this exam is no evidence that the model learned anything.',
  },
]);
