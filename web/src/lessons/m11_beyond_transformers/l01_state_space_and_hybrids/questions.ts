/** Questions this lesson adds to the test of module 11. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'two-steps-of-fading',
    question:
      'A state holds 8 and keeps half of itself at every token. The next three tokens write nothing. What does it hold then?',
    answer: 1,
    tolerance: 0.001,
    explain:
      '8 × 0.5 × 0.5 × 0.5 = 1. A fixed setting forgets at the same speed, whatever arrives.',
  },
  {
    type: 'choice',
    id: 'which-layer-to-keep',
    question:
      'A contract of 300 pages goes in, and the user asks for the exact wording of clause 7. Which part of a hybrid model helps most?',
    options: [
      'The state-space layers, because they have read every page',
      'The attention layers, because they can go back to the exact tokens',
      'Both equally: they carry the same information',
    ],
    answer: 1,
    explain:
      'A state of fixed size blends what it reads. The attention layers still have a key and a value for every token, so exact wording can be looked up.',
  },
]);
