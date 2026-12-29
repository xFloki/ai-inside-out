/** Questions this lesson adds to the test at the end of module 3. Numbers are worked out in `explain`. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'cosine-by-hand',
    question: 'What is the cosine similarity of the vectors `[3, 4]` and `[4, 3]`?',
    answer: 0.96,
    tolerance: 0.005,
    explain:
      'The dot product is 3 × 4 + 4 × 3 = 24. Both vectors have length 5, so the cosine is 24 / 25 = 0.96.',
  },
  {
    type: 'choice',
    id: 'never-together',
    question:
      'In a training text the words "sofa" and "couch" never appear near each other, but both appear next to "sit", "living" and "cushion". Where do their vectors end up after skip-gram training?',
    options: [
      'Far apart, because they never form a pair',
      'Close together, because they are pulled toward the same neighbors',
      'In opposite directions, because they compete for the same places',
    ],
    answer: 1,
    explain:
      'The vector of a word is moved toward the vectors of its neighbors. Two words with the same neighbors are pulled the same way, whether or not they ever meet.',
  },
  {
    type: 'number',
    id: 'first-loss-two-fakes',
    question:
      'You train skip-gram with 2 fake neighbors per real pair instead of 5. The neighbor table starts at zero, so every probability is 0.5. What is the loss of the first pair? (−ln 0.5 is 0.693.)',
    answer: 2.08,
    tolerance: 0.01,
    explain:
      'There are 3 yes-or-no answers, 1 real and 2 fake, and each costs 0.693. That makes 2.08.',
  },
]);
