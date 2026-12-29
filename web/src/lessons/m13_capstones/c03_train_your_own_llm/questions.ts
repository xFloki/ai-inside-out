/** Questions this lesson adds to the test at the end of module 13. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'number',
    id: 'llm-perplexity-from-loss',
    question:
      'A model reaches a loss of 2.303 on held-out text. What is its perplexity, to the nearest whole number?',
    answer: 10,
    tolerance: 0.5,
    explain:
      'Perplexity is e to the power of the loss, and e^2.303 = 10. On average the model is as unsure as with 10 equally likely tokens.',
  },
  {
    type: 'choice',
    id: 'llm-first-loss-bug',
    question:
      'You start training with a vocabulary of 1,024 tokens, and the loss before the first step is 0.4. What do you do?',
    options: [
      'Celebrate: the initialization is excellent',
      'Look for a bug: the model probably sees the answers',
      'Raise the learning rate',
    ],
    answer: 1,
    explain:
      'An untrained model should score about ln 1024 = 6.93. A value far below that means information is leaking, for example targets that are not shifted or a missing causal mask.',
  },
]);
