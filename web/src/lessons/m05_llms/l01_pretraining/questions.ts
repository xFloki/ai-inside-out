import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'cost-of-an-answer',
    question:
      'A model gives the true next token a probability of 0.5. What does that answer cost, in nats? (Two decimals.)',
    answer: 0.69,
    tolerance: 0.01,
    unit: 'nats',
    explain: 'The cost is `-ln(0.5) = 0.69`. At probability 1 it would be 0.',
  },
  {
    type: 'choice',
    id: 'targets',
    question:
      'A window holds the tokens `the cat sat on`. What are the targets of the first three?',
    options: ['`the cat sat`', '`cat sat on`', '`on` for each of them'],
    answer: 1,
    explain:
      'The target of each token is the one that follows it, so the targets are the same text moved one position.',
  },
  {
    type: 'choice',
    id: 'labels',
    question: 'Why can pretraining use almost any text without people labeling it?',
    options: [
      'Because the text itself contains the answer to every question asked',
      'Because the model labels the text before training',
      'Because the loss does not need a right answer',
    ],
    answer: 0,
    explain: 'The right answer to "what comes next?" is the next token, and it is already there.',
  },
]);
