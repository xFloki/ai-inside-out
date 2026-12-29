/** Questions this lesson adds to the test at the end of module 0 (/start-here/test/). */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'last-column',
    question:
      '`scores` has shape `(5, 8)`. Which expression gives the last column, as an array of shape `(5,)`?',
    options: ['`scores[-1]`', '`scores[:, -1:]`', '`scores[:, -1]`'],
    answer: 2,
    explain:
      'The colon keeps every row and the number −1 picks the last column and drops that axis. `scores[-1]` is the last row, with 8 entries. `scores[:, -1:]` is a slice, so it keeps the axis: `(5, 1)`.',
  },
  {
    type: 'number',
    id: 'broadcast-size',
    question:
      '`a` has shape `(6,)` and `b` has shape `(4,)`. How many entries does `a[:, None] * b` have?',
    answer: 24,
    tolerance: 0.001,
    explain:
      '`a[:, None]` has shape `(6, 1)`. Against `(4,)` it stretches to `(6, 4)`: every entry of `a` times every entry of `b`, 6 × 4 = 24.',
  },
  {
    type: 'choice',
    id: 'product-kind',
    question:
      '`W` has shape `(3, 5)` and `x` has shape `(5,)`. You write `W * x` where you meant `W @ x`. What happens?',
    options: [
      'You get shape `(3, 5)` and no error',
      'NumPy raises a ValueError',
      'You get shape `(3,)`: both do the same here',
    ],
    answer: 0,
    explain:
      '`*` works entry by entry, so `x` is stretched over the 3 rows and the result keeps the shape `(3, 5)`. `@` would also add along each row and give `(3,)`.',
  },
]);
