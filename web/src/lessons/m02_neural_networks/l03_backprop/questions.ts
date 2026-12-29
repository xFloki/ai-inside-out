import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'backprop-chain',
    question: 'L = (3 · w + 1)² and w = 1. What is the slope of L with respect to w?',
    answer: 24,
    tolerance: 0.001,
    explain:
      'The inside is 3 · 1 + 1 = 4. The square has a local slope of 2 · 4 = 8 and the product a local slope of 3. Along a chain, slopes multiply: 8 · 3 = 24.',
  },
  {
    type: 'choice',
    id: 'backprop-local-slopes',
    question:
      'A slope of 6 arrives at the node p = a · b, with a = 2 and b = 5. Which slopes does the node send back to a and to b?',
    options: ['12 to a and 30 to b', '30 to a and 12 to b', '6 to a and 6 to b'],
    answer: 1,
    explain:
      'A product scales each side by the value of the other side: a receives 5 · 6 = 30 and b receives 2 · 6 = 12. Sending 6 to both is what a sum does.',
  },
  {
    type: 'order',
    id: 'backprop-order',
    question: 'Put the work of backpropagation on one formula in order.',
    items: [
      'Compute every value from the inputs to the loss, and store it',
      'Set the slope of the loss with respect to itself to 1',
      'Send slopes back from each node to the values it was computed from',
      'Read the slope that has gathered at each parameter',
    ],
    explain:
      'The backward walk needs the stored values for its local slopes, and it starts from the one slope that is known: the loss changes by 1 per unit of itself.',
  },
]);
