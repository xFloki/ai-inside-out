/** Questions this lesson adds to the test at the end of module 2. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'five-by-five',
    question:
      'A 5 × 5 filter slides over a 32 × 32 image with stride 1 and no padding. How many pixels wide is the output?',
    answer: 28,
    explain: 'The filter fits at 32 − 5 + 1 = 28 positions along each side.',
  },
  {
    type: 'number',
    id: 'second-layer',
    question:
      'A layer reads 8 feature maps and has 16 filters of 3 × 3, each with one bias. How many parameters does it have?',
    answer: 1168,
    explain:
      'Each filter reads all 8 maps, so it has 3 × 3 × 8 = 72 weights and one bias. 16 × 73 = 1,168.',
  },
  {
    type: 'choice',
    id: 'shuffled-pixels',
    question:
      'You shuffle the pixels of every image, always in the same way, and train again from scratch. Which network suffers?',
    options: ['The CNN', 'The fully connected network', 'Both, equally'],
    answer: 0,
    explain:
      'A convolution assumes that neighboring pixels belong together, and the shuffle destroys that. A fully connected layer has a separate weight for every pixel and no idea of who is next to whom, so for it a fixed shuffle is only a renaming of its inputs.',
  },
]);
