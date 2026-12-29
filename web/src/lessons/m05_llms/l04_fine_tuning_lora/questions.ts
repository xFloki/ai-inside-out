import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'adapter-size',
    question:
      'A matrix is 2,000 × 1,000. How many numbers does a LoRA adapter of rank 4 train on it?',
    answer: 12000,
    unit: 'numbers',
    explain: '`4 * (2000 + 1000) = 12000`, against 2,000,000 in the whole matrix.',
  },
  {
    type: 'choice',
    id: 'many-customers',
    question:
      'You need one model adapted to 50 customers, each with its own data. Why do adapters fit better than full fine-tuning?',
    options: [
      'You store one base model and 50 small files, and swap them',
      'Adapters always reach a lower loss',
      'Adapters need no training data',
    ],
    answer: 0,
    explain:
      'The base never changes, so all customers share it. Full fine-tuning would leave you 50 complete copies.',
  },
  {
    type: 'choice',
    id: 'after-merge',
    question: 'You merge an adapter into the matrix and delete A and B. What have you lost?',
    options: [
      'Nothing in the outputs, but you can no longer take the change off',
      'The new behavior',
      'Speed, because the merged matrix is larger',
    ],
    answer: 0,
    explain:
      'The merged matrix has the same shape and gives the same outputs up to rounding. Without A and B, or a copy of the original, the change cannot be subtracted.',
  },
]);
