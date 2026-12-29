/** Questions this lesson adds to the test of module 4. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'positions-with-a-cache',
    question:
      'A prompt has 100 tokens and the model writes 50 more. With a KV cache, how many positions go through the network in total?',
    answer: 149,
    tolerance: 0.5,
    explain:
      'The first call reads the 100 prompt tokens and gives the first new token. The other 49 calls read one token each: 100 + 49 = 149. The last token written is never read.',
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
