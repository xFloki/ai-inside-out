/**
 * Questions this lesson adds to the test at the end of its module: does the choice between a
 * prompt, retrieval and fine-tuning transfer to a new situation?
 */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'legal-tone',
    question:
      'A law firm wants every reply of its assistant in the firm’s formal style, with a fixed closing line. Its facts already come from a document search. A long style guide in the prompt works, but costs 2,000 tokens per request. What is the next step?',
    options: [
      'Fine-tune on examples written in that style, with the retrieved documents in the prompt',
      'Fine-tune the documents into the model and drop the search',
      'Add the style guide twice so the model takes it more seriously',
    ],
    answer: 0,
    explain:
      'A style that must hold on every request is a habit, and habits belong in the weights. Training with the retrieved documents in the prompt keeps the model reading them; our first fine-tune, trained without them, often copied the wrong retrieved fact.',
  },
  {
    type: 'choice',
    id: 'new-wording-test',
    question:
      'A fine-tuned support bot answers 98% of your test questions. The test questions were copied from the training set. What does that score tell you?',
    options: [
      'The bot knows the facts: 98% is excellent',
      'Little: test on questions and topics that were kept out of training',
    ],
    answer: 1,
    explain:
      'Our fine-tune scored 30 of 30 on its training questions and 11 of 30 on the same facts asked in other words. A test close to the training set measures memory of sentences.',
  },
]);
