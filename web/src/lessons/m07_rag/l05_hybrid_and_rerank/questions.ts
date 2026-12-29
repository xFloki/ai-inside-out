/** Questions this lesson adds to the test at the end of module 7. None is a quiz of the page. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'rrf-two-lists',
    question:
      'Chunk A is rank 1 in one list and rank 20 in the other. Chunk B is rank 6 in both. With `k = 60`, which one does reciprocal rank fusion put first?',
    options: ['A: 1/61 + 1/80 = 0.0289', 'B: 1/66 + 1/66 = 0.0303', 'They tie'],
    answer: 1,
    explain:
      'B has 0.0303 against 0.0289 for A. With `k = 60` a first place is worth little more than a sixth, so two decent ranks beat one excellent and one poor.',
  },
  {
    type: 'choice',
    id: 'outside-the-pool',
    question:
      'The right chunk is at fused rank 35, and the cross-encoder reads the first 20. What can bring the chunk to the top?',
    options: [
      'Let the cross-encoder read more candidates, such as 50',
      'A more accurate cross-encoder on the same 20',
      'Raising the temperature of the language model',
    ],
    answer: 0,
    explain:
      'A reranker only reorders what it is given. The chunk has to enter the pool first, at the price of 30 more forward passes per question.',
  },
  {
    type: 'choice',
    id: 'exact-code',
    question:
      'Users search for product codes such as `ZX-7731`. Which retriever is the safest choice for those queries, and why?',
    options: [
      'Dense retrieval, because it understands meaning',
      'Neither: codes cannot be searched',
      'BM25, because a rare exact string gets a high weight',
    ],
    answer: 2,
    explain:
      'A code appears in very few chunks, so its IDF is high and an exact match stands out. A code has little meaning for an embedding model to work with.',
  },
]);
