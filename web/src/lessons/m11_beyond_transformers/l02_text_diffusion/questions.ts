/** Questions this lesson adds to the test of module 11. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'three-coins',
    question:
      'Three hidden words must all be “day” or all be “night”, each version equally common. A model guesses all three in one round. What percentage of its lines is correct?',
    answer: 25,
    tolerance: 0.5,
    explain:
      'Each gap flips its own coin, so there are 8 equally likely lines, and 2 of them are correct: 2 / 8 = 25%. One gap per round would give 100%.',
  },
  {
    type: 'choice',
    id: 'why-random-share',
    question: 'Why does training hide a random share of the characters, and not always half?',
    options: [
      'Because it makes the loss smaller',
      'Because while writing, the model meets every share, from all hidden to almost none',
      'Because it keeps the model from seeing the end of the line',
    ],
    answer: 1,
    explain:
      'The first round starts from a blank line and the last one has a single gap. A model that only practiced on half-hidden lines is lost at the start, when there is nothing to read.',
  },
]);
