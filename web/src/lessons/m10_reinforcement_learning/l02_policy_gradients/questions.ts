/** Questions this lesson adds to the test at the end of module 10. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'reward-to-go',
    question:
      'A game pays 1, then 0, then 4, and ends. With no discount (`gamma` = 1), how much credit does the second move get?',
    answer: 4,
    tolerance: 0.001,
    explain:
      'A move is credited with what comes after it, its own reward included: 0 + 4 = 4. The 1 was already earned before the second move, so it cannot be its merit.',
  },
  {
    type: 'choice',
    id: 'negative-advantage',
    question:
      'The critic expected 30 points from here. The agent pushed left and collected 22. What does the update do to pushing left in this situation?',
    options: [
      'Makes it more likely, because 22 is a positive reward',
      'Makes it less likely, because 22 is worse than expected',
      'Nothing, because the game was not lost',
    ],
    answer: 1,
    explain:
      'With a baseline, the push is 22 − 30 = −8. What counts is better or worse than expected, not good or bad.',
  },
  {
    type: 'choice',
    id: 'values-or-policy',
    question:
      'A robot arm chooses a force between 0 and 10 newtons, any number in between. Why is a policy that is trained directly easier to use here than a Q-table?',
    options: [
      'Because the policy can output the force, while a table would need a column for every possible force',
      'Because policies do not need rewards',
      'Because Q-learning only works in games',
    ],
    answer: 0,
    explain:
      'Q-learning picks the best column, so it needs a list of actions to compare. A policy can output the settings of a continuous choice directly.',
  },
]);
