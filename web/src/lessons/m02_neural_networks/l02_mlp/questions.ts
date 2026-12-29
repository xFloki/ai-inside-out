import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'mlp-count-parameters',
    question:
      'A network reads 3 numbers, has one hidden layer of 5 neurons and one output neuron. How many parameters does it have, biases included?',
    answer: 26,
    tolerance: 0.001,
    explain:
      'The hidden layer has 3 · 5 weights and 5 biases, 20 in all. The output neuron has 5 weights and 1 bias, 6 in all. 20 + 6 = 26.',
  },
  {
    type: 'choice',
    id: 'mlp-confident-mistake',
    question:
      'Two predictions for a point whose label is 1: network A says 0.5, network B says 0.01. How do their cross-entropy losses compare?',
    options: [
      'B costs about twice as much as A',
      'B costs more than six times as much as A',
      'They cost the same, because both are wrong',
    ],
    answer: 1,
    explain:
      'The loss is minus the logarithm of the probability given to the right answer: −log 0.5 = 0.69 for A and −log 0.01 = 4.61 for B, about 6.6 times as much.',
  },
]);
