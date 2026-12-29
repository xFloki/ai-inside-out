/** Questions this lesson adds to the test at the end of module 1 (/learning-from-data/test/). */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'loss-of-a-fifth',
    question:
      'A classifier gives a probability of 0.2 to the class that turns out to be the right one. What is the cross-entropy loss of this point? Use the natural logarithm.',
    answer: 1.609,
    tolerance: 0.01,
    explain: 'The loss is −ln(0.2) = 1.609. Giving the right class 0.5 would have cost 0.693.',
  },
  {
    type: 'choice',
    id: 'strongest-pull',
    question:
      'Three points, each with the predicted probability of class 1 and its label: A (0.9, label 1), B (0.6, label 0), C (0.2, label 0). All have inputs of the same size. Which one pulls hardest on the weights?',
    options: [
      'A, because the model is most certain about it',
      'B, because its error is the largest',
      'C, because its probability is the lowest',
    ],
    answer: 1,
    explain:
      'The pull is the error times the input. The errors are 0.9 − 1 = −0.1, 0.6 − 0 = 0.6 and 0.2 − 0 = 0.2.',
  },
  {
    type: 'choice',
    id: 'three-classes',
    question: 'You add a third class to a two-class problem. What replaces the sigmoid?',
    options: [
      'Three separate sigmoids that add up to 1',
      'A softmax over three logits',
      'A step function with two thresholds',
    ],
    answer: 1,
    explain:
      'Softmax turns any number of logits into probabilities that add up to 1. Separate sigmoids do not know about each other, so nothing makes them add up to 1.',
  },
]);
