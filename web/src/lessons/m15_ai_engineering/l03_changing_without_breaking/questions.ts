import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'new-average',
    question:
      'A new model answers 91 of your 100 test questions right, and the old one 88. In Portuguese it went from 9 of 10 to 4 of 10. What do you do?',
    options: [
      'Release it, because 91 is more than 88',
      'Hold it back, and read the Portuguese cases that broke',
      'Remove the Portuguese questions, because ten are too few to count',
    ],
    answer: 1,
    explain:
      'The average hides who pays for the improvement. At least five cases that worked are now broken in one language. Ten are few, which is a reason to add more, not to look away. Read them, then fix the prompt or keep the old model for that language.',
  },
  {
    type: 'number',
    id: 'one-in-a-hundred',
    question:
      'A fault hits 1 message in 100, independently. About how many messages must the new version handle before you can be 95% sure to have seen it at least once?',
    answer: 299,
    tolerance: 10,
    explain:
      'The chance of missing it n times in a row is 0.99 to the power n. It drops below 5% at n = 299. A shortcut: 3 divided by the rate, here 300.',
  },
]);
