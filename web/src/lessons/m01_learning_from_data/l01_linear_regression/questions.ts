/**
 * Questions this lesson adds to the test at the end of module 1 (/learning-from-data/test/).
 *
 * This is the example to copy. Two or three questions per lesson, one idea each, and none of
 * them a quiz that is already on the lesson page: the test asks whether the idea transfers.
 * Every number is worked out in `explain`, from the lesson's three points (0, 1), (1, 3), (2, 2).
 */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'one-big-miss',
    question:
      'Line A misses each of three points by 1. Line B passes through two of them and misses the third by 2. Which line has the lower mean squared error?',
    options: ['Line A', 'Line B', 'Neither: the two losses are equal'],
    answer: 0,
    explain:
      'Line A: (1 + 1 + 1) / 3 = 1. Line B: (0 + 0 + 4) / 3 = 1.33. Squaring makes one miss of 2 cost more than three misses of 1, even though the misses of B add up to less.',
  },
  {
    type: 'number',
    id: 'step-against-the-slope',
    question:
      'The line is at `w = 1`, `b = 0`, and the gradient of the loss along `b` is −2. With a learning rate of 0.25, what is `b` after one step of gradient descent?',
    answer: 0.5,
    tolerance: 0.001,
    explain:
      'The update is `b = b - lr * grad_b`, so b = 0 − 0.25 × (−2) = 0.5. A negative gradient means the loss falls when `b` rises, and subtracting it moves `b` up.',
  },
  {
    type: 'order',
    id: 'one-iteration',
    question: 'Put the four parts of one gradient descent step in the order they run.',
    items: [
      'Predict `w * x + b` for every point',
      'Subtract the real `y` from each prediction to get the errors',
      'Turn the errors into the gradient: one slope for `w`, one for `b`',
      'Move `w` and `b` against their slopes, by the learning rate times each slope',
    ],
    explain:
      'Each part needs the one before it: errors need predictions, the gradient is an average over the errors, and the update needs the gradient. Then the loop starts again with the new `w` and `b`.',
  },
]);
