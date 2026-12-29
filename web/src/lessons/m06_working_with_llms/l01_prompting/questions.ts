/** Questions this lesson adds to the test at the end of module 6. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'which-part-is-missing',
    question:
      'A prompt says: "Is this review positive or negative? Answer with one word." The answers are always one of the two words, but sarcastic reviews come out wrong. Your team has a rule for sarcasm. What do you add first?',
    options: [
      'The rule, with one sarcastic review as an example',
      'A stricter format rule',
      'A request to be more careful',
    ],
    answer: 0,
    explain:
      'The format already works. The model lacks your rule for a case it finds ambiguous, so add that fact, and show it once.',
  },
  {
    type: 'number',
    id: 'usable-and-right',
    question:
      'Out of 50 answers, 45 are one of the allowed labels, and 9 of those 45 name the wrong one. How many of the 50 are right?',
    answer: 36,
    explain:
      '45 usable minus 9 wrong is 36. The 5 answers outside the labels count as failures too.',
  },
  {
    type: 'choice',
    id: 'noise-or-gain',
    question:
      'On the same 20 test messages, prompt A gets 16 right and prompt B gets 17. What can you conclude?',
    options: [
      'B is better, so switch to it',
      'Nothing yet: one message is within the noise, so test on more',
      'A and B are equally good',
    ],
    answer: 1,
    explain:
      'One answer out of 20 is 5 points, and a slightly different set of messages could reverse the order. "No visible difference" is also not proof that they are equal.',
  },
]);
