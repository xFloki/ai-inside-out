/** Questions this lesson adds to the test at the end of the RAG module. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'which-search',
    question:
      'A law firm wants every clause, in 3,000 contracts, that concerns one supplier. Some contracts use the supplier’s old name. Which index is made for that?',
    options: [
      'A graph of the things each clause mentions, with a link between the two names',
      'Smaller chunks, so that each clause is alone',
      'More results from the same keyword search on the current name',
    ],
    answer: 0,
    explain:
      'The question asks for everything about one thing, and some of the text calls it something else. A fact that links the two names leads the search there. A keyword search on the current name does not match those clauses by name, however many results you ask for.',
  },
  {
    type: 'number',
    id: 'hub-share',
    question:
      'A walker stands on a thing with 40 links. With a chance of 0.5 it jumps back, and otherwise it follows any link with the same chance. What is the chance, in percent, that its next step goes to one particular paragraph linked to that thing?',
    answer: 1.25,
    unit: '%',
    explain:
      'Half of the time it follows a link, and each of the 40 is equally likely: 0.5 / 40 = 0.0125, or 1.25%. A thing that is linked to everything leads nowhere in particular.',
  },
]);
