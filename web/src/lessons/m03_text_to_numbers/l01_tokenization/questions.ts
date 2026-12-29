/** Questions this lesson adds to the test at the end of module 3. Numbers are worked out in `explain`. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'banana',
    question:
      'A tokenizer starts from single letters and learns one merge: `a` + `n` becomes `an`. How many tokens does the word `banana` take now?',
    answer: 4,
    unit: 'tokens',
    explain:
      'The letters b, a, n, a, n, a become `b`, `an`, `an`, `a`: two pairs are glued, so 6 tokens become 4.',
  },
  {
    type: 'order',
    id: 'encode-new-text',
    question: 'A trained byte-level BPE tokenizer receives a new text. Put its steps in order.',
    items: [
      'Split the text into word-like chunks',
      'Turn each chunk into single-byte tokens',
      'Apply the learned merges, the earliest-learned first',
      'Look up the id of each token that is left',
    ],
    explain:
      'Merges work inside a chunk, so the chunks come first, and they glue bytes, so the bytes come next. Only the tokens left at the end need an id. No pair is counted: counting happened once, in training.',
  },
  {
    type: 'choice',
    id: 'two-tokenizers-one-text',
    question:
      'You encode a text with the tokenizer of model A and send the ids to model B, which has another tokenizer with a vocabulary of the same size. What happens?',
    options: [
      'Model B raises an error, because the ids are not its own',
      'Model B works normally, because both vocabularies have the same size',
      'Model B reads a different, meaningless text, and no error is raised',
    ],
    answer: 2,
    explain:
      'An id is only a position in a list. Every id exists in both lists, so nothing fails, but the two lists hold different tokens at the same position.',
  },
]);
