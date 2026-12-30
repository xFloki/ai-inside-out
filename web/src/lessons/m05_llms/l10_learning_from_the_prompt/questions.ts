/** Questions this lesson adds to the test at the end of module 5. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'where-the-rule-lives',
    question:
      'You put ten examples of your ticket labels in a prompt and the answers become right. A colleague sends the same model a ticket without the examples. What happens?',
    options: [
      'It uses your labels, because it has learned them by now',
      'It does not know your labels, because the examples were only in your prompt',
      'It uses your labels if the ticket arrives soon enough after yours',
    ],
    answer: 1,
    explain:
      'Examples in a prompt change what the model computes for that prompt. They change no parameter, so a request without them starts from what training left.',
  },
  {
    type: 'choice',
    id: 'induction-target',
    question:
      'The text is “red blue green red”. From the last “red”, which token does an induction head look at most?',
    options: ['The first “red”', '“blue”', '“green”'],
    answer: 1,
    explain:
      'It looks at the token that followed the current one last time. After the first “red” came “blue”, and copying it gives the continuation.',
  },
  {
    type: 'choice',
    id: 'prove-a-head-matters',
    question:
      'A head puts 90% of its attention on the token that followed last time. What would show that the model needs it to copy?',
    options: [
      'Switching it off lowers the copying score more than switching off random heads does',
      'Its attention is higher than that of any other head',
      'It shows the same attention on many different texts',
    ],
    answer: 0,
    explain:
      'Attention shows where a head looks. To show that the result depends on it, remove it and compare with removing others.',
  },
]);
