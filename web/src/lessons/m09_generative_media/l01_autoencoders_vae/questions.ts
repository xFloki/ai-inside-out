/** Questions this lesson adds to the test at the end of the generative media module. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'draw-a-code',
    question:
      'A VAE encodes an image with center μ = 2 and spread σ = 0.5 in one dimension. The random number is ε = −1. What is the code?',
    answer: 1.5,
    tolerance: 0.001,
    explain: 'z = μ + σ · ε = 2 + 0.5 · (−1) = 1.5.',
  },
  {
    type: 'choice',
    id: 'no-penalty',
    question:
      'You train a VAE and set the weight of the KL term to 0. What can the encoder do that it could not do before?',
    options: [
      'Shrink every spread toward zero and place the codes anywhere, like a plain autoencoder',
      'Rebuild every image perfectly from two numbers',
      'Keep all codes close to the origin',
    ],
    answer: 0,
    explain:
      'The KL term is what makes narrow clouds and distant centers expensive. Without it only the reconstruction counts, and for that a noise-free code is best. Two numbers still cannot hold every detail.',
  },
]);
