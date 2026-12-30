/** Questions this lesson adds to the test of module 6. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'silent',
    question:
      'A model writes a query for “How many parcels were late last week?”. It runs without an error and returns 0. What do you know?',
    options: [
      'No parcel was late last week',
      'The query is valid SQL. Whether it asked the right thing is still open',
      'The model did not understand the question',
    ],
    answer: 1,
    explain:
      'The database checks the grammar and the names, not the meaning. A status spelled another way also gives 0.',
  },
  {
    type: 'choice',
    id: 'where-limits-live',
    question:
      'A chat over a hospital database must never change a row. Where do you put that rule first?',
    options: [
      'In the prompt: “never write DELETE or UPDATE”',
      'In a filter that rejects text with the word DELETE',
      'In the database account the chat uses, which may only read',
    ],
    answer: 2,
    explain:
      'The account holds whatever the model writes. A prompt is a request, and a word filter misses the forms you did not think of.',
  },
]);
