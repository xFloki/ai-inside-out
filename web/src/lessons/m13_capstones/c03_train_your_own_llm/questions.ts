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
      'You train a small GPT with 1,024 tokens. The loss starts at 6.97, as it should. After only 300 steps it is 0.05. What do you do?',
    options: [
      'Celebrate: the model learned very fast',
      'Look for a bug: the model probably sees the answers',
      'Raise the learning rate',
    ],
    answer: 1,
    explain:
      'Nobody can be that sure of the next word of a new story. We removed the causal mask from the GPT of this lesson and got this run, while the correct one was still at 3.6. Targets that are not shifted do the same. Before training, a missing mask does not show, because random weights cannot use the answers yet.',
  },
]);
