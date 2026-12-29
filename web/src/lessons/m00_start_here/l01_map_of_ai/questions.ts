/** Questions this lesson adds to the test at the end of module 0 (/start-here/test/). */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'song-weights',
    question:
      'A music app predicts whether you will skip a song. It uses a weighted sum of ten habits, and the ten weights were fitted to a million past listens. What is it?',
    options: [
      'AI, but not machine learning: a weighted sum is just a formula',
      'Machine learning, but not deep learning',
      'Deep learning, because it was fitted to a million examples',
    ],
    answer: 1,
    explain:
      'The weights came from data, so it is machine learning. Deep learning needs a network with several learned layers. The amount of data does not decide it.',
  },
  {
    type: 'choice',
    id: 'x-ray-label',
    question:
      'A deep network looks at an X-ray and answers “fracture” or “no fracture”. Which description fits?',
    options: [
      'Deep learning, but not generative',
      'Generative AI, because it produces an answer',
      'Neither: medical software follows written rules',
    ],
    answer: 0,
    explain:
      'It sorts its input into one of two labels. A generative model produces new content, such as a text or an image.',
  },
  {
    type: 'number',
    id: 'equal-word',
    question:
      'The spam filter scores a word with `ln(share in spam) - ln(share in the others)`. The word “meeting” makes up 2% of the words on both sides. What is its score?',
    answer: 0,
    tolerance: 0.001,
    explain:
      'Both logarithms are the same, so the difference is 0. The word says nothing about spam, and it moves the total neither way.',
  },
]);
