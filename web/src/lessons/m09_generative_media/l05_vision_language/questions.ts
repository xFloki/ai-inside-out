/** Questions this lesson adds to the test at the end of module 9 (/generative-media/test/). */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'patch-count',
    question:
      'A vision transformer reads photos of 512 × 512 pixels in patches of 16 × 16. How many patch tokens does one photo become?',
    answer: 1024,
    tolerance: 0,
    explain: '512 / 16 = 32 patches per side, and 32 × 32 = 1,024.',
  },
  {
    type: 'choice',
    id: 'forced-choice',
    question:
      'You give CLIP a photo of a bicycle and two labels: “a cat” and “a dog”. It answers “a dog” with 90%. What does the 90% mean?',
    options: [
      'The photo looks 90% like a dog',
      'Of these two labels, the dog fits better; both may fit badly',
      'CLIP has seen this photo before with the word dog',
    ],
    answer: 1,
    explain:
      'Softmax only compares the labels you offered, and the results must add up to 100%. The similarities themselves would show that neither label fits.',
  },
]);
