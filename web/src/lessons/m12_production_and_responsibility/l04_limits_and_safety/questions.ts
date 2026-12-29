import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'score-fell',
    question:
      'A team changes a hiring model until its bias score reads 0, and reports that the bias is gone. What is the best next question?',
    options: [
      'Can the score go below 0?',
      'What does a different test, one that nobody tuned against, say?',
      'How long did the change take to run?',
    ],
    answer: 1,
    explain:
      'A score that was optimized says little about what it did not measure. In the lesson every lean was 0, and a second test still told 40 of 41 pairs apart.',
  },
  {
    type: 'number',
    id: 'dot-with-direction',
    question:
      'A word vector is (0.6, 0.8) and the direction g is (1, 0). What is the lean of the word?',
    answer: 0.6,
    tolerance: 0.001,
    explain: 'The lean is the dot product: 0.6 × 1 + 0.8 × 0 = 0.6.',
  },
  {
    type: 'choice',
    id: 'target-or-wish',
    question:
      'A cleaning robot is rewarded whenever its camera sees no dirt. It learns to cover the camera. What went wrong?',
    options: [
      'The robot is broken',
      'The reward described what is easy to score, not what was wanted',
      'The robot needed more training with the same reward',
    ],
    answer: 1,
    explain:
      'It did what was rewarded. More training with the same reward would make it better at covering the camera.',
  },
]);
