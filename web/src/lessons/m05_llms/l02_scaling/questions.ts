/**
 * Questions this lesson adds to the test at the end of module 5. None repeats a quiz of the page:
 * each one asks for the same idea in a new situation.
 */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'tokens-for-a-budget',
    question:
      'A model of 1 billion parameters gets a budget of 6 × 10²⁰ FLOPs. How many tokens, in billions, can it read?',
    answer: 100,
    tolerance: 0.5,
    explain:
      'Compute is about 6 × parameters × tokens, so tokens = 6 × 10²⁰ / (6 × 10⁹) = 10¹¹, or 100 billion. That is 100 tokens per parameter.',
  },
  {
    type: 'choice',
    id: 'which-split',
    question:
      'A model fits on one GPU, but one GPU would need a year to read all the training text. Which way of splitting the run helps first?',
    options: [
      'Tensor parallelism: cut each matrix over several GPUs',
      'Data parallelism: copies of the model read different batches and average their gradients',
      'Pipeline parallelism: put different layers on different GPUs',
    ],
    answer: 1,
    explain:
      'The model already fits, so the problem is time, not memory. Data parallelism lets N copies read N batches at once. Tensor and pipeline parallelism exist mainly for models too large for one GPU.',
  },
]);
