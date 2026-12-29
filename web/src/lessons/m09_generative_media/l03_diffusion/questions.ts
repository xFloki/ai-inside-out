/** Questions this lesson adds to the test at the end of the generative media module. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'noisy-point',
    question:
      'A clean value is 2. At some step the signal factor is 0.6 and the noise factor is 0.8. The noise drawn is −1. What is the noisy value?',
    answer: 0.4,
    tolerance: 0.001,
    explain: '0.6 · 2 + 0.8 · (−1) = 1.2 − 0.8 = 0.4.',
  },
  {
    type: 'choice',
    id: 'why-small-steps',
    question:
      'From pure noise, a trained network guesses the clean image in a single jump. What does a single such guess look like?',
    options: [
      'A blurry average of many images',
      'A sharp image, the same as with many steps',
      'Pure noise, because nothing was learned about that level',
    ],
    answer: 0,
    explain:
      'Almost any image could be behind pure noise, and the guess with the smallest squared error is close to the average of them. Small steps let each new guess start from a point that is already a little less ambiguous.',
  },
]);
