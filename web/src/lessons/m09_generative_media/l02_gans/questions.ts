/** Questions this lesson adds to the test at the end of the generative media module. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'generator-loss',
    question:
      'A discriminator gives a generated picture a probability of 0.5 of being real. What is the generator loss `-ln D(fake)` for it?',
    answer: 0.693,
    tolerance: 0.006,
    explain:
      '−ln 0.5 = 0.693. This is also the value at perfect balance, where the discriminator answers 0.5 for everything.',
  },
  {
    type: 'choice',
    id: 'same-face',
    question:
      'A face generator makes sharp, convincing portraits, but thousands of different noise inputs give only three faces. What has happened?',
    options: [
      'Mode collapse: every sample is good on its own, and the variety is gone',
      'Overfitting: the generator has copied three training photos',
      'The noise has too many numbers for the generator to use',
    ],
    answer: 0,
    explain:
      'The generator is scored one sample at a time, so repeating a few that fool the discriminator costs it nothing. The faces do not have to be training photos, which the generator never sees.',
  },
  {
    type: 'order',
    id: 'one-round',
    question: 'Put the parts of one training round of a GAN in order.',
    items: [
      'The generator turns noise into fakes for the discriminator',
      'The discriminator rates real points and those fakes',
      'The discriminator updates its weights',
      'New fakes go through the updated discriminator, and the generator updates its weights',
    ],
    explain:
      'The discriminator learns first, from real and fake together. The generator then learns against the improved opponent.',
  },
]);
