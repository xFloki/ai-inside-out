/** Questions this lesson adds to the test at the end of module 2. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'ten-steps-back',
    question:
      'In some recurrent network the gradient keeps 90% of its size at every step back. What fraction is left 10 steps back?',
    answer: 0.349,
    tolerance: 0.005,
    explain:
      '0.9 multiplied by itself ten times is 0.349. Even a mild loss per step adds up, because the factors multiply.',
  },
  {
    type: 'choice',
    id: 'open-forget-gate',
    question:
      'In an LSTM, one entry of the forget gate is 1 and the same entry of the input gate is 0. What happens to that entry of the cell state in this step?',
    options: ['It is copied unchanged', 'It is erased', 'It is replaced by the new candidate'],
    answer: 0,
    explain:
      'The new cell state is forget × old + input × candidate. With 1 and 0 that is the old value. This is how an LSTM can carry a value, and its gradient, across many steps.',
  },
  {
    type: 'order',
    id: 'write-one-character',
    question: 'A character RNN writes text. Put the parts of one step in order.',
    items: [
      'Read the last character written',
      'Mix it with the old hidden state into a new hidden state',
      'Turn the new hidden state into one score per character',
      'Turn the scores into probabilities',
      'Sample the next character',
    ],
    explain:
      'The hidden state is the only thing carried from step to step, so it must take in the new character before anything is predicted from it. The sampled character is then the input of the next step.',
  },
]);
