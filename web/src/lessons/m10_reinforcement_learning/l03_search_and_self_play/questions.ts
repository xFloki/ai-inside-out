/** Questions this lesson adds to the test at the end of module 10. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'order',
    id: 'one-simulation',
    question: 'Put the four parts of one simulation of Monte Carlo tree search in order.',
    items: [
      'Walk down the tree, choosing the most promising move each time',
      'Add one position that is not in the tree yet',
      'Estimate how the game ends from there',
      'Update every position on the way back to the root',
    ],
    explain:
      'You can only add a position once you have reached the edge of the tree, estimate it once it exists, and report a result once you have one.',
  },
  {
    type: 'choice',
    id: 'why-most-visited',
    question:
      'After 500 simulations, move A has been visited 160 times and scores 0.58 on average. Move B has been visited 120 times and scores 0.60 after a lucky streak. Which does the search play?',
    options: [
      'A, because it has the most visits',
      'B, because its average is higher',
      'It cannot decide',
    ],
    answer: 0,
    explain:
      'The search plays the most visited move. An average jumps with a few lucky games, while visits only pile up on a move that keeps holding up.',
  },
  {
    type: 'choice',
    id: 'language-model-reward',
    question:
      'You want to train a language model by reinforcement learning, without people grading its answers. For which task is that easiest?',
    options: [
      'Writing a moving farewell letter',
      'Writing a function that has to pass a set of tests',
      'Giving career advice',
    ],
    answer: 1,
    explain:
      'The tests play the part of the rules of the game: they say who won, automatically and without being fooled by style. The other two have no such referee.',
  },
]);
