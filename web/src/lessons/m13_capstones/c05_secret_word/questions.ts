/** Questions this lesson adds to the test at the end of module 13. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'sealed-bids',
    question:
      'You build an auction where three agents send sealed bids. Agent B must never learn the bid of agent A before it bids. Where do you enforce that?',
    options: [
      'In the system prompt of B: “ignore the bids of the others”',
      'In the code that builds the messages of B, which leaves the bid of A out',
      'In the system prompt of A: “keep your bid private”',
    ],
    answer: 1,
    explain:
      'What B knows is the text in its context. If the code never puts the bid of A there, no wording and no mistake by a model can reveal it. The two prompts are requests, and the bid would still travel.',
  },
  {
    type: 'number',
    id: 'random-votes',
    question:
      'Four players, one of them unlit. The three lit players each vote at random for one of the other three. On average, how many of their three votes hit the unlit?',
    answer: 1,
    tolerance: 0.001,
    explain:
      'Each lit player has three others to choose from, and one of them is the unlit, so each vote hits with probability 1/3. Three votes give 3 × 1/3 = 1 on average. A group of detectives has to beat that.',
  },
]);
