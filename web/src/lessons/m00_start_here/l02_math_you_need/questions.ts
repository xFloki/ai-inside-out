/** Questions this lesson adds to the test at the end of module 0 (/start-here/test/). */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'right-angle',
    question: 'Which vector stands at a right angle to (2, 1)?',
    options: ['(1, 2)', '(−2, −1)', '(−1, 2)'],
    answer: 2,
    explain:
      'At a right angle the dot product is 0: 2 × (−1) + 1 × 2 = 0. For (1, 2) it is 4, and for (−2, −1), the opposite direction, it is −5.',
  },
  {
    type: 'choice',
    id: 'steep-left',
    question:
      'A ball looks for the lowest place. Where it stands, the slope is −4, and it steps against the slope by a tenth of it. Where does it go?',
    options: ['0.4 to the right', '0.4 to the left', '4 to the right'],
    answer: 0,
    explain:
      'A tenth of −4 is −0.4, and going against it means moving by +0.4: to the right, where the ground goes down.',
  },
]);
