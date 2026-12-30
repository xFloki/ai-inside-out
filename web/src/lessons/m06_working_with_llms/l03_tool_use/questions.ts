/** Questions this lesson adds to the test at the end of its module. */
import { defineQuestions } from '@kit/exercises/questions';

export default defineQuestions([
  {
    type: 'choice',
    id: 'no-tool-ran',
    question:
      'Your program calls a model with a `send_email` tool. The reply contains a `send_email` call, and then your program crashes before it runs any tool. Was the email sent?',
    options: [
      'Yes: the model sent it when it wrote the call',
      'No: a tool call is only text until your code runs it',
      'Only if the arguments matched the schema',
    ],
    answer: 1,
    explain:
      'The model writes a request. The function runs in your program, and the program crashed before running it.',
  },
  {
    type: 'number',
    id: 'model-calls',
    question:
      'A user asks one question. The model asks for a tool in its first reply, asks for two more in its second, and answers in its third. How many times was the model called?',
    answer: 3,
    tolerance: 0.001,
    explain:
      'Each reply is one model call. The number of tools in a reply does not matter: 1 + 1 + 1 = 3 calls, for three tool runs.',
  },
  {
    type: 'order',
    id: 'bad-argument',
    question:
      'The model asks for `get_weather` without the required `city`. Put the recovery in order.',
    items: [
      'The model writes the call without `city`',
      'Your code compares the arguments with the schema',
      'The problem goes back to the model as the result of the call',
      'The model writes a corrected call',
    ],
    explain:
      'Validation comes before the function runs, and the message is written for the model, so it has a chance to fix the call. Nothing forces it to.',
  },
]);
