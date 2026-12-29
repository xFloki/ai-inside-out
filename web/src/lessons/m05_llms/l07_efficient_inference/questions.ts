/** Questions this lesson adds to the test at the end of module 5. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'scale-3-bits',
    question:
      'Signed 3-bit codes run from −3 to 3. The largest absolute weight in a group is 1.5. What is the scale, the size of one step?',
    answer: 0.5,
    explain: 'The largest weight maps to the largest code: 1.5 / 3 = 0.5.',
  },
  {
    type: 'choice',
    id: 'outlier-blocks',
    question:
      'A matrix has a few very large weights. Which change protects the small ones best without using more bits per code?',
    options: [
      'One scale for each short block of weights',
      'One scale for the whole matrix, set by the largest weight',
      'Quantizing twice, so that the second pass corrects the first',
    ],
    answer: 0,
    explain:
      'Each scale is set by the largest weight that shares it. With short blocks, a large weight only spoils its own block.',
  },
]);
