/** Questions this lesson adds to the test at the end of module 3. Numbers are worked out in `explain`. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'binary-bytes',
    question: 'An embedding has 1,024 dimensions. How many bytes does it take in binary?',
    answer: 128,
    unit: 'bytes',
    explain:
      'Binary keeps 1 bit per dimension, and 8 bits make a byte: 1,024 / 8 = 128. In float32 it would be 4,096.',
  },
  {
    type: 'order',
    id: 'binary-then-rescore',
    question:
      'The documents are stored as bits. Put the steps of a binary search with rescoring in order.',
    items: [
      'Embed the query and take the signs of its numbers',
      'Count the differing bits between the query and every document',
      'Keep a few dozen documents with the fewest differences',
      'Score those again, using the real numbers of the query',
      'Return the best ten',
    ],
    explain:
      'The cheap comparison runs over everything and the careful one only over what is left. A document lost in the first pass cannot come back in the second.',
  },
  {
    type: 'choice',
    id: 'new-model',
    question:
      'You have 5 million stored vectors from one embedding model and want to switch to a better one with the same number of dimensions. What has to be embedded again?',
    options: [
      'Only new documents and queries, since the sizes match',
      'Only the queries',
      'Every document, and from then on every query',
    ],
    answer: 2,
    explain:
      'Each model has its own space. A query vector of the new model cannot be compared with a document vector of the old one, even when both have the same length.',
  },
]);
