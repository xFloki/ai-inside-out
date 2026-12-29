import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'neuron-relu-output',
    question:
      'A neuron has weights `[2, -1]`, bias `-1` and a ReLU activation. What does it output for the input `[3, 1]`?',
    answer: 4,
    tolerance: 0.001,
    explain:
      'The weighted sum is 2 · 3 + (−1) · 1 − 1 = 4. It is positive, so the ReLU passes it on unchanged.',
  },
  {
    type: 'choice',
    id: 'neuron-line-or-not',
    question: 'Which of these jobs can a single neuron with two inputs do without a mistake?',
    options: [
      'Output 1 when the two inputs, each 0 or 1, are equal',
      'Output 1 when the first input, 0 or 1, is on and the second is off',
      'Output 1 for the points inside a circle',
    ],
    answer: 1,
    explain:
      'One neuron draws one straight line. A line can cut the corner (1, 0) off from the other three. "Equal" puts its two 1s on opposite corners, like XOR, and the inside of a circle has a curved border.',
  },
]);
