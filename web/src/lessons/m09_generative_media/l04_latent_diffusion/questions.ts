/** Questions this lesson adds to the test at the end of module 9. None is a quiz of the page. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'how-much-smaller',
    question:
      'A generator shrinks a 1,024 × 1,024 color image (3 numbers per pixel) into a latent grid of 128 × 128 × 16. How many times fewer numbers does the denoiser work on?',
    answer: 12,
    tolerance: 0.01,
    unit: 'times',
    explain:
      '1,024 × 1,024 × 3 = 3,145,728 numbers become 128 × 128 × 16 = 262,144. The first divided by the second is 12.',
  },
  {
    type: 'choice',
    id: 'scale-zero',
    question:
      'You ask a class-conditional model for a 7 and set the guidance scale to 0 by mistake, with w multiplying the difference between the two predictions. What do you get?',
    options: [
      'Pure noise',
      'A 7, but a blurry one',
      'Some digit, whichever the starting noise leads to',
    ],
    answer: 2,
    explain:
      'With the difference multiplied by 0, only the prediction without the label is left. That is still a working model of digits. It just has not heard your request.',
  },
  {
    type: 'choice',
    id: 'labels-never-hidden',
    question:
      'A colleague trained a conditional diffusion model but forgot to hide the label in some of the examples. Which part of guidance breaks?',
    options: [
      'The prediction with the label',
      'The prediction without the label',
      'The VAE decoder',
    ],
    answer: 1,
    explain:
      'The network never met the "no label" input, so what it predicts for it means nothing. Guidance measures its difference from that prediction, so it breaks too. Asking with the label and scale 1 still works.',
  },
]);
