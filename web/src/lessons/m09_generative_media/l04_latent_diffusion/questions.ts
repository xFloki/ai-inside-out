/** Questions this lesson adds to the test at the end of the generative media module. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'guided',
    question:
      'For one number, the network predicts 1.0 without the prompt and 0.6 with it. What is the guided prediction at a guidance scale of 5?',
    answer: -1,
    tolerance: 0.001,
    explain: '1.0 + 5 · (0.6 − 1.0) = 1.0 − 2.0 = −1.0. Guidance goes well past both predictions.',
  },
  {
    type: 'choice',
    id: 'cost-of-a-step',
    question:
      'An image generator makes 30 denoising steps with ordinary classifier-free guidance. How many predictions does the denoiser make, and how often does the VAE decoder run?',
    options: [
      '60 predictions, decoder once',
      '30 predictions, decoder 30 times',
      '30 predictions, decoder once',
    ],
    answer: 0,
    explain:
      'Each step needs one prediction with the prompt and one without it. The decoder only turns the finished latent into pixels.',
  },
]);
