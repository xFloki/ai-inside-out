/** Questions this lesson adds to the test at the end of the RAG module. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'mrr-of-four',
    question:
      'Four questions have their evidence at positions 2, 4, nowhere and 1. What is the MRR?',
    answer: 0.4375,
    tolerance: 0.005,
    explain:
      'The reciprocal ranks are 1/2, 1/4, 0 and 1. They add up to 1.75, and 1.75 / 4 = 0.4375. The missing one still counts in the 4.',
  },
  {
    type: 'choice',
    id: 'faithful-and-wrong',
    question:
      'A system scores recall@5 = 0.50, faithfulness = 1.00 and correctness = 0.48. What do you work on first?',
    options: [
      'The search',
      'The prompt that writes the answer',
      'Nothing: a faithfulness of 1.00 means the answers are right',
    ],
    answer: 0,
    explain:
      'For half of the questions the evidence never reaches the prompt. The model sticks to what it is given, so the answers are about as good as the search lets them be.',
  },
  {
    type: 'number',
    id: 'both-sides-of-a-judge',
    question:
      'You test a judge on 50 wrong answers and 50 right ones. It rejects 45 of the wrong ones, and also 20 of the right ones. How many of its 100 verdicts are right?',
    answer: 75,
    unit: 'verdicts',
    explain:
      'It is right on 45 wrong answers and on 50 − 20 = 30 right ones: 45 + 30 = 75. Counting only the 45 of 50 would make it look much better than it is.',
  },
]);
