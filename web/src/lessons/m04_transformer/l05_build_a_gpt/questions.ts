/** Questions this lesson adds to the test at the end of module 4. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'first-loss-larger-vocabulary',
    question:
      'You build the same GPT for a vocabulary of 1,000 tokens. About what loss should it report before any training?',
    answer: 6.91,
    tolerance: 0.1,
    explain:
      'An untrained model gives each token about 1/1,000, and `ln 1000 = 6.91`. A first loss far from this value is a sign of a bug.',
  },
  {
    type: 'choice',
    id: 'forgotten-name',
    question:
      'A GPT with a context of 128 characters names a character, writes 300 more characters, and then uses a different name. Why?',
    options: [
      'The name is no longer in the context, so nothing the model reads mentions it',
      'The parameters changed while it was writing',
      'The attention heads only look one character back',
    ],
    answer: 0,
    explain:
      'The writing loop feeds the model only its last 128 characters. Parameters do not change while it writes, so what leaves the context is gone.',
  },
  {
    type: 'order',
    id: 'one-forward-pass',
    question: 'Put the parts of the forward pass of a GPT in order.',
    items: [
      'Look up a vector for each token and add one for its position',
      'Let each block add to the residual stream',
      'Apply the final layer normalization',
      'Multiply by the output matrix to get logits',
      'Turn the logits into probabilities with softmax',
    ],
    explain:
      'The blocks need vectors to work on, the output matrix reads the stream after the last block, and softmax needs the logits.',
  },
]);
