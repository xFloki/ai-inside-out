/** Questions this lesson adds to the test at the end of module 2. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'steepest-direction',
    question:
      'A loss surface has curvature 50 along its steepest direction and 1 along its flattest. Above what learning rate does plain SGD diverge?',
    answer: 0.04,
    tolerance: 0.0005,
    explain:
      'Along a direction with curvature 50 each step multiplies the distance by 1 − 50 × lr. That stays between −1 and 1 only while lr is below 2 / 50 = 0.04. The flat direction does not set the limit, it only makes the run slow.',
  },
  {
    type: 'choice',
    id: 'rescaled-loss',
    question:
      'Someone multiplies the loss by 1,000 and changes nothing else. Which optimizer follows almost the same path as before?',
    options: ['SGD', 'SGD with momentum', 'Adam'],
    answer: 2,
    explain:
      'Every gradient becomes 1,000 times larger. Adam divides the average gradient by the average size of the gradient, so the factor cancels. SGD and momentum take steps 1,000 times longer and probably diverge.',
  },
  {
    type: 'choice',
    id: 'dropout-left-on',
    question:
      'A trained network uses dropout, and someone forgets to switch it off before using it. What do they notice?',
    options: [
      'The same input gives a different output each time',
      'The network stops giving any output',
      'The weights slowly change',
    ],
    answer: 0,
    explain:
      'Dropout zeroes a random set of activations at every pass, so each pass runs a slightly different network. It never changes the weights: only the optimizer does.',
  },
]);
