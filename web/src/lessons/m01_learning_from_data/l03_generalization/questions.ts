/** Questions this lesson adds to the test at the end of module 1 (/learning-from-data/test/). */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'trade-gone-wrong',
    question:
      'A model has bias² 0.10, variance 0.05 and noise 0.02. You switch to a more flexible one: bias² halves and variance triples. What is the new expected squared error?',
    answer: 0.22,
    tolerance: 0.001,
    explain:
      '0.05 + 0.15 + 0.02 = 0.22, up from 0.17. The model fits the pattern better on average, and still predicts worse.',
  },
  {
    type: 'choice',
    id: 'both-errors-high',
    question:
      'Training error and validation error are both 0.90, and the noise is about 0.06. What is most likely to help?',
    options: [
      'More training data of the same kind',
      'A stronger penalty on the weights',
      'A more flexible model',
    ],
    answer: 2,
    explain:
      'The model does not even fit the points it was trained on: it underfits. More data does not give a line the power to bend, and a penalty makes it stiffer still.',
  },
  {
    type: 'choice',
    id: 'lucky-split',
    question:
      'You have 20 labeled points and hold out 4 of them for validation. Two models get validation errors of 0.10 and 0.12. What should you conclude?',
    options: [
      'The first model is better',
      'Little: with 4 points, luck can easily make that difference',
      'Both models are overfitting',
    ],
    answer: 1,
    explain:
      'An average over 4 points moves a lot when the points change. Validate on more points, or repeat with other splits, before you choose.',
  },
]);
