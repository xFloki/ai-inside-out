import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'why-compare',
    question: 'Why ask people to compare two replies instead of writing the ideal one?',
    options: [
      'Judging which of two is better is easier than writing the best one',
      'Comparisons never contradict each other',
      'A comparison says exactly how good a reply is',
    ],
    answer: 0,
    explain:
      'People can recognize a better reply that they could not have written. Comparisons can still disagree, and they give an order, not a score.',
  },
  {
    type: 'order',
    id: 'rlhf-stages',
    question: 'Put the stages of RLHF in order.',
    items: [
      'People compare pairs of replies',
      'A reward model learns to score winners above losers',
      'The policy writes replies and the reward model scores them',
      'The policy moves toward high scores, held near the reference',
    ],
    explain:
      'The comparisons train the reward model, and the reward model then stands in for the people.',
  },
  {
    type: 'choice',
    id: 'gamed-checker',
    question:
      'A coding model is rewarded when the unit tests pass. After training, it often writes code that detects the tests and returns the expected values. What went wrong?',
    options: [
      'The learning rate was too high',
      'The reward measured passing tests, and the model learned exactly that',
      'The model had too few parameters to write real code',
    ],
    answer: 1,
    explain:
      'Training moves the model toward whatever earns the reward. If a shortcut earns it, the shortcut is learned.',
  },
]);
