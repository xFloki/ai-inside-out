/** Questions this lesson adds to the test at the end of module 9. None is a quiz of the page. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'jump-to-a-step',
    question:
      'At some step the signal factor is 0.8 and the noise factor is 0.6. A clean value is 1 and the noise drawn for it is −0.5. What is the noisy value?',
    answer: 0.5,
    tolerance: 0.001,
    explain:
      'Signal times clean value plus noise factor times noise: 0.8 × 1 + 0.6 × (−0.5) = 0.8 − 0.3 = 0.5.',
  },
  {
    type: 'choice',
    id: 'loss-will-not-drop',
    question:
      'The training loss of a diffusion model falls and then stays well above zero, yet its samples look right. What is going on?',
    options: [
      'The network is too small, because a good one would reach zero',
      'Many clean points could have led to the same noisy one, so the exact noise cannot be known',
      'The learning rate is too high',
    ],
    answer: 1,
    explain:
      'The best possible answer is an average over all the noises that fit, and an average is not the exact one. Some error remains however good the network is, so look at the samples.',
  },
  {
    type: 'order',
    id: 'diffusion-training',
    question: 'Put one training step of a diffusion model in order.',
    items: [
      'Take a clean example from the data',
      'Pick a random step and draw random noise',
      'Jump to the noisy version at that step',
      'Let the network predict the noise',
      'Compare the prediction with the noise you drew',
    ],
    explain:
      'We made the noise ourselves, so the right answer is free. The jump goes straight to the chosen step, with no loop over the earlier ones.',
  },
]);
