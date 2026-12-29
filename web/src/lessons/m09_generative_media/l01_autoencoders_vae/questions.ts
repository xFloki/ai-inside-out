/** Questions this lesson adds to the test at the end of module 9. None is a quiz of the page. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'cost-of-a-center',
    question:
      'An encoder gives an image the center μ = 2 and the spread σ = 1 in one dimension. How much does the KL term charge for that dimension?',
    answer: 2,
    tolerance: 0.001,
    explain:
      '½ (μ² + σ² − 1 − log σ²) = ½ (4 + 1 − 1 − 0) = 2. The spread is already right, so the whole cost is for being away from the origin.',
  },
  {
    type: 'choice',
    id: 'same-blur',
    question:
      'Your VAE draws the same blurry image for every input, and its KL term has been almost 0 since the first epochs. What do you try first?',
    options: ['Make the KL term count less', 'Train for longer', 'Make the KL term count more'],
    answer: 0,
    explain:
      'A KL term near 0 means every code is a standard normal, whatever the image, so the decoder has nothing to read. The KL term won. Weighing it less makes room for the code to say something.',
  },
  {
    type: 'order',
    id: 'vae-forward',
    question: 'Put one training step of a VAE in order.',
    items: [
      'The encoder outputs a center and a spread',
      'Noise is drawn from a standard normal',
      'The noise is scaled by the spread and added to the center',
      'The decoder draws an image from the code',
      'The image is compared with the input, and the KL term is added',
    ],
    explain:
      'The noise enters between the encoder and the decoder, which is why the decoder has to cope with a cloud and not with a single point.',
  },
]);
