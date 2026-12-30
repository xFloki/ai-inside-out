/** Questions this lesson adds to the test at the end of the RAG module. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'error-rate-of-a-bot',
    question:
      'A support bot gets 200 questions. It answers 80 of them, 72 correctly, and hands the other 120 to a person. What percentage of its answers is wrong?',
    answer: 10,
    tolerance: 0.5,
    unit: '%',
    explain:
      'It gave 80 answers and 8 were wrong: 8 / 80 = 10%. The 120 it handed over are not answers. They lower the coverage, which is 80 / 200 = 40%.',
  },
  {
    type: 'choice',
    id: 'which-bot-pays',
    question:
      'A wrong answer costs 20 and a question handed to a person costs 1. Of 100 questions, bot A answers 90 with 6 wrong, and bot B answers 50 with 1 wrong. Which is cheaper?',
    options: ['Bot A: it answers more', 'Bot B', 'They cost the same'],
    answer: 1,
    explain:
      'Bot A costs 6 × 20 + 10 = 130, more than handing over all 100 questions. Bot B costs 1 × 20 + 50 = 70.',
  },
  {
    type: 'choice',
    id: 'a-useless-score',
    question:
      'You sort the answers of a system by a confidence score. The error rate is 20% among the top 10%, among the top half, and among all of them. What does the score tell you?',
    options: [
      'Nothing about which answers are wrong',
      'That the system is well calibrated',
      'That the threshold is too low',
    ],
    answer: 0,
    explain:
      'A useful score puts the wrong answers at the bottom, so a stricter threshold lowers the error rate. Here being strict only loses answers.',
  },
]);
