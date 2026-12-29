/** Questions this lesson adds to the test at the end of module 7. None is a quiz of the page. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'ivf-cost',
    question:
      'An IVF index holds 1,000 vectors in 20 cells of equal size. How many distances does a query compute with `nprobe` at 3?',
    answer: 170,
    tolerance: 0,
    explain:
      'First the query is compared with the 20 centroids. Then with 3 cells of 1,000 / 20 = 50 vectors: 20 + 150 = 170.',
  },
  {
    type: 'number',
    id: 'pq-compression',
    question:
      'A vector has 768 numbers of 4 bytes. Product quantization stores it as 64 codes of 1 byte. How many times smaller is it?',
    answer: 48,
    tolerance: 0,
    explain: '768 × 4 = 3,072 bytes become 64 bytes, and 3,072 / 64 = 48.',
  },
  {
    type: 'choice',
    id: 'raise-recall-now',
    question:
      'Your HNSW index misses too many true neighbors, and you cannot rebuild it today. What can you change?',
    options: [
      'Raise `M`, the links per point',
      'Raise `ef_construction`',
      'Raise `ef`, the points kept during a search',
    ],
    answer: 2,
    explain:
      '`ef` is chosen for each query: more kept points, more distances, fewer misses. `M` and `ef_construction` are fixed when the graph is built.',
  },
]);
