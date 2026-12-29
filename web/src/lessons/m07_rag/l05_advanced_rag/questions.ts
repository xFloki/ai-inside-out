/** Questions this lesson adds to the test at the end of the RAG module. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'code-names',
    question:
      'Your documents are full of project code names that no language model has seen, and people ask about them by name. Which pattern is most likely to lose answers that a basic search finds?',
    options: ['HyDE', 'Contextual retrieval', 'Neither can lose an answer'],
    answer: 0,
    explain:
      'HyDE searches with an invented passage instead of the question. The model has to guess what the name means, and the passage may not even repeat it. Contextual retrieval still searches with the question as typed.',
  },
  {
    type: 'number',
    id: 'edited-page',
    question:
      'Contextual retrieval shows the model the whole page next to each chunk. Your collection has 4,000 chunks, and you edit one page that was cut into 12 of them. For how many chunks should the context sentence be written again?',
    answer: 12,
    unit: 'chunks',
    explain:
      'Every context on that page was written from the page as it was, so all 12 may be out of date, even where the chunk itself did not change. The other pages are untouched.',
  },
  {
    type: 'order',
    id: 'two-hops',
    question: 'Put the steps of a two-hop search in order.',
    items: [
      'Search with the question as typed',
      'Let the model read the best chunks and name the missing fact',
      'Search again with a query for that fact',
      'Share the places in the prompt between the two result lists',
    ],
    explain:
      'The second query can only be written after the first results are read, because it uses a word found there, such as a job title.',
  },
]);
