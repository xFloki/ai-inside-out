/** Questions this lesson adds to the test at the end of module 0 (/start-here/test/). */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'product-entry',
    question:
      'A has the rows (1, 0, 2) and (3, 1, 0). B has the rows (4, 1), (2, 0) and (5, 6). What is the entry of AB in row 2, column 1?',
    answer: 14,
    tolerance: 0.001,
    explain:
      'Row 2 of A is (3, 1, 0) and column 1 of B is (4, 2, 5). Their dot product is 3 × 4 + 1 × 2 + 0 × 5 = 14.',
  },
  {
    type: 'number',
    id: 'small-nudge',
    question:
      'For `f(x) = x²` the derivative is `2x`. You stand at `x = 5` and move `x` up by 0.01. By about how much does `f` grow?',
    answer: 0.1,
    tolerance: 0.002,
    explain:
      'The slope at 5 is 10, and 10 × 0.01 = 0.1. The exact answer, 5.01² − 25 = 0.1001, is almost the same.',
  },
]);
