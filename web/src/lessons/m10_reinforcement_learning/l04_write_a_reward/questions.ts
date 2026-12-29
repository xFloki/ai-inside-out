/** Questions this lesson adds to the test at the end of module 10. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'same-reward',
    question:
      'In a GRPO group of eight answers, all eight score 5 points. What does the reward teach in this update?',
    options: [
      'All eight answers become more likely, because 5 is a high score',
      'Nothing. Every answer is exactly average, so every advantage is 0',
      'The longest answer becomes more likely',
    ],
    answer: 1,
    explain:
      'GRPO compares an answer with the average of its own group. When all score the same, that difference is 0 for each of them, whether they all did well or all failed.',
  },
  {
    type: 'choice',
    id: 'reward-climbs',
    question:
      'You train a support bot on a reward: 1 point if the reply contains the word "sorry". The average reward climbs from 0.2 to 0.99. What do you know?',
    options: [
      'Customers are now better served',
      'The bot is probably overfitting to its training customers',
      'Replies now contain "sorry". Whether customers are better served needs another measurement',
    ],
    answer: 2,
    explain:
      'The curve of the reward measures the reward. To learn about the goal you need something the training does not optimize, such as reading a sample of replies or a separate evaluation.',
  },
  {
    type: 'choice',
    id: 'grader-first',
    question:
      'A coding agent earns a point when the test file in its own folder exits with code 0. Which change stops it from being paid for emptying that file?',
    options: [
      'A higher reward for passing',
      'The grader runs its own copy of the tests',
      'More training steps',
    ],
    answer: 1,
    explain:
      'An empty test file also exits with code 0. If the grader brings its own copy, editing the file in the folder changes nothing. More reward or more training only makes the shortcut pay better.',
  },
]);
