import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'which-part',
    question:
      'An agent keeps using a date format that your team does not allow. The rule is already in its instructions. What is the best next change to the harness?',
    options: [
      'A check that finds the wrong format and reports how to fix it',
      'The same rule, written in capital letters',
      'More runs per task in the evaluation',
    ],
    answer: 0,
    explain:
      'An instruction is a request, and it is sometimes forgotten. A check sees every case and sends the correction back into the loop. More runs would measure the problem better without fixing it.',
  },
  {
    type: 'number',
    id: 'three-in-a-row',
    question:
      'An agent solves a task in 80% of its runs, and the runs are independent. In what percentage of cases does it succeed three times in a row?',
    answer: 51.2,
    tolerance: 0.5,
    explain:
      '0.8 × 0.8 × 0.8 = 0.512. A rate that sounds good for one run is a coin flip for three.',
  },
]);
