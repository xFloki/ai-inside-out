/** Questions this lesson adds to the test at the end of module 14. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'what-reaches-the-chat-model',
    question: 'In a RAG program, what does the chat model receive from the search?',
    options: [
      'The vectors of the best chunks',
      'The text of the best chunks, inside the prompt',
      'A query it can run against the vector store',
    ],
    answer: 1,
    explain:
      'The vectors exist to find the text. The request to the chat model is ordinary JSON with the text of the chunks above the question.',
  },
  {
    type: 'number',
    id: 'multiplications-per-search',
    question:
      'A store holds 1,000 chunks as vectors of 384 numbers, scaled to length 1. How many multiplications does one search take if it scores every chunk?',
    answer: 384000,
    tolerance: 0,
    unit: 'multiplications',
    explain: 'One dot product takes 384 multiplications, and there is one per chunk: 384,000.',
  },
  {
    type: 'choice',
    id: 'minimum-score',
    question: 'Your search returns a chunk for a question that no document answers. Why?',
    options: [
      'The embedding model is broken',
      'A search by similarity returns the closest chunks, however far away they are',
      'The chunks are too short',
    ],
    answer: 1,
    explain:
      'There is always a closest vector. The prompt has to tell the model to say when the excerpts do not hold the answer.',
  },
]);
