/** Questions this lesson adds to the test at the end of module 9 (/generative-media/test/). */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'columns-per-clip',
    question:
      'A speech model computes one spectrogram column every 10 ms. How many columns does a clip of 4 seconds give, not counting an extra one at the edge?',
    answer: 400,
    tolerance: 1,
    explain: '4 seconds are 4,000 ms, and 4,000 / 10 = 400.',
  },
  {
    type: 'choice',
    id: 'fluent-nonsense',
    question:
      'A meeting recording has a ten-minute coffee break with only background noise. The transcript shows several polite sentences there. What most likely happened?',
    options: [
      'The model heard whispering that people miss',
      'The decoder, a language model, wrote likely text although there was no speech',
      'The spectrogram was computed with slices that are too long',
    ],
    answer: 1,
    explain:
      'Without speech to hold on to, the decoder continues with whatever its training made likely, and by default it is not even allowed to stop at once. Removing silent parts first avoids most of this.',
  },
]);
