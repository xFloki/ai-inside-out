/** Questions this lesson adds to the test of module 4. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'latent-numbers',
    question:
      'Plain attention with 16 heads of 128 stores a key and a value per head. A latent design stores 512 numbers per token instead. How many times smaller is its cache?',
    answer: 8,
    tolerance: 0.01,
    explain: '2 × 16 × 128 = 4,096 numbers per token and layer, and 4,096 / 512 = 8.',
  },
  {
    type: 'choice',
    id: 'group-size',
    question:
      'A model has 64 query heads. You go from 64 key heads to 8, and keep everything else. What happens to the KV cache?',
    options: ['It becomes 8 times smaller', 'It becomes 64 times smaller', 'It stays the same'],
    answer: 0,
    explain:
      'The cache stores one key and one value per key head. 64 / 8 = 8 times fewer. Queries are never stored.',
  },
]);
