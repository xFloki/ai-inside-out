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
      'After 500 simulations, move A has been visited 300 times and scores 0.62 on average. Move B has been visited 3 times and scores 1.0. Which does the search play?',
    options: [
      'A, because its average rests on many games',
      'B, because its average is higher',
      'It cannot decide',
    ],
    answer: 0,
    explain:
      'Three lucky games are weak evidence. The search kept coming back to A because it kept holding up, so the visits themselves are the vote.',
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
